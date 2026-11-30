"""Commandes, statuts et suivi : Cassandra (requetes Q1 a Q4b de cassandra/schema.cql).

POST /commandes est la seule route qui touche les 3 bases.
"""

from fastapi import APIRouter, Query

from ..db import CassandraDep, MongoDep, Neo4jDep
from ..parametres import IdClient, IdCommande, erreur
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

INTROUVABLE = erreur(404, "Commande introuvable")


@router.post(
    "/commandes",
    response_model=Commande,
    status_code=201,
    summary="Passer une commande (MongoDB + Neo4j + Cassandra)",
    responses={
        **erreur(404, "Restaurant ou plat introuvable"),
        **erreur(409, "Restaurant ferme ou plat indisponible"),
        **erreur(503, "Aucun livreur disponible autour du restaurant"),
    },
)
def passer_commande(
    commande: CommandeCreation,
    mongo: MongoDep,
    neo4j: Neo4jDep,
    cassandra: CassandraDep,
):
    """1. **MongoDB** : restaurant ouvert ? plats disponibles ? On relit le nom
       et le prix de chaque plat (le client n'envoie que les id) et on calcule le total.
    2. **Neo4j** : livreur disponible le plus proche du restaurant, par la route
       (meme logique que `GET /livreurs/proches`), puis il passe `en_livraison`.
    3. **Cassandra** : BATCH dans `commandes`, `commandes_par_client` et
       `statuts_par_commande` (statut `CREEE`)."""
    raise a_implementer()


@router.get(
    "/commandes/{id_commande}",
    response_model=Commande,
    summary="Q1 - Detail d'une commande",
    responses=INTROUVABLE,
)
def detail_commande(cassandra: CassandraDep, id_commande: IdCommande):
    """Table `commandes` : une lecture sur la cle primaire."""
    raise a_implementer()


@router.get(
    "/clients/{id_client}/commandes",
    response_model=list[CommandeResume],
    summary="Q2 - Historique des commandes d'un client",
)
def historique_client(
    cassandra: CassandraDep, id_client: IdClient, limite: int = Query(20, ge=1, le=100)
):
    """Table `commandes_par_client`, plus recentes d'abord (ordre de clustering).
    Liste vide si le client n'a jamais commande."""
    raise a_implementer()


@router.get(
    "/commandes/{id_commande}/statuts",
    response_model=list[EvenementStatut],
    summary="Q3 - Chronologie des statuts",
    responses=INTROUVABLE,
)
def statuts_commande(cassandra: CassandraDep, id_commande: IdCommande):
    """Table `statuts_par_commande`, du plus ancien au plus recent."""
    raise a_implementer()


@router.post(
    "/commandes/{id_commande}/statuts",
    status_code=204,
    summary="Changer le statut d'une commande",
    responses=INTROUVABLE,
)
def changer_statut(
    cassandra: CassandraDep, neo4j: Neo4jDep, id_commande: IdCommande, changement: ChangementStatut
):
    """Ajoute une ligne dans `statuts_par_commande` et met a jour `commandes.statut` (upsert).

    `ARRIVE` ou `ANNULEE` : le livreur redevient `disponible` dans Neo4j."""
    raise a_implementer()


@router.get(
    "/commandes/{id_commande}/trajet",
    response_model=list[PointGPS],
    summary="Q4 - Trajet GPS complet (litiges)",
    responses=INTROUVABLE,
)
def trajet_commande(cassandra: CassandraDep, id_commande: IdCommande):
    """Table `positions_par_commande`, tous les points dans l'ordre."""
    raise a_implementer()


@router.get(
    "/commandes/{id_commande}/position",
    response_model=PointGPS,
    summary="Q4b - Derniere position du livreur (suivi en direct)",
    responses=erreur(404, "Aucune position pour cette commande"),
)
def derniere_position(cassandra: CassandraDep, id_commande: IdCommande):
    """Table `positions_par_commande` : `ORDER BY temps DESC LIMIT 1`.
    Le client rappelle cette route toutes les 2-3 s."""
    raise a_implementer()
