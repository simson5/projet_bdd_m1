"""Parametres d'URL communs (id) et reponses d'erreur, pour Swagger.

Chaque id est valide avant d'entrer dans la route (format ObjectId ou UUID)
et Swagger propose les id des donnees d'exemple (mongo/exemple.js,
cassandra/exemple.cql) dans une liste deroulante.
"""

from typing import Annotated
from uuid import UUID

from fastapi import Path
from pydantic import BaseModel

OBJECT_ID = r"^[0-9a-f]{24}$"

IdRestaurant = Annotated[
    str,
    Path(
        pattern=OBJECT_ID,
        description="`_id` du restaurant dans MongoDB (ObjectId, 24 caracteres hexa)",
        openapi_examples={
            "chez_paul": {"summary": "Chez Paul (ouvert)", "value": "665f1c2e9b1e8a3d4c5b6a71"},
            "sushi_loire": {"summary": "Sushi Loire (ouvert)", "value": "665f1c2e9b1e8a3d4c5b6a72"},
            "napoli": {"summary": "Pizzeria Napoli (ferme)", "value": "665f1c2e9b1e8a3d4c5b6a73"},
        },
    ),
]

IdPlat = Annotated[
    str,
    Path(
        pattern=OBJECT_ID,
        description="`menu._id` du plat dans MongoDB",
        openapi_examples={
            "burger": {"summary": "Burger (Chez Paul)", "value": "665f1c2e9b1e8a3d4c5b6b01"},
            "tiramisu": {"summary": "Tiramisu (Chez Paul)", "value": "665f1c2e9b1e8a3d4c5b6b03"},
        },
    ),
]

IdCommande = Annotated[
    UUID,
    Path(
        description="`id_commande` dans Cassandra",
        openapi_examples={
            "exemple": {"summary": "Commande d'exemple", "value": "11111111-1111-1111-1111-111111111111"}
        },
    ),
]

IdClient = Annotated[
    UUID,
    Path(
        description="`id_client` (simple UUID, pas de compte client)",
        openapi_examples={
            "exemple": {"summary": "Client d'exemple", "value": "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"}
        },
    ),
]

IdLivreur = Annotated[
    UUID,
    Path(
        description="`id_livreur` : meme UUID dans Cassandra et Neo4j (`Livreur.id`)",
        openapi_examples={
            "exemple": {"summary": "Livreur d'exemple", "value": "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"}
        },
    ),
]


class Erreur(BaseModel):
    detail: str


def erreur(code: int, description: str) -> dict:
    """Reponse d'erreur a declarer dans `responses=` pour qu'elle apparaisse dans Swagger."""
    return {code: {"model": Erreur, "description": description}}
