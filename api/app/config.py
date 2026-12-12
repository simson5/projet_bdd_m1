"""Adresses des bases, lues dans les variables d'environnement.

Valeurs par defaut : API lancee sur la machine (localhost).
API lancee dans un conteneur du reseau dropmeal-net : mettre les noms
de service (MONGO_URI=mongodb://mongo:27017, CASSANDRA_HOST=cassandra,
NEO4J_URI=bolt://neo4j:7687).
"""

import os

MONGO_URI = os.environ.get("MONGO_URI", "mongodb://localhost:27017")
MONGO_DB = os.environ.get("MONGO_DB", "livraison")

CASSANDRA_HOST = os.environ.get("CASSANDRA_HOST", "localhost")
CASSANDRA_PORT = int(os.environ.get("CASSANDRA_PORT", "9042"))
CASSANDRA_KEYSPACE = os.environ.get("CASSANDRA_KEYSPACE", "livraison")

NEO4J_URI = os.environ.get("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.environ.get("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.environ.get("NEO4J_PASSWORD", "password")

# Livreurs : une flotte commune (pas rattachee a un restaurant), creee au demarrage
NB_LIVREURS = int(os.environ.get("NB_LIVREURS", "10"))

# Simulation de la livraison (statuts + un point GPS par seconde dans Cassandra)
SIMULATION = os.environ.get("SIMULATION", "1") == "1"
SIMULATION_PREPARATION_S = int(os.environ.get("SIMULATION_PREPARATION_S", "10"))
# vitesse du livreur en m/s : acceleree pour la demo (15 m/s ~ 54 km/h)
SIMULATION_VITESSE_MS = float(os.environ.get("SIMULATION_VITESSE_MS", "15"))
