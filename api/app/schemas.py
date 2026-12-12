"""Formats des donnees echangees avec l'API (entrees et sorties en JSON).

Les noms de champs reprennent ceux des bases (voir mongo/schema.js et
cassandra/schema.cql) pour que la correspondance reste evidente.
"""

from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


# ---------------------------------------------------------------------
# Communs
# ---------------------------------------------------------------------
class Position(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class Adresse(BaseModel):
    rue: str
    code_postal: str = Field(pattern=r"^[0-9]{5}$")
    ville: str
    position: Position


# ---------------------------------------------------------------------
# Restaurants, menus, avis (MongoDB)
# ---------------------------------------------------------------------
class Categorie(str, Enum):
    entree = "entree"
    plat = "plat"
    dessert = "dessert"
    boisson = "boisson"


class Plat(BaseModel):
    id: str  # ObjectId en hexadecimal
    nom: str
    description: str | None = None
    prix: Decimal
    categorie: Categorie
    disponible: bool


class Note(BaseModel):
    moyenne: float
    nb_avis: int


class RestaurantResume(BaseModel):
    id: str
    nom: str
    types_cuisine: list[str] = []
    note: Note
    distance_m: float | None = None  # rempli seulement par /restaurants/proches


class Restaurant(BaseModel):
    id: str
    nom: str
    types_cuisine: list[str] = []
    adresse: Adresse
    ouvert: bool
    note: Note
    menu: list[Plat]


class Ouverture(BaseModel):
    ouvert: bool

    model_config = ConfigDict(json_schema_extra={"examples": [{"ouvert": False}]})


class Disponibilite(BaseModel):
    disponible: bool

    model_config = ConfigDict(json_schema_extra={"examples": [{"disponible": False}]})


class AvisCreation(BaseModel):
    id_client: UUID
    id_commande: UUID
    note: int = Field(ge=1, le=5)
    commentaire: str | None = Field(default=None, max_length=1000)

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "id_client": "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
                    "id_commande": "11111111-1111-1111-1111-111111111111",
                    "note": 4,
                    "commentaire": "Tres bon burger",
                }
            ]
        }
    )


class Avis(BaseModel):
    note: int
    commentaire: str | None = None
    date: datetime


# ---------------------------------------------------------------------
# Commandes (Cassandra)
# ---------------------------------------------------------------------
class Statut(str, Enum):
    CREEE = "CREEE"
    ACCEPTEE = "ACCEPTEE"
    EN_PREPARATION = "EN_PREPARATION"
    DEPART = "DEPART"
    ARRIVE = "ARRIVE"
    ANNULEE = "ANNULEE"


class LigneCommandeCreation(BaseModel):
    id_plat: str = Field(pattern=r"^[0-9a-f]{24}$")  # menu._id MongoDB
    quantite: int = Field(ge=1)


class CommandeCreation(BaseModel):
    """Le client envoie seulement les id des plats : le nom et le prix
    sont relus dans MongoDB (on ne fait pas confiance au prix du client)."""

    id_client: UUID
    id_restaurant: str = Field(pattern=r"^[0-9a-f]{24}$")  # _id MongoDB
    adresse_livraison: Adresse
    plats: list[LigneCommandeCreation] = Field(min_length=1)

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "id_client": "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
                    "id_restaurant": "665f1c2e9b1e8a3d4c5b6a71",
                    "adresse_livraison": {
                        "rue": "10 rue Nationale",
                        "code_postal": "37000",
                        "ville": "Tours",
                        "position": {"latitude": 47.3941, "longitude": 0.6848},
                    },
                    "plats": [
                        {"id_plat": "665f1c2e9b1e8a3d4c5b6b01", "quantite": 2},
                        {"id_plat": "665f1c2e9b1e8a3d4c5b6b02", "quantite": 1},
                    ],
                }
            ]
        }
    )


class LigneCommande(BaseModel):
    id_plat: str
    nom: str
    prix_unitaire: Decimal
    quantite: int


class Commande(BaseModel):
    id_commande: UUID
    date_commande: datetime
    id_client: UUID
    id_restaurant: str
    nom_restaurant: str
    id_livreur: UUID | None = None
    adresse_livraison: Adresse
    plats: list[LigneCommande]
    prix_total: Decimal
    statut: Statut


class CommandeResume(BaseModel):
    id_commande: UUID
    date_commande: datetime
    nom_restaurant: str
    prix_total: Decimal


class ChangementStatut(BaseModel):
    statut: Statut
    position: Position | None = None  # ou etait le livreur

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [{"statut": "DEPART", "position": {"latitude": 47.3955, "longitude": 0.6829}}]
        }
    )


class EvenementStatut(BaseModel):
    temps: datetime
    statut: Statut
    id_livreur: UUID | None = None
    position: Position | None = None


class Itineraire(BaseModel):
    """Trajet restaurant -> client calcule dans Neo4j."""

    distance_m: float
    duree_s: int  # a la vitesse de la simulation
    methode: str  # "Dijkstra (Neo4j GDS)", "shortestPath (Cypher)" ou "vol d'oiseau"
    points: list[Position]  # restaurant, intersections traversees, client


class PointGPS(BaseModel):
    temps: datetime
    latitude: float
    longitude: float


# ---------------------------------------------------------------------
# Livreurs (Neo4j + Cassandra)
# ---------------------------------------------------------------------
class StatutLivreur(str, Enum):
    disponible = "disponible"
    en_livraison = "en_livraison"


class EtatLivreur(BaseModel):
    """Cree (ou met a jour) un livreur de la flotte : noeud Neo4j `(:Livreur {id, statut})`."""

    statut: StatutLivreur = StatutLivreur.disponible

    model_config = ConfigDict(json_schema_extra={"examples": [{"statut": "disponible"}]})


class PositionGPS(BaseModel):
    """Envoye chaque seconde -> Cassandra (historique et suivi en direct)."""

    position: Position
    id_commande: UUID | None = None  # None si le livreur n'est pas en course
    temps: datetime | None = None  # None : heure du serveur

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "position": {"latitude": 47.3930, "longitude": 0.6850},
                    "id_commande": "11111111-1111-1111-1111-111111111111",
                }
            ]
        }
    )


class JourneeLivreur(BaseModel):
    id_livreur: UUID
    jour: date
    points: list[PointGPS]

# ---------------------------------------------------------------------
# Administration (routers/admin.py) : restaurants, menus, livreurs
# ---------------------------------------------------------------------
class RestaurantAdmin(BaseModel):
    """Ligne de la liste admin (restaurants ouverts ET fermes)."""

    id: str
    nom: str
    types_cuisine: list[str] = []
    rue: str
    ville: str
    ouvert: bool
    note: Note
    nb_plats: int


class PageRestaurants(BaseModel):
    total: int
    restaurants: list[RestaurantAdmin]


class RestaurantEdition(BaseModel):
    """Creation ou modification d'un restaurant (le menu se gere a part)."""

    nom: str = Field(min_length=1, max_length=120)
    types_cuisine: list[str] = []
    adresse: Adresse
    ouvert: bool = True

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "nom": "Le Petit Tourangeau",
                    "types_cuisine": ["francais", "regional"],
                    "adresse": {
                        "rue": "12 rue Colbert",
                        "code_postal": "37000",
                        "ville": "Tours",
                        "position": {"latitude": 47.3955, "longitude": 0.6935},
                    },
                    "ouvert": True,
                }
            ]
        }
    )


class PlatEdition(BaseModel):
    """Ajout ou modification d'un plat du menu."""

    nom: str = Field(min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=500)
    prix: Decimal = Field(gt=0, max_digits=6, decimal_places=2)
    categorie: Categorie
    disponible: bool = True

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {"nom": "Rillettes de Tours", "description": "Avec pain grille", "prix": "7.50",
                 "categorie": "entree", "disponible": True}
            ]
        }
    )


class LivreurAdmin(BaseModel):
    id: UUID
    statut: str


class AdresseTrouvee(BaseModel):
    """Resultat du geocodage (Base Adresse Nationale)."""

    libelle: str
    rue: str
    code_postal: str
    ville: str
    position: Position
