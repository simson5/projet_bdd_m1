"""Livreurs : Neo4j pour leur restaurant et leur statut,
Cassandra pour l'historique GPS (Q5 de cassandra/schema.cql)."""

from datetime import date, datetime, timezone

from cassandra.query import UNSET_VALUE
from fastapi import APIRouter, Query

from .. import neo4j_livreurs
from ..cql import en_dict, preparer
from ..db import CassandraDep, Neo4jDep
from ..parametres import IdLivreur
from ..schemas import EtatLivreur, JourneeLivreur, PositionGPS

router = APIRouter(prefix="/livreurs", tags=["Livreurs (Neo4j + Cassandra)"])

# Requêtes CQL (colonnes : voir cassandra/schema.cql)
INS_POS_LIVREUR = (
    "INSERT INTO positions_par_livreur (id_livreur, jour, temps, id_commande, latitude, longitude) "
    "VALUES (?, ?, ?, ?, ?, ?)"
)
INS_POS_COMMANDE = (
    "INSERT INTO positions_par_commande (id_commande, temps, id_livreur, latitude, longitude) "
    "VALUES (?, ?, ?, ?, ?)"
)
Q5 = "SELECT temps, latitude, longitude FROM positions_par_livreur WHERE id_livreur = ? AND jour = ?"


@router.put("/{id_livreur}", status_code=204, summary="Rattacher un livreur a son restaurant / changer son statut (Neo4j)")
def maj_livreur(neo4j: Neo4jDep, id_livreur: IdLivreur, etat: EtatLivreur):
    """`MERGE (:Livreur {id})` avec son `id_restaurant` et son statut."""
    neo4j_livreurs.maj_livreur(neo4j, str(id_livreur), etat.id_restaurant, etat.statut.value)


@router.post("/{id_livreur}/positions", status_code=204, summary="Point GPS (Cassandra, chaque seconde)")
def envoyer_position(cassandra: CassandraDep, id_livreur: IdLivreur, point: PositionGPS):
    """Ecrit dans `positions_par_livreur` (toujours) et dans
    `positions_par_commande` (seulement si `id_commande` est renseigne)."""
    temps = point.temps or datetime.now(timezone.utc)
    if temps.tzinfo is None:  # une date sans fuseau est considérée UTC
        temps = temps.replace(tzinfo=timezone.utc)
    lat, lon = point.position.latitude, point.position.longitude

    # 2 écritures asynchrones (partitions différentes : pas de BATCH), puis on attend les 2
    futurs = [cassandra.execute_async(
        preparer(cassandra, INS_POS_LIVREUR),
        (id_livreur, temps.astimezone(timezone.utc).date(), temps, point.id_commande or UNSET_VALUE, lat, lon),
    )]
    if point.id_commande:
        futurs.append(cassandra.execute_async(
            preparer(cassandra, INS_POS_COMMANDE), (point.id_commande, temps, id_livreur, lat, lon)))
    for f in futurs:
        f.result()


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