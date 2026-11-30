"""Livreurs : Neo4j pour la recherche (section 7 du notebook),
Cassandra pour l'historique GPS (Q5 de cassandra/schema.cql)."""

from datetime import date

from fastapi import APIRouter, Query

from ..db import CassandraDep, Neo4jDep
from ..parametres import OBJECT_ID, IdLivreur, erreur
from ..schemas import EtatLivreur, JourneeLivreur, LivreurCandidat, PositionGPS
from . import a_implementer

router = APIRouter(prefix="/livreurs", tags=["Livreurs (Neo4j + Cassandra)"])


@router.get(
    "/proches",
    response_model=list[LivreurCandidat],
    summary="Livreurs disponibles les plus proches d'un restaurant",
    responses=erreur(404, "Restaurant absent de Neo4j (lancer neo4j/restaurants.py)"),
)
def livreurs_proches(
    neo4j: Neo4jDep,
    id_restaurant: str = Query(
        pattern=OBJECT_ID,
        description="`_id` MongoDB = `Restaurant.mongo_id` dans Neo4j",
        openapi_examples={"exemple": {"value": "665f1c2e9b1e8a3d4c5b6a71"}},
    ),
    rayon: int = Query(2000, gt=0, le=10000, description="en metres, a vol d'oiseau"),
    nb: int = Query(5, ge=1, le=20, description="nombre de candidats a comparer"),
):
    """`trouver_livreur` du notebook, a partir du noeud `(:Restaurant {mongo_id})` :

    1. filtre a vol d'oiseau : livreurs `disponible`, vus il y a moins de 2 min,
       a moins de `rayon` m de `Restaurant.position` (index spatial) ;
    2. Dijkstra (GDS) de l'intersection `PROCHE_DE` de chaque livreur jusqu'a
       l'intersection `PROCHE_DE` du restaurant.

    Resultat trie par distance par la route. Liste vide : aucun livreur."""
    raise a_implementer()


@router.put("/{id_livreur}", status_code=204, summary="Etat du livreur (Neo4j, toutes les 15-30 s)")
def maj_livreur(neo4j: Neo4jDep, id_livreur: IdLivreur, etat: EtatLivreur):
    """`maj_livreur` du notebook : `MERGE (:Livreur {id})`, position, statut, `maj = datetime()`
    et rattachement `PROCHE_DE` a l'intersection la plus proche."""
    raise a_implementer()


@router.post("/{id_livreur}/positions", status_code=204, summary="Point GPS (Cassandra, chaque seconde)")
def envoyer_position(cassandra: CassandraDep, id_livreur: IdLivreur, point: PositionGPS):
    """Ecrit dans `positions_par_livreur` (toujours) et dans
    `positions_par_commande` (seulement si `id_commande` est renseigne)."""
    raise a_implementer()


@router.get(
    "/{id_livreur}/positions",
    response_model=JourneeLivreur,
    summary="Q5 - Positions d'un livreur sur une journee",
)
def journee_livreur(
    cassandra: CassandraDep,
    id_livreur: IdLivreur,
    jour: date = Query(openapi_examples={"exemple": {"value": "2026-11-22"}}),
):
    """Table `positions_par_livreur`, partition `(id_livreur, jour)` (detection de fraude).
    `points` vide si le livreur n'a pas travaille ce jour-la."""
    raise a_implementer()
