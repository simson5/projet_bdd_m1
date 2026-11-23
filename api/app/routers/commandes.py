"""Commandes, statuts et suivi : Cassandra (requetes Q1 a Q4b de cassandra/schema.cql).

POST /commandes est la seule route qui touche les 3 bases.
"""

from uuid import UUID

from fastapi import APIRouter, Query

from ..db import CassandraDep, MongoDep, Neo4jDep
from ..schemas import (
    ChangementStatut,
    Commande,
    CommandeCreation,
    CommandeResume,
    EvenementStatut,
    PointGPS,
)
from . import a_implementer

router = APIRouter(tags=["Commandes (Cassandra)"])


@router.post("/commandes", response_model=Commande, status_code=201)
def passer_commande(
    commande: CommandeCreation,
    mongo: MongoDep,
    neo4j: Neo4jDep,
    cassandra: CassandraDep,
):
    """Orchestration :
    1. MongoDB : restaurant ouvert ? plats disponibles ? nom et prix des plats ;
    2. Neo4j   : livreur disponible le plus proche du restaurant (par la route) ;
    3. Cassandra : BATCH dans commandes + commandes_par_client + statuts_par_commande
       (statut CREEE)."""
    raise a_implementer()


@router.get("/commandes/{id_commande}", response_model=Commande)
def detail_commande(cassandra: CassandraDep, id_commande: UUID):
    """Q1 : detail d'une commande (table commandes)."""
    raise a_implementer()


@router.get("/clients/{id_client}/commandes", response_model=list[CommandeResume])
def historique_client(cassandra: CassandraDep, id_client: UUID, limite: int = Query(20, le=100)):
    """Q2 : historique d'un client, plus recentes d'abord (commandes_par_client)."""
    raise a_implementer()


@router.get("/commandes/{id_commande}/statuts", response_model=list[EvenementStatut])
def statuts_commande(cassandra: CassandraDep, id_commande: UUID):
    """Q3 : chronologie des statuts (statuts_par_commande)."""
    raise a_implementer()


@router.post("/commandes/{id_commande}/statuts", status_code=204)
def changer_statut(
    cassandra: CassandraDep, neo4j: Neo4jDep, id_commande: UUID, changement: ChangementStatut
):
    """Nouveau statut : ligne dans statuts_par_commande + upsert de commandes.statut.
    ARRIVE ou ANNULEE : le livreur redevient `disponible` dans Neo4j."""
    raise a_implementer()


@router.get("/commandes/{id_commande}/trajet", response_model=list[PointGPS])
def trajet_commande(cassandra: CassandraDep, id_commande: UUID):
    """Q4 : trajet GPS complet de la livraison (litiges) - positions_par_commande."""
    raise a_implementer()


@router.get("/commandes/{id_commande}/position", response_model=PointGPS)
def derniere_position(cassandra: CassandraDep, id_commande: UUID):
    """Q4b : suivi en direct par le client, derniere position
    (ORDER BY temps DESC LIMIT 1)."""
    raise a_implementer()
