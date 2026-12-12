"""Commandes, statuts et suivi : Cassandra (requetes Q1 a Q4b de cassandra/schema.cql).

POST /commandes est la seule route qui touche les 3 bases.
"""

from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID, uuid4

from bson import ObjectId
from bson.decimal128 import Decimal128
from cassandra.query import UNSET_VALUE, BatchStatement, BatchType
from fastapi import APIRouter, HTTPException, Query

from .. import itineraire, neo4j_livreurs, simulation, suivi
from ..cql import en_dict, preparer
from ..db import CassandraDep, MongoDep, Neo4jDep
from ..parametres import IdClient, IdCommande, erreur
from ..schemas import (
    ChangementStatut,
    Commande,
    CommandeCreation,
    CommandeResume,
    EvenementStatut,
    Itineraire,
    PointGPS,
)

router = APIRouter(tags=["Commandes (Cassandra)"])

INTROUVABLE = erreur(404, "Commande introuvable")

# Requêtes CQL (colonnes : voir cassandra/schema.cql)
Q1 = "SELECT * FROM commandes WHERE id_commande = ?"
Q2 = "SELECT * FROM commandes_par_client WHERE id_client = ? LIMIT ?"
Q3 = "SELECT temps, statut, id_livreur, position FROM statuts_par_commande WHERE id_commande = ?"
Q4 = "SELECT temps, latitude, longitude FROM positions_par_commande WHERE id_commande = ?"
Q4B = (
    "SELECT temps, latitude, longitude FROM positions_par_commande "
    "WHERE id_commande = ? ORDER BY temps DESC LIMIT 1"
)
EXISTE = "SELECT id_livreur FROM commandes WHERE id_commande = ?"
INS_STATUT = suivi.INS_STATUT
INS_COMMANDE = (
    "INSERT INTO commandes (id_commande, date_commande, id_client, id_restaurant, nom_restaurant, "
    "id_livreur, adresse_livraison, plats, prix_total, statut) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"
)
INS_PAR_CLIENT = (
    "INSERT INTO commandes_par_client (id_client, date_commande, id_commande, nom_restaurant, prix_total) "
    "VALUES (?, ?, ?, ?, ?)"
)


def _commande_existante(cassandra, id_commande):
    """Retourne la ligne (id_livreur) ou lève 404. Indispensable avant un UPDATE :
    en CQL, un UPDATE sur une commande inconnue créerait une commande fantôme."""
    ligne = cassandra.execute(preparer(cassandra, EXISTE), (id_commande,)).one()
    if ligne is None:
        raise HTTPException(404, "Commande introuvable")
    return ligne


def _position_resto(resto):
    """Document MongoDB -> (lat, lon). GeoJSON : coordinates = [longitude, latitude]."""
    lon, lat = resto["adresse"]["position"]["coordinates"]
    return lat, lon


def enregistrer_commande(cassandra, id_client, id_restaurant, nom_restaurant, adresse, lignes, id_livreur=None):
    """Étape 3 de POST /commandes : BATCH dans les 3 tables (statut CREEE).

    `adresse` : schemas.Adresse. `lignes` : liste de dict {id_plat, nom, prix_unitaire (Decimal), quantite},
    déjà relues dans MongoDB. Retourne un dict au format `Commande`."""
    id_commande, maintenant = uuid4(), datetime.now(timezone.utc)
    total = sum(l["prix_unitaire"] * l["quantite"] for l in lignes)
    adr = (adresse.rue, adresse.code_postal, adresse.ville,
           (adresse.position.latitude, adresse.position.longitude))  # UDT = tuple, dans l'ordre du schema.cql
    plats = [(l["id_plat"], l["nom"], l["prix_unitaire"], l["quantite"]) for l in lignes]
    livreur = id_livreur or UNSET_VALUE  # UNSET : pas d'écriture (None créerait un tombstone)

    batch = BatchStatement(batch_type=BatchType.LOGGED)
    batch.add(preparer(cassandra, INS_COMMANDE),
              (id_commande, maintenant, id_client, id_restaurant, nom_restaurant, livreur, adr, plats, total, "CREEE"))
    batch.add(preparer(cassandra, INS_PAR_CLIENT), (id_client, maintenant, id_commande, nom_restaurant, total))
    batch.add(preparer(cassandra, INS_STATUT), (id_commande, maintenant, "CREEE", livreur, UNSET_VALUE))
    cassandra.execute(batch)

    return {
        "id_commande": id_commande, "date_commande": maintenant, "id_client": id_client,
        "id_restaurant": id_restaurant, "nom_restaurant": nom_restaurant, "id_livreur": id_livreur,
        "adresse_livraison": adresse.model_dump(),
        "plats": [dict(l) for l in lignes], "prix_total": total, "statut": "CREEE",
    }



@router.post(
    "/commandes",
    response_model=Commande,
    status_code=201,
    summary="Passer une commande (MongoDB + Neo4j + Cassandra)",
    responses={
        **erreur(404, "Restaurant ou plat introuvable"),
        **erreur(409, "Restaurant ferme ou plat indisponible"),
        **erreur(503, "Aucun livreur disponible"),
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
    2. **Neo4j** : un livreur `disponible` pris au hasard dans la flotte, qui passe `en_livraison`.
    3. **Cassandra** : BATCH dans `commandes`, `commandes_par_client` et
       `statuts_par_commande` (statut `CREEE`).
    4. **Neo4j** : itineraire restaurant -> client (plus court chemin), puis la livraison
       est simulee (statuts + un point GPS par seconde, voir `app/simulation.py`)."""
    # 1. MongoDB : restaurant ouvert, plats disponibles, nom et prix relus
    resto = mongo.restaurants.find_one({"_id": ObjectId(commande.id_restaurant)})
    if resto is None:
        raise HTTPException(404, "Restaurant introuvable")
    if not resto["ouvert"]:
        raise HTTPException(409, "Restaurant ferme")
    menu = {str(p["_id"]): p for p in resto["menu"]}
    lignes = []
    for l in commande.plats:
        plat = menu.get(l.id_plat)
        if plat is None:
            raise HTTPException(404, f"Plat introuvable : {l.id_plat}")
        if not plat["disponible"]:
            raise HTTPException(409, f"Plat indisponible : {plat['nom']}")
        prix = plat["prix"].to_decimal() if isinstance(plat["prix"], Decimal128) else Decimal(str(plat["prix"]))
        lignes.append({"id_plat": l.id_plat, "nom": plat["nom"], "prix_unitaire": prix, "quantite": l.quantite})

    # 2. Neo4j : un livreur disponible (au hasard), passé `en_livraison`
    id_livreur = neo4j_livreurs.reserver_livreur(neo4j)
    if id_livreur is None:
        raise HTTPException(503, "Aucun livreur disponible, reessayez dans un instant")

    # 3. Cassandra : si l'écriture échoue, on rend le livreur
    try:
        cree = enregistrer_commande(
            cassandra, commande.id_client, commande.id_restaurant, resto["nom"],
            commande.adresse_livraison, lignes, UUID(id_livreur))
    except Exception:
        neo4j_livreurs.liberer_livreur(neo4j, id_livreur)
        raise

    # 4. Neo4j : itinéraire, puis livraison simulée en arrière-plan
    trajet = itineraire.calculer(
        neo4j, commande.id_restaurant, _position_resto(resto),
        (commande.adresse_livraison.position.latitude, commande.adresse_livraison.position.longitude))
    simulation.lancer(cassandra, neo4j, cree["id_commande"], UUID(id_livreur), trajet)
    return cree


@router.get(
    "/commandes/{id_commande}",
    response_model=Commande,
    summary="Q1 - Detail d'une commande",
    responses=INTROUVABLE,
)
def detail_commande(cassandra: CassandraDep, id_commande: IdCommande):
    """Table `commandes` : une lecture sur la cle primaire."""
    ligne = cassandra.execute(preparer(cassandra, Q1), (id_commande,)).one()
    if ligne is None:
        raise HTTPException(404, "Commande introuvable")
    return en_dict(ligne)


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
    lignes = cassandra.execute(preparer(cassandra, Q2), (id_client, limite))
    return [en_dict(l) for l in lignes]


@router.get(
    "/commandes/{id_commande}/statuts",
    response_model=list[EvenementStatut],
    summary="Q3 - Chronologie des statuts",
    responses=INTROUVABLE,
)
def statuts_commande(cassandra: CassandraDep, id_commande: IdCommande):
    """Table `statuts_par_commande`, du plus ancien au plus recent."""
    _commande_existante(cassandra, id_commande)
    lignes = cassandra.execute(preparer(cassandra, Q3), (id_commande,))
    return [en_dict(l) for l in lignes]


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
    id_livreur = _commande_existante(cassandra, id_commande).id_livreur
    statut = changement.statut.value
    p = changement.position
    if id_livreur and statut in ("ARRIVE", "ANNULEE"):  # le livreur est de nouveau libre
        neo4j_livreurs.liberer_livreur(neo4j, str(id_livreur))
    suivi.ajouter_statut(cassandra, id_commande, statut, id_livreur, (p.latitude, p.longitude) if p else None)


@router.get(
    "/commandes/{id_commande}/trajet",
    response_model=list[PointGPS],
    summary="Q4 - Trajet GPS complet (litiges)",
    responses=INTROUVABLE,
)
def trajet_commande(cassandra: CassandraDep, id_commande: IdCommande):
    """Table `positions_par_commande`, tous les points dans l'ordre."""
    _commande_existante(cassandra, id_commande)
    lignes = cassandra.execute(preparer(cassandra, Q4), (id_commande,))
    return [en_dict(l) for l in lignes]


@router.get(
    "/commandes/{id_commande}/itineraire",
    response_model=Itineraire,
    summary="Itineraire restaurant -> client (Neo4j, plus court chemin)",
    responses=INTROUVABLE,
)
def itineraire_commande(cassandra: CassandraDep, mongo: MongoDep, neo4j: Neo4jDep, id_commande: IdCommande):
    """**Cassandra** (Q1) : restaurant et adresse de livraison de la commande.
    **MongoDB** : position du restaurant.
    **Neo4j** : Dijkstra sur le reseau routier de Tours (`ROUTE.length`), du croisement
    le plus proche du restaurant (`PROCHE_DE`) a celui le plus proche du client.

    `duree_s` : duree du trajet a la vitesse de la simulation. Le livreur part au statut `DEPART`."""
    ligne = cassandra.execute(preparer(cassandra, Q1), (id_commande,)).one()
    if ligne is None:
        raise HTTPException(404, "Commande introuvable")
    resto = mongo.restaurants.find_one({"_id": ObjectId(ligne.id_restaurant)}, {"adresse.position": 1})
    pos = ligne.adresse_livraison.position
    if resto is None:  # restaurant supprime depuis : on part de l'adresse du client
        return itineraire.calculer(neo4j, ligne.id_restaurant, (pos.latitude, pos.longitude),
                                   (pos.latitude, pos.longitude))
    return itineraire.calculer(neo4j, ligne.id_restaurant, _position_resto(resto), (pos.latitude, pos.longitude))


@router.get(
    "/commandes/{id_commande}/position",
    response_model=PointGPS,
    summary="Q4b - Derniere position du livreur (suivi en direct)",
    responses=erreur(404, "Aucune position pour cette commande"),
)
def derniere_position(cassandra: CassandraDep, id_commande: IdCommande):
    """Table `positions_par_commande` : `ORDER BY temps DESC LIMIT 1`.
    Le client rappelle cette route toutes les 2-3 s."""
    ligne = cassandra.execute(preparer(cassandra, Q4B), (id_commande,)).one()
    if ligne is None:
        raise HTTPException(404, "Aucune position pour cette commande")
    return en_dict(ligne)