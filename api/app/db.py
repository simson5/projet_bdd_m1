"""Connexions aux 3 bases, ouvertes une fois au demarrage de l'API.

Chaque driver gere son propre pool de connexions : on cree un seul
client par base et on le partage entre toutes les requetes.
Dans une route, recuperer la base avec les dependances FastAPI :

    def ma_route(mongo: MongoDep, cassandra: CassandraDep, neo4j: Neo4jDep): ...
"""

import time
from typing import Annotated

from cassandra.cluster import Cluster, Session
from fastapi import Depends
from neo4j import Driver, GraphDatabase
from pymongo import MongoClient
from pymongo.database import Database

from . import config


class Bases:
    mongo_client: MongoClient | None = None
    mongo: Database | None = None
    cassandra_cluster: Cluster | None = None
    cassandra: Session | None = None
    neo4j: Driver | None = None


bases = Bases()


def _connecter_cassandra(tentatives: int = 30, pause: int = 5):
    """Cassandra met 1 a 2 minutes a demarrer (et cassandra-init a creer le keyspace) : on reessaie."""
    for essai in range(tentatives):
        cluster = Cluster([config.CASSANDRA_HOST], port=config.CASSANDRA_PORT)
        try:
            return cluster, cluster.connect(config.CASSANDRA_KEYSPACE)
        except Exception:
            cluster.shutdown()
            if essai == tentatives - 1:
                raise
            time.sleep(pause)


def connecter() -> None:
    bases.mongo_client = MongoClient(config.MONGO_URI, serverSelectionTimeoutMS=3000)
    bases.mongo = bases.mongo_client[config.MONGO_DB]

    bases.cassandra_cluster, bases.cassandra = _connecter_cassandra()

    bases.neo4j = GraphDatabase.driver(
        config.NEO4J_URI, auth=(config.NEO4J_USER, config.NEO4J_PASSWORD)
    )


def fermer() -> None:
    if bases.mongo_client:
        bases.mongo_client.close()
    if bases.cassandra_cluster:
        bases.cassandra_cluster.shutdown()
    if bases.neo4j:
        bases.neo4j.close()


def get_mongo() -> Database:
    return bases.mongo


def get_cassandra() -> Session:
    return bases.cassandra


def get_neo4j() -> Driver:
    return bases.neo4j


MongoDep = Annotated[Database, Depends(get_mongo)]
CassandraDep = Annotated[Session, Depends(get_cassandra)]
Neo4jDep = Annotated[Driver, Depends(get_neo4j)]