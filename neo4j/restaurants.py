"""Recopie les restaurants de MongoDB dans Neo4j.

Modele (idee reprise de construire_bases.py) :

    (:Restaurant {mongo_id, nom, position: point})-[:PROCHE_DE]->(:Intersection)

- MongoDB reste la source de verite (nom, adresse, menu...). Neo4j ne garde
  que ce qu'il faut pour les calculs : l'id Mongo, le nom (lisibilite),
  la position et l'intersection la plus proche.
- Le lien va dans un seul sens : Neo4j `mongo_id` -> Mongo `_id`. On ne stocke
  pas l'intersection dans Mongo, pour n'avoir qu'un seul endroit a maintenir.
- `PROCHE_DE` est calcule une fois ici : la recherche de livreur part
  directement de l'intersection du restaurant (pas de recherche de
  l'intersection la plus proche a chaque commande).

A relancer apres chaque changement des restaurants dans Mongo
(ajout, suppression, adresse). Le script est idempotent.

Prerequis : reseau routier importe (notebook) et restaurants charges
(mongo/schema.js + mongo/exemple.js).

Lancement, depuis la racine du projet (venv de l'API active) :
    python neo4j/restaurants.py
"""

import os

from neo4j import GraphDatabase
from pymongo import MongoClient

MONGO_URI = os.environ.get("MONGO_URI", "mongodb://localhost:27017")
MONGO_DB = os.environ.get("MONGO_DB", "livraison")
NEO4J_URI = os.environ.get("NEO4J_URI", "bolt://localhost:7687")
NEO4J_AUTH = (os.environ.get("NEO4J_USER", "neo4j"), os.environ.get("NEO4J_PASSWORD", "password"))


def lire_restaurants(db):
    rows = []
    for r in db.restaurants.find({}, {"nom": 1, "adresse.position": 1}):
        lon, lat = r["adresse"]["position"]["coordinates"]  # GeoJSON : [lon, lat]
        rows.append({"mongo_id": str(r["_id"]), "nom": r["nom"], "lat": lat, "lon": lon})
    return rows


def synchroniser(driver, rows):
    with driver.session() as session:
        session.run(
            "CREATE CONSTRAINT restaurant_id IF NOT EXISTS "
            "FOR (r:Restaurant) REQUIRE r.mongo_id IS UNIQUE"
        )
        session.run(
            "CREATE POINT INDEX restaurant_position IF NOT EXISTS "
            "FOR (r:Restaurant) ON (r.position)"
        )
        if session.run("MATCH (i:Intersection) RETURN count(i) AS c").single()["c"] == 0:
            raise SystemExit("Aucune intersection dans Neo4j : importer d'abord le reseau (notebook).")

        # Creation / mise a jour + rattachement a l'intersection la plus proche
        session.run(
            """
            UNWIND $rows AS row
            MERGE (r:Restaurant {mongo_id: row.mongo_id})
            SET r.nom = row.nom,
                r.position = point({latitude: row.lat, longitude: row.lon})
            WITH r
            OPTIONAL MATCH (r)-[ancien:PROCHE_DE]->()
            DELETE ancien
            WITH DISTINCT r
            CALL (r) {
              MATCH (i:Intersection)
              RETURN i
              ORDER BY point.distance(point({latitude: i.latitude, longitude: i.longitude}), r.position)
              LIMIT 1
            }
            CREATE (r)-[:PROCHE_DE]->(i)
            """,
            rows=rows,
        ).consume()

        # Restaurants supprimes de Mongo -> supprimes de Neo4j
        supprimes = session.run(
            "MATCH (r:Restaurant) WHERE NOT r.mongo_id IN $ids DETACH DELETE r RETURN count(*) AS c",
            ids=[r["mongo_id"] for r in rows],
        ).single()["c"]

        resultat = session.run(
            """
            MATCH (r:Restaurant)-[:PROCHE_DE]->(i:Intersection)
            RETURN r.nom AS nom, i.osmid AS osmid,
                   round(point.distance(r.position,
                         point({latitude: i.latitude, longitude: i.longitude}))) AS ecart_m
            ORDER BY nom
            """
        ).data()
    return resultat, supprimes


if __name__ == "__main__":
    mongo = MongoClient(MONGO_URI, serverSelectionTimeoutMS=3000)
    rows = lire_restaurants(mongo[MONGO_DB])
    mongo.close()

    # notifications coupees : au 1er passage Neo4j previent que `nom` n'existe pas encore
    with GraphDatabase.driver(NEO4J_URI, auth=NEO4J_AUTH, notifications_min_severity="OFF") as driver:
        resultat, supprimes = synchroniser(driver, rows)

    print(f"{len(rows)} restaurants dans Neo4j ({supprimes} supprime(s)) :")
    for r in resultat:
        print(f"  {r['nom']} -> intersection {r['osmid']} (a {r['ecart_m']:.0f} m)")
