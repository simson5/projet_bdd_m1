"""Point d'entree de l'API.

Lancement (depuis le dossier api/) :
    uvicorn app.main:app --reload
Documentation interactive (Swagger) : http://localhost:8000/docs
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from . import config, db, neo4j_livreurs
from .routers import admin, commandes, livreurs, restaurants


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.connecter()  # au demarrage
    try:
        n = neo4j_livreurs.initialiser_flotte(db.bases.neo4j, config.NB_LIVREURS)
        logging.getLogger("uvicorn.error").info("Flotte de livreurs prete : %s livreurs disponibles", n)
    except Exception:
        logging.getLogger("uvicorn.error").exception("Flotte de livreurs non initialisee (Neo4j ?)")
    yield
    db.fermer()  # a l'arret


DESCRIPTION = """
API de livraison de repas a Tours, projet M1 ISA (Data Storage and management).

| Base | Role |
|---|---|
| **MongoDB** | catalogue : restaurants, menus, avis |
| **Neo4j** | reseau routier de Tours, restaurants, livreurs : itineraire restaurant -> client (plus court chemin) |
| **Cassandra** | commandes, statuts, positions GPS (ecritures massives, historique) |

Pas de compte client : un client est un simple UUID.

**Une commande** (`POST /commandes`) : Mongo verifie le restaurant et les prix, Neo4j prend un livreur
disponible au hasard, Cassandra enregistre la commande. Neo4j calcule ensuite l'itineraire et la livraison
est simulee : statuts puis un point GPS par seconde dans Cassandra, jusqu'a `ARRIVE`.

**Tester** : les restaurants sont importes d'OpenStreetMap au premier `docker compose up`.
Prendre un vrai id avec `GET /restaurants` (les id d'exemple des listes deroulantes viennent de
`mongo/exemple.js` et n'existent pas dans cette base).
"""

TAGS = [
    {"name": "Restaurants (MongoDB)", "description": "Catalogue, menus et avis. Requetes R1 a R7 de `mongo/exemple.js`."},
    {"name": "Commandes (Cassandra)", "description": "Commandes, statuts et suivi GPS. Requetes Q1 a Q4b de `cassandra/schema.cql`."},
    {"name": "Livreurs (Neo4j + Cassandra)", "description": "Flotte de livreurs (Neo4j), points GPS et historique (Q5)."},
    {"name": "Administration (MongoDB + Neo4j)", "description": "Ajouter / modifier / supprimer des restaurants, gerer les menus, voir la flotte de livreurs (front `web_admin`)."},
    {"name": "Sante", "description": "Etat des connexions aux bases."},
]

app = FastAPI(
    title="DropMeal - API livraison de repas",
    description=DESCRIPTION,
    version="0.1.0",
    openapi_tags=TAGS,
    lifespan=lifespan,
    # FastAPI 0.165 + opentelemetry 1.46 : les logs de telemetrie font planter chaque requete
    # (get_logger a change de signature). On n'en a pas besoin : desactives.
    telemetry={"logs": False},
    # Swagger : "Try it out" deja actif, schemas replies en bas de page
    swagger_ui_parameters={"tryItOutEnabled": True, "defaultModelsExpandDepth": 0},
)

app.include_router(restaurants.router)
app.include_router(commandes.router)
app.include_router(livreurs.router)
app.include_router(admin.router)


@app.get("/sante", tags=["Sante"], summary="Connexion aux 3 bases")
def sante():
    """Verifie que l'API joint bien les 3 bases."""
    etat = {}
    try:
        # la version permet de voir si on parle bien au conteneur (voir TUTO)
        etat["mongo"] = f"ok ({db.bases.mongo_client.server_info()['version']})"
    except Exception as exc:
        etat["mongo"] = f"erreur : {exc}"
    try:
        version = db.bases.cassandra.execute("SELECT release_version FROM system.local").one()
        etat["cassandra"] = f"ok ({version.release_version})"
    except Exception as exc:
        etat["cassandra"] = f"erreur : {exc}"
    try:
        db.bases.neo4j.verify_connectivity()
        etat["neo4j"] = "ok"
    except Exception as exc:
        etat["neo4j"] = f"erreur : {exc}"
    return etat
