"""Ecritures du suivi de livraison dans Cassandra, partagees par les routes
(POST /commandes/{id}/statuts, POST /livreurs/{id}/positions) et par la simulation.
Colonnes : voir cassandra/schema.cql."""

from datetime import datetime, timezone

from cassandra.query import UNSET_VALUE, BatchStatement, BatchType

from .cql import preparer

MAJ_STATUT = "UPDATE commandes SET statut = ? WHERE id_commande = ?"
INS_STATUT = (
    "INSERT INTO statuts_par_commande (id_commande, temps, statut, id_livreur, position) "
    "VALUES (?, ?, ?, ?, ?)"
)
INS_POS_LIVREUR = (
    "INSERT INTO positions_par_livreur (id_livreur, jour, temps, id_commande, latitude, longitude) "
    "VALUES (?, ?, ?, ?, ?, ?)"
)
INS_POS_COMMANDE = (
    "INSERT INTO positions_par_commande (id_commande, temps, id_livreur, latitude, longitude) "
    "VALUES (?, ?, ?, ?, ?)"
)
STATUT = "SELECT statut FROM commandes WHERE id_commande = ?"


def ajouter_statut(cassandra, id_commande, statut, id_livreur=None, position=None):
    """BATCH : nouvelle ligne dans `statuts_par_commande` + `commandes.statut` mis a jour.
    `position` : (lat, lon) ou None. La commande doit exister (sinon l'UPDATE la creerait)."""
    batch = BatchStatement(batch_type=BatchType.LOGGED)
    batch.add(preparer(cassandra, MAJ_STATUT), (statut, id_commande))
    batch.add(preparer(cassandra, INS_STATUT), (
        id_commande, datetime.now(timezone.utc), statut,
        id_livreur or UNSET_VALUE, position if position else UNSET_VALUE,  # UNSET : pas de tombstone
    ))
    cassandra.execute(batch)


def ecrire_position(cassandra, id_livreur, lat, lon, id_commande=None, temps=None):
    """Toujours dans `positions_par_livreur`, et dans `positions_par_commande` si le livreur
    est en course. 2 partitions differentes : 2 ecritures asynchrones (pas de BATCH)."""
    temps = temps or datetime.now(timezone.utc)
    if temps.tzinfo is None:  # une date sans fuseau est consideree UTC
        temps = temps.replace(tzinfo=timezone.utc)
    futurs = [cassandra.execute_async(
        preparer(cassandra, INS_POS_LIVREUR),
        (id_livreur, temps.astimezone(timezone.utc).date(), temps, id_commande or UNSET_VALUE, lat, lon),
    )]
    if id_commande:
        futurs.append(cassandra.execute_async(
            preparer(cassandra, INS_POS_COMMANDE), (id_commande, temps, id_livreur, lat, lon)))
    for f in futurs:
        f.result()


def statut_actuel(cassandra, id_commande):
    ligne = cassandra.execute(preparer(cassandra, STATUT), (id_commande,)).one()
    return ligne.statut if ligne else None
