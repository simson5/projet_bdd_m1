"""Restaurants, menus et avis : MongoDB (requetes R1 a R7 de mongo/exemple.js)."""

from fastapi import APIRouter, Query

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
from . import a_implementer

router = APIRouter(prefix="/restaurants", tags=["Restaurants (MongoDB)"])

INTROUVABLE = erreur(404, "Restaurant introuvable")


@router.get("", response_model=list[RestaurantResume], summary="R1 - Restaurants ouverts d'une ville")
def lister_restaurants(
    mongo: MongoDep,
    ville: str = Query("Tours", openapi_examples={"exemple": {"value": "Tours"}}),
):
    """Restaurants **ouverts** d'une ville, mieux notes d'abord.

    Index `{adresse.ville: 1, note.moyenne: -1}`."""
    raise a_implementer()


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
    raise a_implementer()


@router.get("/recherche", response_model=list[RestaurantResume], summary="R3 - Recherche plein texte")
def rechercher_restaurants(
    mongo: MongoDep,
    q: str = Query(min_length=2, openapi_examples={"exemple": {"value": "pizza"}}),
):
    """Recherche sur le nom du restaurant, la cuisine et le nom des plats
    (`$text`, index texte en francais), meilleur score d'abord."""
    raise a_implementer()


@router.get(
    "/{id_restaurant}",
    response_model=Restaurant,
    summary="R5 - Fiche et menu d'un restaurant",
    responses=INTROUVABLE,
)
def fiche_restaurant(mongo: MongoDep, id_restaurant: IdRestaurant, disponibles: bool = True):
    """Fiche du restaurant avec son menu integre.

    `disponibles=true` : seulement les plats disponibles (`$filter`)."""
    raise a_implementer()


@router.patch(
    "/{id_restaurant}",
    status_code=204,
    summary="Ouvrir / fermer un restaurant (admin)",
    responses=INTROUVABLE,
)
def ouvrir_fermer(mongo: MongoDep, id_restaurant: IdRestaurant, corps: Ouverture):
    """Change le champ `ouvert` (pause, fermeture exceptionnelle).
    Un restaurant ferme n'apparait plus dans R1 / R2 et refuse les commandes."""
    raise a_implementer()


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
    raise a_implementer()


@router.get(
    "/{id_restaurant}/avis",
    response_model=list[Avis],
    summary="R7 - Derniers avis d'un restaurant",
    responses=INTROUVABLE,
)
def derniers_avis(mongo: MongoDep, id_restaurant: IdRestaurant, limite: int = Query(10, ge=1, le=50)):
    """Avis les plus recents d'abord (index `{id_restaurant: 1, date: -1}`)."""
    raise a_implementer()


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
    raise a_implementer()
