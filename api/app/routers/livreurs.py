"""Livreurs : Neo4j pour la recherche (section 7 du notebook),
Cassandra pour l'historique GPS (Q5 de cassandra/schema.cql)."""

from datetime import date
from uuid import UUID

from fastapi import APIRouter, Query

from ..db import CassandraDep, Neo4jDep
from ..schemas import EtatLivreur, JourneeLivreur, LivreurCandidat, PositionGPS
from . import a_implementer

router = APIRouter(prefix="/livreurs", tags=["Livreurs (Neo4j + Cassandra)"])


@router.get("/proches", response_model=list[LivreurCandidat])
def livreurs_proches(
    neo4j: Neo4jDep,
    lat: float,
    lon: float,
    rayon: int = Query(2000, gt=0, le=10000, description="metres"),
    nb: int = Query(5, ge=1, le=20),
):
    """Livreurs disponibles classes par distance par la route jusqu'au point
    (trouver_livreur du notebook : filtre a vol d'oiseau puis Dijkstra GDS).
    Utilise aussi par POST /commandes."""
    raise a_implementer()


@router.put("/{id_livreur}", status_code=204)
def maj_livreur(neo4j: Neo4jDep, id_livreur: UUID, etat: EtatLivreur):
    """Position + statut du livreur dans Neo4j (toutes les 15-30 s) :
    MERGE (:Livreur), rattachement PROCHE_DE a l'intersection la plus proche."""
    raise a_implementer()


@router.post("/{id_livreur}/positions", status_code=204)
def envoyer_position(cassandra: CassandraDep, id_livreur: UUID, point: PositionGPS):
    """Point GPS envoye chaque seconde -> Cassandra :
    positions_par_livreur (toujours) + positions_par_commande (si en course)."""
    raise a_implementer()


@router.get("/{id_livreur}/positions", response_model=JourneeLivreur)
def journee_livreur(cassandra: CassandraDep, id_livreur: UUID, jour: date):
    """Q5 : positions d'un livreur sur une journee (detection de fraude),
    partition (id_livreur, jour)."""
    raise a_implementer()
