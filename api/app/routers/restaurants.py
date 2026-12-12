"""Restaurants, menus et avis : MongoDB (requetes R1 a R7 de mongo/exemple.js)."""

from datetime import datetime, timezone
from decimal import Decimal

from bson import ObjectId
from bson.decimal128 import Decimal128
from fastapi import APIRouter, HTTPException, Query
from pymongo.errors import DuplicateKeyError

from ..db import MongoDep
from ..parametres import IdPlat, IdRestaurant, erreur
from ..schemas import (
    Avis,
    AvisCreation,
    Disponibilite,
    Ouverture,
    Restaurant,
    RestaurantResume,
)

router = APIRouter(prefix="/restaurants", tags=["Restaurants (MongoDB)"])

INTROUVABLE = erreur(404, "Restaurant introuvable")


# --- conversions document MongoDB -> format de l'API (schemas.py) ----------------
def _decimal(v):
    return v.to_decimal() if isinstance(v, Decimal128) else Decimal(str(v))


def _resume(d, distance_m=None):
    return {
        "id": str(d["_id"]), "nom": d["nom"], "types_cuisine": d.get("types_cuisine", []),
        "note": {"moyenne": d["note"]["moyenne"], "nb_avis": d["note"]["nb_avis"]},
        "distance_m": distance_m,
    }


def _plat(p):
    return {
        "id": str(p["_id"]), "nom": p["nom"], "description": p.get("description"),
        "prix": _decimal(p["prix"]), "categorie": p["categorie"], "disponible": p["disponible"],
    }


def _restaurant(d):
    a = d["adresse"]
    lon, lat = a["position"]["coordinates"]  # GeoJSON : [lon, lat]
    return {
        **_resume(d),
        "adresse": {"rue": a["rue"], "code_postal": a["code_postal"], "ville": a["ville"],
                    "position": {"latitude": lat, "longitude": lon}},
        "ouvert": d["ouvert"],
        "menu": [_plat(p) for p in d["menu"]],
    }


def _existe_ou_404(mongo, oid):
    if mongo.restaurants.count_documents({"_id": oid}, limit=1) == 0:
        raise HTTPException(404, "Restaurant introuvable")


@router.get("", response_model=list[RestaurantResume], summary="R1 - Restaurants ouverts d'une ville")
def lister_restaurants(
    mongo: MongoDep,
    ville: str = Query("Tours", openapi_examples={"exemple": {"value": "Tours"}}),
    limite: int = Query(50, ge=1, le=100, description="Nombre max de résultats"),
):
    """Restaurants **ouverts** d'une ville, mieux notes d'abord.

    Index `{adresse.ville: 1, note.moyenne: -1}`."""
    docs = mongo.restaurants.find({"adresse.ville": ville, "ouvert": True}).sort("note.moyenne", -1).limit(limite)
    #print(f"lister_restaurants({ville}) -> {docs.count()} restaurants")
    return [_resume(d) for d in docs]


@router.get(
    "/proches",
    response_model=list[RestaurantResume],
    summary="R2 - Restaurants ouverts autour du client",
)
def restaurants_proches(
    mongo: MongoDep,
    lat: float = Query(ge=-90, le=90, openapi_examples={"exemple": {"value": 47.3941}}),
    lon: float = Query(ge=-180, le=180, openapi_examples={"exemple": {"value": 0.6848}}),
    rayon: int = Query(1500, gt=0, le=10000, description="en metres"),
):
    """Restaurants ouverts a moins de `rayon` metres, plus proches d'abord
    (`$geoNear`, index `2dsphere`). `distance_m` est rempli.

    Attention : en GeoJSON l'ordre est `[lon, lat]`."""
    docs = mongo.restaurants.aggregate([{"$geoNear": {
        "near": {"type": "Point", "coordinates": [lon, lat]},  # [lon, lat] !
        "distanceField": "distance_m",
        "maxDistance": rayon,
        "query": {"ouvert": True},
    }}])
    return [_resume(d, round(d["distance_m"])) for d in docs]


@router.get("/recherche", response_model=list[RestaurantResume], summary="R3 - Recherche plein texte")
def rechercher_restaurants(
    mongo: MongoDep,
    q: str = Query(min_length=2, openapi_examples={"exemple": {"value": "pizza"}}),
    limite: int = Query(50, ge=1, le=100, description="Nombre max de résultats"),
):
    """Recherche sur le nom du restaurant, la cuisine et le nom des plats
    (`$text`, index texte en francais), meilleur score d'abord."""
    docs = (mongo.restaurants
            .find({"$text": {"$search": q}}, {"score": {"$meta": "textScore"}})
            .sort([("score", {"$meta": "textScore"})]).limit(limite))
    return [_resume(d) for d in docs]


@router.get(
    "/{id_restaurant}",
    response_model=Restaurant,
    summary="R5 - Fiche et menu d'un restaurant",
    responses=INTROUVABLE,
)
def fiche_restaurant(mongo: MongoDep, id_restaurant: IdRestaurant, disponibles: bool = True):
    """Fiche du restaurant avec son menu integre.

    `disponibles=true` : seulement les plats disponibles (`$filter`)."""
    etapes = [{"$match": {"_id": ObjectId(id_restaurant)}}]
    if disponibles:
        etapes.append({"$set": {"menu": {"$filter": {"input": "$menu", "as": "p", "cond": "$$p.disponible"}}}})
    doc = next(mongo.restaurants.aggregate(etapes), None)
    if doc is None:
        raise HTTPException(404, "Restaurant introuvable")
    return _restaurant(doc)


@router.patch(
    "/{id_restaurant}",
    status_code=204,
    summary="Ouvrir / fermer un restaurant (admin)",
    responses=INTROUVABLE,
)
def ouvrir_fermer(mongo: MongoDep, id_restaurant: IdRestaurant, corps: Ouverture):
    """Change le champ `ouvert` (pause, fermeture exceptionnelle).
    Un restaurant ferme n'apparait plus dans R1 / R2 et refuse les commandes."""
    r = mongo.restaurants.update_one({"_id": ObjectId(id_restaurant)}, {"$set": {"ouvert": corps.ouvert}})
    if r.matched_count == 0:
        raise HTTPException(404, "Restaurant introuvable")


@router.patch(
    "/{id_restaurant}/plats/{id_plat}",
    status_code=204,
    summary="R4 - Rupture de stock d'un plat",
    responses=erreur(404, "Restaurant ou plat introuvable"),
)
def disponibilite_plat(
    mongo: MongoDep, id_restaurant: IdRestaurant, id_plat: IdPlat, corps: Disponibilite
):
    """Change `disponible` d'un plat du menu (operateur positionnel `menu.$`)."""
    r = mongo.restaurants.update_one(
        {"_id": ObjectId(id_restaurant), "menu._id": ObjectId(id_plat)},
        {"$set": {"menu.$.disponible": corps.disponible}},
    )
    if r.matched_count == 0:
        raise HTTPException(404, "Restaurant ou plat introuvable")


@router.get(
    "/{id_restaurant}/avis",
    response_model=list[Avis],
    summary="R7 - Derniers avis d'un restaurant",
    responses=INTROUVABLE,
)
def derniers_avis(mongo: MongoDep, id_restaurant: IdRestaurant, limite: int = Query(10, ge=1, le=50)):
    """Avis les plus recents d'abord (index `{id_restaurant: 1, date: -1}`)."""
    oid = ObjectId(id_restaurant)
    _existe_ou_404(mongo, oid)
    docs = mongo.avis.find({"id_restaurant": oid}).sort("date", -1).limit(limite)
    return [{"note": a["note"], "commentaire": a.get("commentaire"), "date": a["date"]} for a in docs]


@router.post(
    "/{id_restaurant}/avis",
    status_code=201,
    summary="R6 - Noter une commande",
    responses={**INTROUVABLE, **erreur(409, "Cette commande a deja un avis")},
)
def noter_restaurant(mongo: MongoDep, id_restaurant: IdRestaurant, avis: AvisCreation):
    """Insere l'avis puis recalcule la note du restaurant en une seule requete
    (update en pipeline : atomique, pas de lecture puis ecriture).

    Un seul avis par commande : l'index unique leve l'erreur 11000 -> renvoyer 409."""
    oid = ObjectId(id_restaurant)
    _existe_ou_404(mongo, oid)
    doc = {
        "id_restaurant": oid, "id_client": str(avis.id_client), "id_commande": str(avis.id_commande),
        "note": avis.note, "date": datetime.now(timezone.utc),
    }
    if avis.commentaire is not None:
        doc["commentaire"] = avis.commentaire
    try:
        mongo.avis.insert_one(doc)
    except DuplicateKeyError:  # index unique sur id_commande
        raise HTTPException(409, "Cette commande a deja un avis")
    n = avis.note
    mongo.restaurants.update_one({"_id": oid}, [{"$set": {
        "note.somme": {"$add": ["$note.somme", n]},
        "note.nb_avis": {"$add": ["$note.nb_avis", 1]},
        "note.moyenne": {"$round": [
            {"$divide": [{"$add": ["$note.somme", n]}, {"$add": ["$note.nb_avis", 1]}]}, 2]},
    }}])


@router.get("/plats/moins-chers", summary="Plats disponibles les moins chers sans doublons")
def plats_moins_chers(
    mongo: MongoDep,
    limite: int = Query(10, ge=1, le=50, description="Nombre max de plats à renvoyer"),
):
    pipeline = [
        {"$match": {"ouvert": True}},
        {"$unwind": "$menu"},
        {"$match": {"menu.disponible": True}},
        {"$sort": {"menu.prix": 1}},
        {
            "$group": {
                "_id": {"$toLower": "$menu.nom"},
                "plat_id": {"$first": "$menu._id"},
                "nom": {"$first": "$menu.nom"},
                "description": {"$first": "$menu.description"},
                "prix": {"$first": "$menu.prix"},
                "categorie": {"$first": "$menu.categorie"},
                "restaurant_id": {"$first": "$_id"},
                "restaurant_nom": {"$first": "$nom"},
            }
        },
        {"$sort": {"prix": 1}},
        {"$limit": limite},
        {
            "$project": {
                "_id": 0,
                "id": {"$toString": "$plat_id"},
                "nom": 1,
                "description": {"$ifNull": ["$description", ""]},
                "prix": {"$toDouble": "$prix"},
                "categorie": 1,
                "restaurant_id": {"$toString": "$restaurant_id"},
                "restaurant_nom": 1,
            }
        },
    ]
    return list(mongo.restaurants.aggregate(pipeline))
