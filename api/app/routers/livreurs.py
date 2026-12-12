"""Livreurs : Neo4j pour leur statut (flotte commune, voir app/neo4j_livreurs.py),
Cassandra pour l'historique GPS (Q5 de cassandra/schema.cql).

Pendant une livraison, les points GPS sont ecrits par la simulation (app/simulation.py) ;
POST /livreurs/{id}/positions reste disponible pour une vraie appli livreur."""

from datetime import date

from fastapi import APIRouter, Query

from .. import neo4j_livreurs, suivi
from ..cql import en_dict, preparer
from ..db import CassandraDep, Neo4jDep
from ..parametres import IdLivreur
from ..schemas import EtatLivreur, JourneeLivreur, PositionGPS

router = APIRouter(prefix="/livreurs", tags=["Livreurs (Neo4j + Cassandra)"])

# Requête CQL (colonnes : voir cassandra/schema.cql)
Q5 = "SELECT temps, latitude, longitude FROM positions_par_livreur WHERE id_livreur = ? AND jour = ?"


@router.put("/{id_livreur}", status_code=204, summary="Ajouter un livreur a la flotte / changer son statut (Neo4j)")
def maj_livreur(neo4j: Neo4jDep, id_livreur: IdLivreur, etat: EtatLivreur):
    """`MERGE (:Livreur {id}) SET statut`. La flotte de depart est creee au demarrage de l'API
    (`NB_LIVREURS`, 10 par defaut)."""
    neo4j_livreurs.maj_livreur(neo4j, str(id_livreur), etat.statut.value)


@router.post("/{id_livreur}/positions", status_code=204, summary="Point GPS (Cassandra, chaque seconde)")
def envoyer_position(cassandra: CassandraDep, id_livreur: IdLivreur, point: PositionGPS):
    """Ecrit dans `positions_par_livreur` (toujours) et dans
    `positions_par_commande` (seulement si `id_commande` est renseigne)."""
    suivi.ecrire_position(cassandra, id_livreur, point.position.latitude, point.position.longitude,
                          point.id_commande, point.temps)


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
    lignes = cassandra.execute(preparer(cassandra, Q5), (id_livreur, jour))
    return {"id_livreur": id_livreur, "jour": jour, "points": [en_dict(l) for l in lignes]}