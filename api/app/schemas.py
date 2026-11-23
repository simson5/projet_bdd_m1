"""Formats des donnees echangees avec l'API (entrees et sorties en JSON).

Les noms de champs reprennent ceux des bases (voir mongo/schema.js et
cassandra/schema.cql) pour que la correspondance reste evidente.
"""

from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, Field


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


class Disponibilite(BaseModel):
    disponible: bool


class AvisCreation(BaseModel):
    id_client: UUID
    id_commande: UUID
    note: int = Field(ge=1, le=5)
    commentaire: str | None = Field(default=None, max_length=1000)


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
    id_plat: str
    quantite: int = Field(ge=1)


class CommandeCreation(BaseModel):
    """Le client envoie seulement les id des plats : le nom et le prix
    sont relus dans MongoDB (on ne fait pas confiance au prix du client)."""

    id_client: UUID
    id_restaurant: str
    adresse_livraison: Adresse
    plats: list[LigneCommandeCreation] = Field(min_length=1)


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


class EvenementStatut(BaseModel):
    temps: datetime
    statut: Statut
    id_livreur: UUID | None = None
    position: Position | None = None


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
    """Envoye toutes les 15-30 s ou au changement de statut -> Neo4j."""

    position: Position
    statut: StatutLivreur = StatutLivreur.disponible


class PositionGPS(BaseModel):
    """Envoye chaque seconde -> Cassandra (historique et suivi en direct)."""

    position: Position
    id_commande: UUID | None = None  # None si le livreur n'est pas en course
    temps: datetime | None = None  # None : heure du serveur


class LivreurCandidat(BaseModel):
    id: UUID
    vol_oiseau_m: float
    route_m: float


class JourneeLivreur(BaseModel):
    id_livreur: UUID
    jour: date
    points: list[PointGPS]
