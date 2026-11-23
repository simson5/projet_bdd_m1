"""Point d'entree de l'API.

Lancement (depuis le dossier api/) :
    uvicorn app.main:app --reload
Documentation interactive (Swagger) : http://localhost:8000/docs
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from . import db
from .routers import commandes, livreurs, restaurants


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.connecter()  # au demarrage
    yield
    db.fermer()  # a l'arret


app = FastAPI(
    title="DropMeal - API livraison de repas",
    description="MongoDB (catalogue), Neo4j (livreurs, itineraires), Cassandra (commandes, GPS).",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(restaurants.router)
app.include_router(commandes.router)
app.include_router(livreurs.router)


@app.get("/sante", tags=["Sante"])
def sante():
    """Verifie que l'API joint bien les 3 bases."""
    etat = {}
    try:
        db.bases.mongo.command("ping")
        etat["mongo"] = "ok"
    except Exception as exc:
        etat["mongo"] = f"erreur : {exc}"
    try:
        db.bases.cassandra.execute("SELECT release_version FROM system.local")
        etat["cassandra"] = "ok"
    except Exception as exc:
        etat["cassandra"] = f"erreur : {exc}"
    try:
        db.bases.neo4j.verify_connectivity()
        etat["neo4j"] = "ok"
    except Exception as exc:
        etat["neo4j"] = f"erreur : {exc}"
    return etat
