import os
import re
import json
import random
from bson import ObjectId
from bson.decimal128 import Decimal128
import osmnx as ox
from mongo_manager import MongoManager
from neo4j_manager import Neo4jManager
import pandas as pd


MONGO_URI = os.environ.get("MONGO_URI", "mongodb://127.0.0.1:27017")
MONGO_DB = os.environ.get("MONGO_DB", "dropmeal-mongo")

NEO4J_URI = os.environ.get("NEO4J_URI", "bolt://127.0.0.1:7687")
NEO4J_USER = os.environ.get("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.environ.get("NEO4J_PASSWORD", "password")

PLACE = os.environ.get("PLACE", "Tours, France")
BATCH = os.environ.get("BATCH", 5000)
BAN_URL = os.environ.get("BAN_URL", "https://data.geopf.fr/geocodage/search/")  # Base Adresse Nationale (IGN)
GRAPH_NAME = os.environ.get("GRAPH_NAME", "tours")  # nom de la projection GDS
raw_tags  = os.environ.get("OSM_TAGS", {"amenity": ["restaurant"]})
# Convertit en dict uniquement si c'est du texte (cas Docker), sinon le garde tel quel (cas Windows)
if isinstance(raw_tags, str):
    OSM_TAGS = json.loads(raw_tags)
else:
    OSM_TAGS = raw_tags
# Miroirs Overpass essayés dans l'ordre (séparés par des virgules, chacun finit par /api)
OVERPASS_URLS = [
    u.strip()
    for u in os.environ.get(
        "OVERPASS_URLS",
        "https://overpass-api.de/api,https://ovp.dresel.systems/api,https://maps.vk.com/osm/tools/overpass/api,https://overpass.private.coffee/api",
    ).split(",")
    if u.strip()
]

# ---------------------------------------------------------------------------
# Réseau routier : graphe OSM -> lignes pour Neo4j
# ---------------------------------------------------------------------------
def reseau_depuis_graphe(G):
    nodes = ox.graph_to_gdfs(G, nodes=True, edges=False)
    node_rows = [
        {"osmid": str(nid), "lat": float(r["y"]), "lon": float(r["x"])}
        for nid, r in nodes.iterrows()
    ]
    edge_rows = []
    for u, v, data in G.edges(data=True):
        name = data.get("name", "Rue inconnue")
        if isinstance(name, list):  # OSM peut donner plusieurs noms
            name = name[0]
        edge_rows.append({"u": str(u), "v": str(v), "name": name, "length": float(data.get("length", 1.0))})
    return node_rows, edge_rows

# ---------------------------------------------------------------------------
# Restaurants : GeoDataFrame OSM -> documents Mongo
# ---------------------------------------------------------------------------
def _texte(valeur):
    """Valeur OSM -> texte propre, ou None si absente (NaN, vide)."""
    if valeur is None or (not isinstance(valeur, (list, dict)) and pd.isna(valeur)):
        return None
    return str(valeur).strip() or None

def restaurants_depuis_gdf(gdf):
    resultats = []
    for (type_osm, id_osm), row in gdf.iterrows():
        nom = _texte(row.get("name"))
        if not nom or row.geometry is None or row.geometry.is_empty:
            continue  # sans nom ou sans position : inutilisable
        point = row.geometry.representative_point()  # un bâtiment (polygone) -> un point
        numero = _texte(row.get("addr:housenumber")) or ""
        voie = _texte(row.get("addr:street")) or ""
        resultats.append({
            "osm_id": f"{type_osm}/{id_osm}",
            "name": nom,
            "gradeG": None,  # à remplir plus tard
            "adresse": {
                "rue": f"{numero} {voie}".strip(),
                "code_postal": _texte(row.get("addr:postcode")) or "",
                "ville": _texte(row.get("addr:city")) or "Tours",
            },
            "lat": point.y,
            "lon": point.x,
            "menu": [],  # OSM n'a pas de menu : à remplir plus tard
            "cuisine": _texte(row.get("cuisine")),
            "telephone": _texte(row.get("phone")) or _texte(row.get("contact:phone")),
            "website": _texte(row.get("website")) or _texte(row.get("contact:website")),
            "horaires": _texte(row.get("opening_hours")),
        })
    print(f"{len(resultats)} restaurants nommés trouvés sur OpenStreetMap.")
    return resultats

CARTE = {
    "entree":  [("Salade verte", 5.50), ("Soupe du jour", 6.00)],
    "plat":    [("Plat du jour", 13.50), ("Burger maison", 12.50), ("Pizza reine", 11.00), ("Pâtes carbonara", 10.50)],
    "dessert": [("Tiramisu", 5.50), ("Mousse au chocolat", 4.50)],
    "boisson": [("Eau minérale", 2.00), ("Soda", 3.00)],
}


def menu_fictif(osm_id):
    """Menu fictif de 5 plats, identique à chaque import (graine = osm_id)."""
    rnd = random.Random(osm_id)
    menu = []
    for categorie, nb in (("entree", 1), ("plat", 2), ("dessert", 1), ("boisson", 1)):
        for nom, prix in rnd.sample(CARTE[categorie], nb):
            menu.append({"_id": ObjectId(), "nom": nom, "prix": Decimal128(f"{prix:.2f}"),
                         "categorie": categorie, "disponible": True})
    return menu


def construire_document(resto, index):
    """Document au format de mongo/schema.js + intersection la plus proche."""
    osmid, distance = index.plus_proche(resto["lat"], resto["lon"])
    adresse = dict(resto["adresse"])
    if not re.fullmatch(r"[0-9]{5}", adresse["code_postal"]):
        adresse["code_postal"] = "37000"  # OSM n'a pas toujours le code postal
    adresse["position"] = {"type": "Point", "coordinates": [resto["lon"], resto["lat"]]}  # GeoJSON : [lon, lat]
    doc = {
        "osm_id": resto["osm_id"],
        "nom": resto["name"],
        "types_cuisine": [c.strip() for c in resto["cuisine"].split(";")] if resto.get("cuisine") else [],
        "adresse": adresse,
        "ouvert": True,
        "note": {"moyenne": 0, "somme": 0, "nb_avis": 0},
        "menu": menu_fictif(resto["osm_id"]),
        "intersection_osmid": osmid,
        "distance_intersection_m": round(distance, 1),
    }
    for cle in ("telephone", "website", "horaires"):
        if resto.get(cle):
            doc[cle] = resto[cle]
    return doc

# ---------------------------------------------------------------------------
def avec_miroirs(fonction, *args, **kwargs):
    """Appelle une fonction osmnx en essayant chaque miroir Overpass jusqu'à ce qu'un réponde."""
    derniere_erreur = None
    for url in OVERPASS_URLS:
        ox.settings.overpass_url = url
        try:
            return fonction(*args, **kwargs)
        except Exception as exc:
            print(f"Miroir {url} en échec ({type(exc).__name__}), essai du suivant...")
            derniere_erreur = exc
    raise derniere_erreur

def main():
    ox.settings.http_user_agent = "dropmeal/1.0"
    mongo_manager = MongoManager(MONGO_URI, MONGO_DB)
    neo4j_manager = Neo4jManager(NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD)

    try:

        mongo_is_setup = mongo_manager.restaurants_deja_importes()
        neo4j_is_setup = neo4j_manager.reseau_deja_importe()

        if (mongo_is_setup and neo4j_is_setup
                and neo4j_manager.nb_restaurants() == mongo_manager.nb_restaurants()):
            print("bd deja prete"+str(neo4j_manager.nb_restaurants()))
            return

        if not neo4j_is_setup:
            print("DEBUG neo4j pas init")
            # G = ox.graph_from_place(PLACE, network_type="drive")
            G = avec_miroirs(ox.graph_from_place, PLACE, network_type="drive")
            node_rows, edge_rows = reseau_depuis_graphe(G)
            neo4j_manager.importer_reseau(node_rows, edge_rows)

        if not mongo_is_setup:
            index = neo4j_manager.charger_intersections()
            print(f"DEBUG les tags OSM TAGS : {OSM_TAGS} et son type : {type(OSM_TAGS)}")
            # gdf = ox.features_from_place(PLACE, tags=OSM_TAGS)
            gdf = avec_miroirs(ox.features_from_place, PLACE, tags=OSM_TAGS)
            docs = [construire_document(r, index) for r in restaurants_depuis_gdf(gdf)]
            mongo_manager.inserer_restaurants(docs)

        # 3. Restaurants Mongo -> nœuds Neo4j (le lien entre les deux bases)
        neo4j_manager.synchroniser_restaurants(mongo_manager.tous_les_restaurants())

    finally:
        neo4j_manager.fermer()
        mongo_manager.fermer()
    

if __name__ == "__main__":
    main()
