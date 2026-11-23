"""Restaurants, menus et avis : MongoDB (requetes R1 a R7 de mongo/exemple.js)."""

from fastapi import APIRouter, Query

from ..db import MongoDep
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


@router.get("", response_model=list[RestaurantResume])
def lister_restaurants(mongo: MongoDep, ville: str = "Tours"):
    """R1 : restaurants ouverts d'une ville, mieux notes d'abord.
    Index { adresse.ville: 1, note.moyenne: -1 }."""
    raise a_implementer()


@router.get("/proches", response_model=list[RestaurantResume])
def restaurants_proches(
    mongo: MongoDep,
    lat: float,
    lon: float,
    rayon: int = Query(1500, gt=0, le=10000, description="metres"),
):
    """R2 : restaurants ouverts autour du client ($geoNear, index 2dsphere).
    Attention : GeoJSON = [lon, lat]."""
    raise a_implementer()


@router.get("/recherche", response_model=list[RestaurantResume])
def rechercher_restaurants(mongo: MongoDep, q: str = Query(min_length=2)):
    """R3 : recherche plein texte sur le nom, la cuisine et les plats ($text)."""
    raise a_implementer()


@router.get("/{id_restaurant}", response_model=Restaurant)
def fiche_restaurant(mongo: MongoDep, id_restaurant: str, disponibles: bool = True):
    """Fiche du restaurant + menu integre.
    R5 : avec disponibles=true, seulement les plats disponibles ($filter)."""
    raise a_implementer()


@router.patch("/{id_restaurant}", status_code=204)
def ouvrir_fermer(mongo: MongoDep, id_restaurant: str, corps: Ouverture):
    """Admin : ouvrir / fermer le restaurant (champ `ouvert`)."""
    raise a_implementer()


@router.patch("/{id_restaurant}/plats/{id_plat}", status_code=204)
def disponibilite_plat(mongo: MongoDep, id_restaurant: str, id_plat: str, corps: Disponibilite):
    """R4 : rupture de stock d'un plat (operateur positionnel menu.$)."""
    raise a_implementer()


@router.get("/{id_restaurant}/avis", response_model=list[Avis])
def derniers_avis(mongo: MongoDep, id_restaurant: str, limite: int = Query(10, le=50)):
    """R7 : derniers avis du restaurant (index { id_restaurant: 1, date: -1 })."""
    raise a_implementer()


@router.post("/{id_restaurant}/avis", status_code=201)
def noter_restaurant(mongo: MongoDep, id_restaurant: str, avis: AvisCreation):
    """R6 : insere l'avis puis recalcule la note (update en pipeline, atomique).
    Un seul avis par commande : index unique -> erreur 11000 a renvoyer en 409."""
    raise a_implementer()
