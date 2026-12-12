"""Administration : ajouter / modifier / supprimer des restaurants, gerer les menus, voir les livreurs.

Un restaurant vit dans 2 bases :
- **MongoDB** (source de verite) : fiche, adresse, menu ;
- **Neo4j** : noeud `(:Restaurant {mongo_id})` relie a l'intersection la plus proche
  (`PROCHE_DE`), point de depart des itineraires.
Les livreurs forment une flotte commune (pas rattachee a un restaurant) : voir app/neo4j_livreurs.py.
Chaque route qui touche l'adresse ou l'existence d'un restaurant met donc les 2 bases a jour.
L'historique des commandes (Cassandra) n'est jamais supprime.
"""

import json
import os
import re
import urllib.parse
import urllib.request
from bson import ObjectId
from bson.decimal128 import Decimal128
from fastapi import APIRouter, HTTPException, Query

from .. import neo4j_livreurs
from ..db import MongoDep, Neo4jDep
from ..parametres import IdPlat, IdRestaurant, erreur
from ..schemas import (
    AdresseTrouvee,
    LivreurAdmin,
    PageRestaurants,
    PlatEdition,
    RestaurantEdition,
)

router = APIRouter(prefix="/admin", tags=["Administration (MongoDB + Neo4j)"])

INTROUVABLE = erreur(404, "Restaurant introuvable")
BAN_URL = os.environ.get("BAN_URL", "https://data.geopf.fr/geocodage/search/")  # Base Adresse Nationale (IGN)


# --- Neo4j ------------------------------------------------------------------------
def _placer_dans_neo4j(neo4j, id_restaurant, nom, lat, lon):
    """Cree / met a jour le noeud Restaurant et le relie a l'intersection la plus proche.
    Retourne (osmid, distance en m) de cette intersection, ou (None, None) si pas de reseau."""
    with neo4j.session() as s:
        rec = s.run(
            """
            MATCH (i:Intersection)
            WITH i, point.distance(point({latitude: i.latitude, longitude: i.longitude}),
                                   point({latitude: $lat, longitude: $lon})) AS d
            ORDER BY d LIMIT 1
            MERGE (r:Restaurant {mongo_id: $id})
            SET r.name = $nom, r.latitude = $lat, r.longitude = $lon
            WITH r, i, d
            OPTIONAL MATCH (r)-[ancien:PROCHE_DE]->()
            DELETE ancien
            MERGE (r)-[p:PROCHE_DE]->(i) SET p.distance = d
            RETURN i.osmid AS osmid, d
            """,
            id=id_restaurant, nom=nom, lat=lat, lon=lon,
        ).single()
    return (rec["osmid"], round(rec["d"], 1)) if rec else (None, None)



# --- Mongo -> format de l'API -----------------------------------------------------
def _ligne(d):
    a = d.get("adresse", {})
    return {
        "id": str(d["_id"]), "nom": d["nom"], "types_cuisine": d.get("types_cuisine", []),
        "rue": a.get("rue", ""), "ville": a.get("ville", ""), "ouvert": d.get("ouvert", False),
        "note": {"moyenne": d["note"]["moyenne"], "nb_avis": d["note"]["nb_avis"]},
        "nb_plats": len(d.get("menu", [])),
    }


def _adresse_mongo(adresse):
    p = adresse.position
    return {
        "rue": adresse.rue, "code_postal": adresse.code_postal, "ville": adresse.ville,
        "position": {"type": "Point", "coordinates": [p.longitude, p.latitude]},  # GeoJSON : [lon, lat]
    }


def _plat_mongo(plat: PlatEdition, id_plat=None):
    doc = {
        "_id": id_plat or ObjectId(), "nom": plat.nom, "prix": Decimal128(str(plat.prix)),
        "categorie": plat.categorie.value, "disponible": plat.disponible,
    }
    if plat.description:
        doc["description"] = plat.description
    return doc


def _cuisines(types):
    return [t.strip().lower() for t in types if t.strip()]


# --- Restaurants ------------------------------------------------------------------
@router.get("/restaurants", response_model=PageRestaurants, summary="Tous les restaurants (ouverts et fermes)")
def lister(
    mongo: MongoDep,
    q: str = Query("", description="filtre sur le nom (contient, sans tenir compte des majuscules)"),
    ouvert: bool | None = Query(None, description="vide : tous"),
    page: int = Query(1, ge=1),
    taille: int = Query(20, ge=1, le=100),
):
    """Contrairement a R1, renvoie aussi les restaurants **fermes**, tries par nom, page par page."""
    filtre = {}
    if q.strip():
        filtre["nom"] = {"$regex": re.escape(q.strip()), "$options": "i"}
    if ouvert is not None:
        filtre["ouvert"] = ouvert
    total = mongo.restaurants.count_documents(filtre)
    docs = (mongo.restaurants.find(filtre, {"nom": 1, "types_cuisine": 1, "adresse": 1, "ouvert": 1, "note": 1, "menu._id": 1})
            .collation({"locale": "fr"}).sort("nom", 1).skip((page - 1) * taille).limit(taille))
    return {"total": total, "restaurants": [_ligne(d) for d in docs]}


@router.post("/restaurants", status_code=201, summary="Ajouter un restaurant (MongoDB + Neo4j)")
def ajouter(mongo: MongoDep, neo4j: Neo4jDep, resto: RestaurantEdition) -> dict:
    """1. **MongoDB** : insere la fiche (menu vide, note a 0).
    2. **Neo4j** : cree le noeud `Restaurant` relie a l'intersection la plus proche.

    Retourne `{"id": ...}`. Le menu et les livreurs s'ajoutent ensuite."""
    oid = ObjectId()
    lat, lon = resto.adresse.position.latitude, resto.adresse.position.longitude
    doc = {
        "_id": oid, "nom": resto.nom.strip(), "types_cuisine": _cuisines(resto.types_cuisine),
        "adresse": _adresse_mongo(resto.adresse), "ouvert": resto.ouvert,
        "note": {"moyenne": 0, "somme": 0, "nb_avis": 0}, "menu": [],
    }
    mongo.restaurants.insert_one(doc)
    try:
        osmid, distance = _placer_dans_neo4j(neo4j, str(oid), doc["nom"], lat, lon)
    except Exception:
        mongo.restaurants.delete_one({"_id": oid})  # pas de restaurant a moitie cree
        raise
    if osmid:
        mongo.restaurants.update_one({"_id": oid}, {"$set": {"intersection_osmid": osmid, "distance_intersection_m": distance}})
    return {"id": str(oid)}


@router.put("/restaurants/{id_restaurant}", status_code=204, summary="Modifier un restaurant (MongoDB + Neo4j)", responses=INTROUVABLE)
def modifier(mongo: MongoDep, neo4j: Neo4jDep, id_restaurant: IdRestaurant, resto: RestaurantEdition):
    """Remplace nom, cuisines, adresse et ouverture (le menu et la note ne bougent pas).
    Neo4j est mis a jour : nom, position et intersection la plus proche."""
    oid = ObjectId(id_restaurant)
    r = mongo.restaurants.update_one({"_id": oid}, {"$set": {
        "nom": resto.nom.strip(), "types_cuisine": _cuisines(resto.types_cuisine),
        "adresse": _adresse_mongo(resto.adresse), "ouvert": resto.ouvert,
    }})
    if r.matched_count == 0:
        raise HTTPException(404, "Restaurant introuvable")
    p = resto.adresse.position
    osmid, distance = _placer_dans_neo4j(neo4j, id_restaurant, resto.nom.strip(), p.latitude, p.longitude)
    if osmid:
        mongo.restaurants.update_one({"_id": oid}, {"$set": {"intersection_osmid": osmid, "distance_intersection_m": distance}})


@router.delete(
    "/restaurants/{id_restaurant}",
    status_code=204,
    summary="Supprimer un restaurant (MongoDB + Neo4j)",
    responses=INTROUVABLE,
)
def supprimer(mongo: MongoDep, neo4j: Neo4jDep, id_restaurant: IdRestaurant):
    """Supprime :
    - **MongoDB** : le restaurant et ses avis ;
    - **Neo4j** : le noeud `Restaurant` (et son lien `PROCHE_DE`).

    Les commandes passees restent dans **Cassandra** (historique, litiges) ;
    une livraison deja en route va au bout (son itineraire est deja calcule)."""
    oid = ObjectId(id_restaurant)
    if mongo.restaurants.count_documents({"_id": oid}, limit=1) == 0:
        raise HTTPException(404, "Restaurant introuvable")
    with neo4j.session() as s:
        s.run("MATCH (r:Restaurant {mongo_id: $id}) DETACH DELETE r", id=id_restaurant)
    mongo.avis.delete_many({"id_restaurant": oid})
    mongo.restaurants.delete_one({"_id": oid})


# --- Menu -------------------------------------------------------------------------
@router.post("/restaurants/{id_restaurant}/plats", status_code=201, summary="Ajouter un plat au menu", responses=INTROUVABLE)
def ajouter_plat(mongo: MongoDep, id_restaurant: IdRestaurant, plat: PlatEdition) -> dict:
    """`$push` dans le menu integre. Retourne `{"id": ...}` du nouveau plat."""
    doc = _plat_mongo(plat)
    r = mongo.restaurants.update_one({"_id": ObjectId(id_restaurant)}, {"$push": {"menu": doc}})
    if r.matched_count == 0:
        raise HTTPException(404, "Restaurant introuvable")
    return {"id": str(doc["_id"])}


@router.put(
    "/restaurants/{id_restaurant}/plats/{id_plat}",
    status_code=204,
    summary="Modifier un plat du menu",
    responses=erreur(404, "Restaurant ou plat introuvable"),
)
def modifier_plat(mongo: MongoDep, id_restaurant: IdRestaurant, id_plat: IdPlat, plat: PlatEdition):
    """Remplace le plat a sa place dans le menu (operateur positionnel `menu.$`).
    Les commandes deja passees gardent l'ancien nom et l'ancien prix (copies dans Cassandra)."""
    pid = ObjectId(id_plat)
    r = mongo.restaurants.update_one(
        {"_id": ObjectId(id_restaurant), "menu._id": pid}, {"$set": {"menu.$": _plat_mongo(plat, pid)}}
    )
    if r.matched_count == 0:
        raise HTTPException(404, "Restaurant ou plat introuvable")


@router.delete(
    "/restaurants/{id_restaurant}/plats/{id_plat}",
    status_code=204,
    summary="Retirer un plat du menu",
    responses=erreur(404, "Restaurant ou plat introuvable"),
)
def supprimer_plat(mongo: MongoDep, id_restaurant: IdRestaurant, id_plat: IdPlat):
    """`$pull` dans le menu integre."""
    r = mongo.restaurants.update_one(
        {"_id": ObjectId(id_restaurant), "menu._id": ObjectId(id_plat)},
        {"$pull": {"menu": {"_id": ObjectId(id_plat)}}},
    )
    if r.matched_count == 0:
        raise HTTPException(404, "Restaurant ou plat introuvable")


# --- Livreurs (Neo4j) -------------------------------------------------------------
@router.get("/livreurs", response_model=list[LivreurAdmin], summary="Flotte de livreurs et leur statut (Neo4j)")
def livreurs(neo4j: Neo4jDep):
    """Flotte commune creee au demarrage (`NB_LIVREURS`). Pour en ajouter : `PUT /livreurs/{id}`."""
    return neo4j_livreurs.flotte(neo4j)


# --- Geocodage --------------------------------------------------------------------
@router.get("/geocodage", response_model=list[AdresseTrouvee], summary="Trouver la position d'une adresse (Base Adresse Nationale)")
def geocodage(q: str = Query(min_length=3, openapi_examples={"exemple": {"value": "12 rue Colbert Tours"}})):
    """Pour remplir latitude / longitude dans le formulaire d'ajout. Limite a l'Indre-et-Loire (37)."""
    url = BAN_URL + "?" + urllib.parse.urlencode({"q": q, "limit": 8})
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "dropmeal/1.0"}), timeout=8) as rep:
            data = json.load(rep)
    except Exception:
        raise HTTPException(502, "Service d'adresses injoignable")
    res = []
    for f in data.get("features", []):
        p = f["properties"]
        if not p.get("postcode", "").startswith("37"):
            continue
        lon, lat = f["geometry"]["coordinates"]
        rue = p.get("name", "")
        res.append({"libelle": p.get("label", rue), "rue": rue, "code_postal": p.get("postcode", ""),
                    "ville": p.get("city", ""), "position": {"latitude": lat, "longitude": lon}})
    return res
