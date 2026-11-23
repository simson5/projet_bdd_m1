"""Projet Tours : réseau routier (Neo4j) + restaurants (MongoDB) + itinéraires. Un seul script.

Rôle de chaque base
-------------------
- Neo4j   : réseau routier de Tours (Intersection, ROUTE) + un nœud Restaurant léger
            par restaurant, relié à son intersection la plus proche. Le plus court
            chemin est calculé dans Neo4j (Graph Data Science).
- MongoDB : les restaurants (nom, adresse, menu, ...), source de vérité.

Le lien entre les deux bases
----------------------------
- Mongo -> Neo4j : chaque document Restaurant contient `intersection_osmid`.
- Neo4j -> Mongo : chaque nœud Restaurant contient `mongo_id` (= _id Mongo en texte).

Commandes
---------
    python projet_tours.py construire                  # réseau + restaurants OpenStreetMap + lien
    python projet_tours.py construire --reset          # vider les deux bases avant
    python projet_tours.py construire --sans-reseau    # ne pas télécharger le réseau OSM
    python projet_tours.py construire --exemples       # 5 restaurants fictifs
    python projet_tours.py construire --restaurants mes_restos.json
    python projet_tours.py construire --sans-restaurants
    python projet_tours.py synchroniser                # recopier Mongo -> Neo4j
    python projet_tours.py liste                       # quelques restaurants
    python projet_tours.py menus --fictifs             # remplit les menus vides avec des menus FICTIFS
    python projet_tours.py menus --fichier menus.json  # remplit les menus depuis un fichier JSON
    python projet_tours.py itineraire "Bistrot" "Gare de Tours" --carte trajet.html

Les restaurants OpenStreetMap n'ont pas de menu (menu vide, gradeG à null) : à remplir plus tard.

Variables d'environnement (valeurs par défaut entre parenthèses) :
    MONGO_URI (mongodb://127.0.0.1:27017)  MONGO_DB (projet_restaurants)
    NEO4J_URI (bolt://127.0.0.1:7687)      NEO4J_USER (neo4j)
    NEO4J_PASSWORD (password)

Dépendances : pip install osmnx neo4j pymongo requests numpy folium
"""

import argparse
import json
import os
import random
import re
import sys
import time
import webbrowser
from pathlib import Path

import numpy as np
import requests
from bson import ObjectId
from neo4j import GraphDatabase
from pymongo import GEOSPHERE, MongoClient

MONGO_URI = os.environ.get("MONGO_URI", "mongodb://127.0.0.1:27017")
MONGO_DB = os.environ.get("MONGO_DB", "projet_restaurants")
NEO4J_URI = os.environ.get("NEO4J_URI", "bolt://127.0.0.1:7687")
NEO4J_USER = os.environ.get("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.environ.get("NEO4J_PASSWORD", "password")

PLACE = "Tours, France"
BATCH = 5000
BAN_URL = "https://data.geopf.fr/geocodage/search/"  # Base Adresse Nationale (IGN)
GRAPH_NAME = "tours"  # nom de la projection GDS
OSM_TAGS = {"amenity": ["restaurant"]}  # ajouter "fast_food", "cafe"... pour élargir

# Restaurants FICTIFS pour tester la chaîne complète (noms inventés, vraies rues de Tours).
RESTAURANTS_EXEMPLE = [
    {
        "name": "Le Bistrot de la Loire",
        "gradeG": "A",
        "adresse": {"rue": "12 Rue Nationale", "code_postal": "37000", "ville": "Tours"},
        "menu": [
            {"name": "Rillettes de Tours", "prix": 9.5, "recette": "Rillettes de porc, pain de campagne grillé."},
            {"name": "Sandre au beurre blanc", "prix": 19.0, "recette": "Filet de sandre, beurre blanc, légumes de saison."},
        ],
    },
    {
        "name": "La Table de Plumereau",
        "gradeG": "B",
        "adresse": {"rue": "5 Place Plumereau", "code_postal": "37000", "ville": "Tours"},
        "menu": [
            {"name": "Tarte fine aux poireaux", "prix": 12.0, "recette": "Pâte feuilletée, poireaux, chèvre."},
            {"name": "Entrecôte frites", "prix": 21.5, "recette": "Entrecôte grillée, frites maison."},
            {"name": "Tarte Tatin", "prix": 7.5, "recette": "Pommes caramélisées, crème fraîche."},
        ],
    },
    {
        "name": "Chez Jaurès",
        "gradeG": "A",
        "adresse": {"rue": "1 Place Jean Jaurès", "code_postal": "37000", "ville": "Tours"},
        "menu": [
            {"name": "Salade tourangelle", "prix": 11.0, "recette": "Salade verte, noix, fromage de chèvre, lardons."},
            {"name": "Croque-madame", "prix": 10.5, "recette": "Pain de mie, jambon, emmental, oeuf."},
        ],
    },
    {
        "name": "Le Comptoir du Commerce",
        "gradeG": "C",
        "adresse": {"rue": "20 Rue du Commerce", "code_postal": "37000", "ville": "Tours"},
        "menu": [
            {"name": "Burger du comptoir", "prix": 15.0, "recette": "Boeuf, cheddar, oignons confits, pain brioché."},
            {"name": "Salade César", "prix": 13.0, "recette": "Poulet, parmesan, croûtons, sauce césar."},
        ],
    },
    {
        "name": "L'Atelier Colbert",
        "gradeG": "B",
        "adresse": {"rue": "8 Rue Colbert", "code_postal": "37000", "ville": "Tours"},
        "menu": [
            {"name": "Risotto aux champignons", "prix": 16.5, "recette": "Riz arborio, champignons, parmesan."},
            {"name": "Fondant au chocolat", "prix": 8.0, "recette": "Chocolat noir, coeur coulant."},
        ],
    },
]


# ---------------------------------------------------------------------------
# Neo4j : réseau routier
# ---------------------------------------------------------------------------
def preparer_neo4j(driver):
    with driver.session() as session:
        session.run(
            "CREATE CONSTRAINT intersection_id IF NOT EXISTS "
            "FOR (n:Intersection) REQUIRE n.osmid IS UNIQUE"
        )
        session.run(
            "CREATE CONSTRAINT restaurant_id IF NOT EXISTS "
            "FOR (r:Restaurant) REQUIRE r.mongo_id IS UNIQUE"
        )


def reseau_deja_importe(driver):
    with driver.session() as session:
        return session.run("MATCH (n:Intersection) RETURN count(n) AS c").single()["c"] > 0


def importer_reseau(driver):
    import osmnx as ox  # import tardif : inutile si le réseau est déjà en base

    print(f"Téléchargement du réseau routier ({PLACE})...")
    G = ox.graph_from_place(PLACE, network_type="drive")
    nodes = ox.graph_to_gdfs(G, nodes=True, edges=False)

    node_rows = [
        {"osmid": str(nid), "lat": float(r["y"]), "lon": float(r["x"])}
        for nid, r in nodes.iterrows()
    ]
    edge_rows = []
    for u, v, data in G.edges(data=True):
        name = data.get("name", "Rue inconnue")
        if isinstance(name, list):
            name = name[0]
        edge_rows.append(
            {"u": str(u), "v": str(v), "name": name, "length": float(data.get("length", 1.0))}
        )
    print(f"{len(node_rows)} intersections et {len(edge_rows)} rues à importer.")

    with driver.session() as session:
        for i in range(0, len(node_rows), BATCH):
            session.run(
                """
                UNWIND $rows AS row
                CREATE (:Intersection {osmid: row.osmid, latitude: row.lat, longitude: row.lon})
                """,
                rows=node_rows[i : i + BATCH],
            )
            print(f"  intersections : {min(i + BATCH, len(node_rows))}/{len(node_rows)}")
        for i in range(0, len(edge_rows), BATCH):
            session.run(
                """
                UNWIND $rows AS row
                MATCH (u:Intersection {osmid: row.u})
                MATCH (v:Intersection {osmid: row.v})
                CREATE (u)-[:ROUTE {name: row.name, length: row.length}]->(v)
                """,
                rows=edge_rows[i : i + BATCH],
            )
            print(f"  rues : {min(i + BATCH, len(edge_rows))}/{len(edge_rows)}")


# ---------------------------------------------------------------------------
# Géocodage et rattachement au réseau
# ---------------------------------------------------------------------------
def geocoder(adresse):
    """Adresse {rue, code_postal, ville} -> (lat, lon) ou None.

    BAN en premier (connaît les numéros de rue), Nominatim en secours.
    """
    q = f"{adresse['rue']} {adresse['code_postal']} {adresse['ville']}"
    try:
        resp = requests.get(BAN_URL, params={"q": q, "limit": 1}, timeout=10)
        resp.raise_for_status()
        feats = resp.json().get("features", [])
        if feats and feats[0]["properties"].get("score", 0) > 0.5:
            lon, lat = feats[0]["geometry"]["coordinates"]  # GeoJSON : [lon, lat]
            return float(lat), float(lon)
    except Exception as exc:
        print(f"  BAN indisponible ({type(exc).__name__}), essai avec Nominatim.")

    try:
        import osmnx as ox

        lat, lon = ox.geocode(f"{q}, France")
        return float(lat), float(lon)
    except Exception:
        return None


class Intersections:
    """Index en mémoire des intersections pour trouver la plus proche d'un point."""

    def __init__(self, osmids, lats, lons):
        self.osmids = list(osmids)
        self.lat = np.radians(np.asarray(lats, dtype=float))
        self.lon = np.radians(np.asarray(lons, dtype=float))

    @classmethod
    def depuis_neo4j(cls, driver):
        with driver.session() as session:
            rows = session.run(
                "MATCH (n:Intersection) "
                "RETURN n.osmid AS osmid, n.latitude AS lat, n.longitude AS lon"
            ).data()
        if not rows:
            raise RuntimeError("Aucune intersection dans Neo4j : importer d'abord le réseau.")
        return cls([r["osmid"] for r in rows], [r["lat"] for r in rows], [r["lon"] for r in rows])

    def plus_proche(self, lat, lon):
        """Renvoie (osmid, distance en mètres) de l'intersection la plus proche."""
        la, lo = np.radians(lat), np.radians(lon)
        a = (
            np.sin((self.lat - la) / 2) ** 2
            + np.cos(la) * np.cos(self.lat) * np.sin((self.lon - lo) / 2) ** 2
        )
        i = int(np.argmin(a))
        distance = 2 * 6371000 * np.arcsin(np.sqrt(a[i]))
        return self.osmids[i], float(distance)


# ---------------------------------------------------------------------------
# MongoDB : restaurants
# ---------------------------------------------------------------------------
def preparer_mongo(db):
    db.restaurants.create_index([("location", GEOSPHERE)])  # recherches par rayon
    db.restaurants.create_index("intersection_osmid")
    db.restaurants.create_index([("name", 1), ("adresse.rue", 1)])


def construire_menu(plats):
    """Liste de plats {name, prix, recette} -> plats au format Mongo (avec un ObjectId)."""
    return [
        {
            "id": ObjectId(m["id"]) if m.get("id") else ObjectId(),
            "name": m["name"],
            "prix": float(m["prix"]),
            "recette": m.get("recette", ""),
        }
        for m in plats
    ]


def construire_document(resto, index):
    """Complète un restaurant avec coordonnées GPS et intersection la plus proche."""
    adresse = resto["adresse"]
    # Position déjà connue (import OpenStreetMap) sinon géocodage de l'adresse
    position = resto.get("position") or geocoder(adresse)
    if position is None:
        return None
    lat, lon = position
    osmid, distance = index.plus_proche(lat, lon)

    menu = construire_menu(resto.get("menu", []))
    doc = {
        "name": resto["name"],
        "gradeG": resto.get("gradeG"),
        "adresse": {
            "rue": adresse["rue"],
            "code_postal": adresse["code_postal"],
            "ville": adresse["ville"],
        },
        "menu": menu,
        "location": {"type": "Point", "coordinates": [lon, lat]},  # GeoJSON : [lon, lat]
        "intersection_osmid": osmid,
        "distance_intersection_m": round(distance, 1),
    }
    # Informations facultatives (présentes pour les restaurants venant d'OpenStreetMap)
    for cle in ("osm_id", "cuisine", "telephone", "website", "horaires"):
        if resto.get(cle):
            doc[cle] = resto[cle]
    return doc


def _texte(valeur):
    """Valeur OSM -> texte propre, ou None si absente (NaN, vide)."""
    import pandas as pd

    if valeur is None or (not isinstance(valeur, (list, dict)) and pd.isna(valeur)):
        return None
    texte = str(valeur).strip()
    return texte or None


def restaurants_depuis_gdf(gdf):
    """GeoDataFrame OpenStreetMap -> liste de restaurants au format du projet."""
    resultats, sans_nom = [], 0
    for (type_osm, id_osm), row in gdf.iterrows():
        nom = _texte(row.get("name"))
        if not nom or row.geometry is None or row.geometry.is_empty:
            sans_nom += 1
            continue
        point = row.geometry.representative_point()  # un bâtiment (polygone) -> un point
        numero = _texte(row.get("addr:housenumber")) or ""
        voie = _texte(row.get("addr:street")) or ""
        resultats.append(
            {
                "osm_id": f"{type_osm}/{id_osm}",
                "name": nom,
                "gradeG": None,
                "adresse": {
                    "rue": f"{numero} {voie}".strip(),
                    "code_postal": _texte(row.get("addr:postcode")) or "",
                    "ville": _texte(row.get("addr:city")) or "Tours",
                },
                "position": (point.y, point.x),
                "menu": [],
                "cuisine": _texte(row.get("cuisine")),
                "telephone": _texte(row.get("phone")) or _texte(row.get("contact:phone")),
                "website": _texte(row.get("website")) or _texte(row.get("contact:website")),
                "horaires": _texte(row.get("opening_hours")),
            }
        )
    print(f"  {len(resultats)} restaurants nommés ({sans_nom} sans nom ou sans position ignorés).")
    return resultats


def importer_restaurants_osm(db, index):
    """Importe dans Mongo les restaurants de Tours depuis OpenStreetMap."""
    import osmnx as ox

    print(f"Téléchargement des restaurants OpenStreetMap ({PLACE})...")
    gdf = ox.features_from_place(PLACE, tags=OSM_TAGS)
    restaurants = restaurants_depuis_gdf(gdf)

    deja = {d["osm_id"] for d in db.restaurants.find({"osm_id": {"$exists": True}}, {"osm_id": 1})}
    docs = []
    for resto in restaurants:
        if resto["osm_id"] in deja:
            continue
        doc = construire_document(resto, index)
        if doc:
            docs.append(doc)
    if docs:
        db.restaurants.insert_many(docs)
    print(f"  {len(docs)} restaurants ajoutés dans MongoDB ({len(deja)} déjà présents).")


def ajouter_restaurant(db, driver, index, resto):
    """Ajoute un restaurant dans Mongo ET Neo4j. Renvoie son _id, ou None si ignoré."""
    if resto.get("osm_id"):
        existant = db.restaurants.find_one({"osm_id": resto["osm_id"]})
    else:
        existant = db.restaurants.find_one(
            {"name": resto["name"], "adresse.rue": resto["adresse"]["rue"]}
        )
    if existant:
        print(f"  déjà présent : {resto['name']}")
        return existant["_id"]

    doc = construire_document(resto, index)
    if doc is None:
        print(f"  ADRESSE INTROUVABLE, ignoré : {resto['name']} ({resto['adresse']['rue']})")
        return None

    _id = db.restaurants.insert_one(doc).inserted_id
    _ecrire_neo4j(driver, [_ligne_neo4j({**doc, "_id": _id})])
    print(f"  ajouté : {doc['name']} (intersection {doc['intersection_osmid']}, "
          f"à {doc['distance_intersection_m']:.0f} m)")
    return _id


# ---------------------------------------------------------------------------
# Lien Mongo <-> Neo4j
# ---------------------------------------------------------------------------
def _ligne_neo4j(doc):
    lon, lat = doc["location"]["coordinates"]
    return {
        "mongo_id": str(doc["_id"]),
        "name": doc["name"],
        "lat": lat,
        "lon": lon,
        "osmid": doc["intersection_osmid"],
        "dist": doc.get("distance_intersection_m", 0.0),
    }


def _ecrire_neo4j(driver, rows):
    """Crée ou met à jour les nœuds Restaurant et leur lien vers l'intersection."""
    with driver.session() as session:
        for i in range(0, len(rows), BATCH):
            lot = rows[i : i + BATCH]
            session.run(
                """
                UNWIND $rows AS row
                MERGE (r:Restaurant {mongo_id: row.mongo_id})
                SET r.name = row.name, r.latitude = row.lat, r.longitude = row.lon
                """,
                rows=lot,
            )
            # Supprime l'ancien rattachement (le restaurant a pu être déplacé)
            session.run(
                """
                UNWIND $rows AS row
                MATCH (:Restaurant {mongo_id: row.mongo_id})-[p:PROCHE_DE]->()
                DELETE p
                """,
                rows=lot,
            )
            session.run(
                """
                UNWIND $rows AS row
                MATCH (r:Restaurant {mongo_id: row.mongo_id})
                MATCH (i:Intersection {osmid: row.osmid})
                CREATE (r)-[:PROCHE_DE {distance: row.dist}]->(i)
                """,
                rows=lot,
            )


def synchroniser_neo4j(db, driver):
    """Neo4j devient le reflet de Mongo : ajoute, met à jour, supprime les restaurants."""
    docs = list(db.restaurants.find({"intersection_osmid": {"$exists": True}}))
    rows = [_ligne_neo4j(d) for d in docs]
    ids = [r["mongo_id"] for r in rows]

    _ecrire_neo4j(driver, rows)
    with driver.session() as session:
        supprimes = session.run(
            "MATCH (r:Restaurant) WHERE NOT r.mongo_id IN $ids "
            "DETACH DELETE r RETURN count(r) AS c",
            ids=ids,
        ).single()["c"]
    print(f"Synchronisation : {len(rows)} restaurants dans Neo4j, {supprimes} supprimé(s).")


def verifier(db, driver):
    """Contrôle de cohérence entre les deux bases."""
    mongo_ids = {str(d["_id"]) for d in db.restaurants.find({}, {"_id": 1})}
    with driver.session() as session:
        neo_ids = {r["id"] for r in session.run("MATCH (r:Restaurant) RETURN r.mongo_id AS id")}
        nb_intersections = session.run("MATCH (n:Intersection) RETURN count(n) AS c").single()["c"]
        nb_routes = session.run("MATCH ()-[r:ROUTE]->() RETURN count(r) AS c").single()["c"]
        nb_liens = session.run("MATCH (:Restaurant)-[p:PROCHE_DE]->(:Intersection) RETURN count(p) AS c").single()["c"]

    print("\n--- Vérification ---")
    print(f"Neo4j : {nb_intersections} intersections, {nb_routes} rues, "
          f"{len(neo_ids)} restaurants, {nb_liens} liens PROCHE_DE")
    print(f"Mongo : {len(mongo_ids)} restaurants")
    if mongo_ids == neo_ids and nb_liens == len(neo_ids):
        print("OK : les deux bases sont cohérentes.")
    else:
        print("ATTENTION : écart entre les deux bases.")
        print(f"  dans Mongo seulement : {len(mongo_ids - neo_ids)}")
        print(f"  dans Neo4j seulement : {len(neo_ids - mongo_ids)}")
        print("  -> relancer avec --synchro")


# ---------------------------------------------------------------------------
# Itinéraire : restaurant (MongoDB) -> adresse, plus court chemin dans Neo4j
# ---------------------------------------------------------------------------
def position_depuis_texte(texte):
    """'lat,lon' ou adresse libre -> (lat, lon)."""
    try:
        lat, lon = (float(x) for x in texte.split(","))
        return lat, lon
    except ValueError:
        pass
    position = geocoder({"rue": texte, "code_postal": "", "ville": "Tours"})
    if position is None:
        sys.exit(f"Adresse introuvable : {texte}")
    return position


def chemin_gds(driver, depart, arrivee):
    """Dijkstra pondéré par la longueur des rues, exécuté dans Neo4j (GDS)."""
    with driver.session() as session:
        # YIELD explicite : évite l'avertissement de dépréciation de gds.graph.drop
        session.run("CALL gds.graph.drop($g, false) YIELD graphName RETURN graphName", g=GRAPH_NAME).consume()
        session.run(
            "CALL gds.graph.project($g, 'Intersection', 'ROUTE', "
            "{relationshipProperties: 'length'})",
            g=GRAPH_NAME,
        ).consume()
        rec = session.run(
            """
            MATCH (a:Intersection {osmid: $a}), (b:Intersection {osmid: $b})
            CALL gds.shortestPath.dijkstra.stream($g, {
                sourceNode: a,
                targetNode: b,
                relationshipWeightProperty: 'length'
            })
            YIELD totalCost, nodeIds
            RETURN totalCost,
                   [nid IN nodeIds | gds.util.asNode(nid).osmid] AS osmids
            """,
            a=depart,
            b=arrivee,
            g=GRAPH_NAME,
        ).single()
        session.run("CALL gds.graph.drop($g, false) YIELD graphName RETURN graphName", g=GRAPH_NAME).consume()
    if rec is None:
        return None, None
    return rec["osmids"], rec["totalCost"]


def chemin_networkx(driver, depart, arrivee):
    """Plan B sans plugin : les rues sont lues dans Neo4j, le calcul se fait en Python."""
    import networkx as nx

    H = nx.DiGraph()
    with driver.session() as session:
        for r in session.run(
            "MATCH (u:Intersection)-[r:ROUTE]->(v:Intersection) "
            "RETURN u.osmid AS u, v.osmid AS v, r.length AS length"
        ):
            if H.has_edge(r["u"], r["v"]) and H[r["u"]][r["v"]]["weight"] <= r["length"]:
                continue
            H.add_edge(r["u"], r["v"], weight=r["length"])
    try:
        chemin = nx.shortest_path(H, depart, arrivee, weight="weight")
    except nx.NetworkXNoPath:
        return None, None
    return chemin, nx.shortest_path_length(H, depart, arrivee, weight="weight")


def plus_court_chemin(driver, depart, arrivee):
    """Renvoie ((osmids, distance en m), méthode utilisée)."""
    try:
        return chemin_gds(driver, depart, arrivee), "GDS"
    except Exception as exc:
        print(f"GDS indisponible ({type(exc).__name__}: {exc}), bascule sur networkx.")
        return chemin_networkx(driver, depart, arrivee), "networkx"


def decrire(driver, osmids):
    """Regroupe les tronçons consécutifs portant le même nom de rue."""
    paires = [{"u": u, "v": v} for u, v in zip(osmids, osmids[1:])]
    if not paires:
        return []
    with driver.session() as session:
        rows = list(
            session.run(
                """
                UNWIND range(0, size($paires) - 1) AS i
                WITH i, $paires[i] AS p
                MATCH (:Intersection {osmid: p.u})-[r:ROUTE]->(:Intersection {osmid: p.v})
                WITH i, r ORDER BY i, r.length
                WITH i, head(collect(r)) AS best
                RETURN i, best.name AS name, best.length AS length
                ORDER BY i
                """,
                paires=paires,
            )
        )
    etapes = []
    for row in rows:
        nom = row["name"] or "Rue sans nom"
        if isinstance(nom, list):
            nom = nom[0]
        if etapes and etapes[-1][0] == nom:
            etapes[-1][1] += row["length"]
        else:
            etapes.append([nom, row["length"]])
    return etapes


def ecrire_carte(driver, osmids, pos_resto, nom_resto, pos_adresse, fichier):
    """Écrit une carte HTML (itinéraire en rouge) et l'ouvre dans le navigateur."""
    import folium

    with driver.session() as session:
        rows = session.run(
            "MATCH (n:Intersection) WHERE n.osmid IN $ids "
            "RETURN n.osmid AS osmid, n.latitude AS lat, n.longitude AS lon",
            ids=osmids,
        ).data()
    coord = {r["osmid"]: (r["lat"], r["lon"]) for r in rows}
    trace = [coord[o] for o in osmids if o in coord]

    # Fond Esri : les tuiles « OpenStreetMap » sont refusées (403) quand le HTML est ouvert
    # depuis un fichier local (pas d'en-tête Referer), et CartoDB exige maintenant une clé d'API.
    m = folium.Map(
        location=pos_resto,
        zoom_start=15,
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}",
        attr="Tiles &copy; Esri",
    )
    folium.PolyLine(trace, color="red", weight=5, tooltip="Itinéraire").add_to(m)
    folium.Marker(pos_resto, tooltip=nom_resto, icon=folium.Icon(color="green", icon="cutlery")).add_to(m)
    folium.Marker(pos_adresse, tooltip="Adresse", icon=folium.Icon(color="red")).add_to(m)
    m.fit_bounds(trace + [pos_resto, pos_adresse])
    m.save(fichier)
    print(f"\nCarte enregistrée : {fichier}")
    try:
        webbrowser.open(Path(fichier).resolve().as_uri())
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Menus : remplir les restaurants qui n'en ont pas (OpenStreetMap n'en fournit pas)
# ---------------------------------------------------------------------------
# Menus FICTIFS pour tester l'application : (plat, prix de base en euros, recette)
MENUS_FICTIFS = {
    "francaise": {
        "entrees": [("Soupe à l'oignon", 8.0, "Oignons caramélisés, croûtons, gruyère gratiné."),
                    ("Oeuf mayonnaise", 6.0, "Oeufs mimosa, mayonnaise maison."),
                    ("Rillettes de Tours", 9.0, "Rillettes de porc, pain de campagne grillé.")],
        "plats": [("Magret de canard", 21.0, "Magret rôti, sauce au miel, gratin dauphinois."),
                  ("Steak frites", 17.0, "Pièce de boeuf grillée, frites maison."),
                  ("Sandre au beurre blanc", 19.0, "Filet de sandre, beurre blanc, légumes de saison.")],
        "desserts": [("Crème brûlée", 7.0, "Vanille de Madagascar, sucre caramélisé."),
                     ("Tarte Tatin", 7.5, "Pommes caramélisées, crème fraîche."),
                     ("Île flottante", 7.0, "Meringue, crème anglaise, caramel.")],
    },
    "italienne": {
        "entrees": [("Bruschetta", 7.0, "Pain grillé, tomates, basilic, huile d'olive."),
                    ("Burrata", 9.5, "Burrata crémeuse, tomates, roquette."),
                    ("Carpaccio de boeuf", 11.0, "Boeuf cru, parmesan, citron.")],
        "plats": [("Pizza Margherita", 10.5, "Tomate, mozzarella, basilic."),
                  ("Tagliatelles al ragù", 14.5, "Pâtes fraîches, ragoût de boeuf mijoté."),
                  ("Lasagnes maison", 15.0, "Pâtes, bolognaise, béchamel, gratinées.")],
        "desserts": [("Tiramisu", 6.5, "Mascarpone, café, cacao."),
                     ("Panna cotta", 6.0, "Crème vanille, coulis de fruits rouges."),
                     ("Glace artisanale", 5.5, "Deux boules au choix.")],
    },
    "japonaise": {
        "entrees": [("Soupe miso", 4.5, "Bouillon dashi, tofu, algues wakamé."),
                    ("Gyozas", 7.0, "Raviolis grillés au porc et chou."),
                    ("Edamame", 5.0, "Fèves de soja au sel.")],
        "plats": [("Assortiment de sushis", 16.0, "8 pièces : saumon, thon, crevette, avocat."),
                  ("Ramen au porc", 14.5, "Nouilles, bouillon, porc braisé, oeuf mollet."),
                  ("Donburi poulet teriyaki", 13.5, "Riz, poulet laqué, légumes sautés.")],
        "desserts": [("Mochi glacé", 4.5, "Pâte de riz, glace au choix."),
                     ("Dorayaki", 4.0, "Pancakes fourrés à la pâte de haricots rouges."),
                     ("Thé vert glacé", 3.5, "Thé matcha servi frais.")],
    },
    "burger": {
        "entrees": [("Nuggets de poulet", 6.0, "Poulet pané, sauce barbecue."),
                    ("Onion rings", 5.0, "Rondelles d'oignon panées."),
                    ("Salade coleslaw", 4.0, "Chou, carotte, sauce crémeuse.")],
        "plats": [("Burger classique", 12.5, "Boeuf, cheddar, salade, tomate, sauce maison."),
                  ("Burger chèvre-miel", 13.5, "Boeuf, chèvre chaud, miel, roquette."),
                  ("Burger poulet croustillant", 12.0, "Poulet pané, salade, sauce piquante.")],
        "desserts": [("Cookie chaud", 4.5, "Pépites de chocolat, glace vanille."),
                     ("Milkshake", 5.5, "Vanille, chocolat ou fraise."),
                     ("Brownie", 5.0, "Chocolat noir, noix de pécan.")],
    },
    "indienne": {
        "entrees": [("Samoussas", 6.0, "Beignets de légumes épicés, chutney à la menthe."),
                    ("Oignon bhaji", 5.5, "Beignets d'oignon aux épices."),
                    ("Soupe de lentilles", 6.5, "Lentilles corail, cumin, citron.")],
        "plats": [("Poulet tikka masala", 15.5, "Poulet mariné, sauce tomate crémeuse, riz basmati."),
                  ("Agneau korma", 17.0, "Agneau mijoté, sauce aux amandes."),
                  ("Curry de légumes", 13.0, "Légumes de saison, lait de coco, riz.")],
        "desserts": [("Lassi à la mangue", 4.5, "Yaourt, mangue, glaçons."),
                     ("Kheer", 5.0, "Riz au lait, cardamome, pistaches."),
                     ("Gulab jamun", 5.5, "Boulettes de lait frites, sirop de rose.")],
    },
    "orientale": {
        "entrees": [("Houmous maison", 6.5, "Pois chiches, tahini, citron, huile d'olive."),
                    ("Taboulé", 6.0, "Persil, boulgour, tomate, menthe."),
                    ("Falafels", 7.0, "Boulettes de pois chiches, sauce tahini.")],
        "plats": [("Assiette mixte", 17.5, "Brochettes, falafels, taboulé, pain pita."),
                  ("Tajine de poulet citron", 16.0, "Poulet, citron confit, olives, semoule."),
                  ("Kebab maison", 10.5, "Viande grillée, salade, oignons, sauce blanche.")],
        "desserts": [("Baklava", 5.0, "Pâte filo, pistaches, sirop de fleur d'oranger."),
                     ("Thé à la menthe", 3.0, "Thé vert, menthe fraîche."),
                     ("Cornes de gazelle", 4.5, "Pâtisserie aux amandes.")],
    },
    "asiatique": {
        "entrees": [("Rouleaux de printemps", 6.0, "Crevettes, vermicelles, menthe, sauce cacahuète."),
                    ("Soupe tom yum", 8.5, "Bouillon épicé, crevettes, citronnelle."),
                    ("Nems au poulet", 6.5, "Galettes de riz frites, salade, menthe.")],
        "plats": [("Pad thaï", 13.0, "Nouilles de riz sautées, poulet, cacahuètes, citron vert."),
                  ("Bo bun", 12.5, "Vermicelles, boeuf sauté, nems, salade."),
                  ("Riz cantonais", 10.5, "Riz sauté, oeuf, jambon, petits pois.")],
        "desserts": [("Perles de coco", 5.0, "Tapioca au lait de coco."),
                     ("Banane flambée", 6.0, "Banane caramélisée, glace coco."),
                     ("Litchis", 4.5, "Litchis au sirop.")],
    },
    "crepes": {
        "entrees": [("Salade du marché", 8.0, "Salade verte, noix, vinaigrette maison."),
                    ("Soupe du jour", 6.0, "Légumes de saison."),
                    ("Planche de charcuterie", 9.5, "Jambon, saucisson, cornichons.")],
        "plats": [("Galette complète", 9.5, "Sarrasin, jambon, emmental, oeuf."),
                  ("Galette chèvre-noix", 10.5, "Sarrasin, chèvre, noix, salade."),
                  ("Galette saumon", 12.0, "Sarrasin, saumon fumé, crème citronnée.")],
        "desserts": [("Crêpe beurre-sucre", 4.5, "Froment, beurre demi-sel, sucre."),
                     ("Crêpe chocolat-chantilly", 6.0, "Chocolat fondu, crème chantilly."),
                     ("Crêpe Suzette", 7.0, "Beurre d'orange, Grand Marnier.")],
    },
}

# Balise OpenStreetMap `cuisine` -> groupe de menu (autre ou absente : cuisine française)
GROUPES_CUISINE = {
    "french": "francaise", "regional": "francaise", "steak_house": "francaise", "bistro": "francaise",
    "italian": "italienne", "pizza": "italienne", "pasta": "italienne",
    "japanese": "japonaise", "sushi": "japonaise", "ramen": "japonaise",
    "burger": "burger", "american": "burger", "sandwich": "burger", "fast_food": "burger",
    "indian": "indienne", "pakistani": "indienne", "nepalese": "indienne",
    "lebanese": "orientale", "moroccan": "orientale", "kebab": "orientale",
    "turkish": "orientale", "middle_eastern": "orientale", "arab": "orientale",
    "chinese": "asiatique", "thai": "asiatique", "vietnamese": "asiatique",
    "asian": "asiatique", "korean": "asiatique",
    "crepe": "crepes", "pancake": "crepes",
}
GRADES_FICTIFS = ["A", "B", "B", "C", "D"]


def menu_fictif(cuisine, rng):
    """Menu fictif de 5 plats (2 entrées, 2 plats, 1 dessert) adapté à la cuisine."""
    groupe = "francaise"
    for mot in re.split(r"[;,]", cuisine or ""):
        if mot.strip().lower() in GROUPES_CUISINE:
            groupe = GROUPES_CUISINE[mot.strip().lower()]
            break
    carte = MENUS_FICTIFS[groupe]
    choisis = rng.sample(carte["entrees"], 2) + rng.sample(carte["plats"], 2) + rng.sample(carte["desserts"], 1)
    return [
        {"name": nom, "prix": max(3.0, prix + rng.choice([-1.0, -0.5, 0.0, 0.5, 1.0])), "recette": recette}
        for nom, prix, recette in choisis
    ]


# ---------------------------------------------------------------------------
# Commandes
# ---------------------------------------------------------------------------
def connecter_mongo():
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    client.admin.command("ping")
    print(f"MongoDB OK ({MONGO_URI}, base « {MONGO_DB} »)")
    return client[MONGO_DB]


def ouvrir_neo4j():
    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
    driver.verify_connectivity()
    print(f"Neo4j OK ({NEO4J_URI})")
    return driver


def vider_neo4j(driver):
    with driver.session() as session:
        session.run(
            "MATCH (n) CALL { WITH n DETACH DELETE n } IN TRANSACTIONS OF 10000 ROWS"
        )


def cmd_construire(args):
    db = connecter_mongo()
    with ouvrir_neo4j() as driver:
        if args.reset:
            print("Remise à zéro des deux bases...")
            db.restaurants.drop()
            vider_neo4j(driver)

        preparer_neo4j(driver)
        preparer_mongo(db)

        if reseau_deja_importe(driver):
            print("Réseau routier déjà présent dans Neo4j : import ignoré.")
        elif args.sans_reseau:
            sys.exit("Aucun réseau dans Neo4j et --sans-reseau demandé : rien à relier.")
        else:
            importer_reseau(driver)

        index = Intersections.depuis_neo4j(driver)
        print(f"{len(index.osmids)} intersections chargées pour le rattachement.")

        if args.restaurants or args.exemples:
            if args.restaurants:
                with open(args.restaurants, encoding="utf-8") as f:
                    restaurants = json.load(f)
            else:
                restaurants = RESTAURANTS_EXEMPLE
            print(f"Ajout de {len(restaurants)} restaurant(s)...")
            for resto in restaurants:
                ajouter_restaurant(db, driver, index, resto)
                time.sleep(0.05)  # reste sous la limite de débit de l'API d'adresses
        elif not args.sans_restaurants:
            importer_restaurants_osm(db, index)

        synchroniser_neo4j(db, driver)
        verifier(db, driver)


def cmd_synchroniser(args):
    db = connecter_mongo()
    with ouvrir_neo4j() as driver:
        synchroniser_neo4j(db, driver)
        verifier(db, driver)


def cmd_liste(args):
    db = connecter_mongo()
    total = db.restaurants.count_documents({})
    print(f"{total} restaurants. Les {min(total, args.nombre)} premiers :")
    for d in db.restaurants.find({}, {"name": 1, "adresse.rue": 1}).limit(args.nombre):
        print(f"  {d['name']}  ({d['adresse']['rue'] or 'adresse inconnue'})")


def cmd_menus(args):
    db = connecter_mongo()
    # Par défaut, seuls les restaurants SANS menu sont modifiés
    filtre = {} if args.ecraser else {"$or": [{"menu": {"$exists": False}}, {"menu": {"$size": 0}}]}
    total = db.restaurants.count_documents({})

    if args.fichier:
        with open(args.fichier, encoding="utf-8") as f:
            menus = json.load(f)
        par_nom = {nom.strip().lower(): plats for nom, plats in menus.items()}
        modifies, trouves = 0, set()
        for d in db.restaurants.find(filtre, {"name": 1}):
            cle = d["name"].strip().lower()
            if cle in par_nom:
                db.restaurants.update_one({"_id": d["_id"]}, {"$set": {"menu": construire_menu(par_nom[cle])}})
                modifies += 1
                trouves.add(cle)
        print(f"{modifies} restaurant(s) mis à jour sur {total}.")
        absents = [n for n in menus if n.strip().lower() not in trouves]
        if absents:
            print(f"Sans correspondance (nom introuvable ou menu déjà rempli) : {', '.join(absents)}")
    else:
        modifies = 0
        for d in db.restaurants.find(filtre, {"name": 1, "cuisine": 1, "gradeG": 1}):
            rng = random.Random(str(d["_id"]))  # même restaurant -> même menu à chaque exécution
            maj = {"menu": construire_menu(menu_fictif(d.get("cuisine"), rng))}
            if not d.get("gradeG"):
                maj["gradeG"] = rng.choice(GRADES_FICTIFS)
            db.restaurants.update_one({"_id": d["_id"]}, {"$set": maj})
            modifies += 1
        print(f"{modifies} restaurant(s) mis à jour sur {total} (menus et gradeG FICTIFS).")

    sans_menu = db.restaurants.count_documents({"$or": [{"menu": {"$exists": False}}, {"menu": {"$size": 0}}]})
    print(f"Restaurants encore sans menu : {sans_menu}.")


def cmd_itineraire(args):
    db = connecter_mongo()

    # 1. MongoDB : le restaurant et son intersection
    trouves = list(
        db.restaurants.find({"name": {"$regex": re.escape(args.restaurant), "$options": "i"}})
    )
    if not trouves:
        sys.exit(f"Aucun restaurant ne correspond à « {args.restaurant} » (essaie la commande « liste »).")
    resto = trouves[0]
    if len(trouves) > 1:
        print(f"{len(trouves)} restaurants correspondent, le premier est utilisé.")
    lon_r, lat_r = resto["location"]["coordinates"]
    print(f"Restaurant : {resto['name']} ({resto['adresse']['rue'] or 'adresse inconnue'})")

    # 2. L'adresse de destination
    lat_a, lon_a = position_depuis_texte(args.adresse)

    with ouvrir_neo4j() as driver:
        index = Intersections.depuis_neo4j(driver)
        depart = resto["intersection_osmid"]
        arrivee, ecart = index.plus_proche(lat_a, lon_a)
        print(f"Adresse    : {args.adresse} (intersection {arrivee}, à {ecart:.0f} m)")

        # 3. Plus court chemin dans Neo4j
        (osmids, cout), methode = plus_court_chemin(driver, depart, arrivee)
        if not osmids:
            sys.exit("Aucun itinéraire trouvé entre ces deux points.")

        print(f"\nDistance par la route : {cout / 1000:.2f} km "
              f"({len(osmids)} intersections, calcul : {methode})\n")
        for nom, longueur in decrire(driver, osmids):
            print(f"  - {nom} : {longueur:.0f} m")

        if args.carte:
            ecrire_carte(driver, osmids, (lat_r, lon_r), resto["name"], (lat_a, lon_a), args.carte)


def main():
    parser = argparse.ArgumentParser(
        description="Projet Tours : Neo4j (réseau routier) + MongoDB (restaurants)"
    )
    sub = parser.add_subparsers(dest="commande", required=True)

    p = sub.add_parser("construire", help="construit les deux bases et le lien entre elles")
    p.add_argument("--reset", action="store_true", help="vide les deux bases avant")
    p.add_argument("--sans-reseau", action="store_true", help="n'importe pas le réseau OSM")
    p.add_argument("--exemples", action="store_true", help="5 restaurants fictifs au lieu d'OpenStreetMap")
    p.add_argument("--sans-restaurants", action="store_true", help="n'importe aucun restaurant")
    p.add_argument("--restaurants", metavar="FICHIER.json", help="liste de restaurants à importer")
    p.set_defaults(fonction=cmd_construire)

    p = sub.add_parser("synchroniser", help="recopie Mongo vers Neo4j")
    p.set_defaults(fonction=cmd_synchroniser)

    p = sub.add_parser("liste", help="liste des restaurants de la base")
    p.add_argument("-n", "--nombre", type=int, default=30, help="nombre de restaurants affichés")
    p.set_defaults(fonction=cmd_liste)

    p = sub.add_parser("menus", help="remplit les menus des restaurants qui n'en ont pas")
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument("--fictifs", action="store_true", help="menus et gradeG fictifs, selon la cuisine")
    source.add_argument("--fichier", metavar="MENUS.json", help='JSON {"Nom du restaurant": [{"name","prix","recette"}]}')
    p.add_argument("--ecraser", action="store_true", help="remplace aussi les menus déjà remplis")
    p.set_defaults(fonction=cmd_menus)

    p = sub.add_parser("itineraire", help="itinéraire d'un restaurant vers une adresse")
    p.add_argument("restaurant", help="nom (ou partie du nom) du restaurant")
    p.add_argument("adresse", help="adresse libre ou 'lat,lon'")
    p.add_argument("--carte", metavar="FICHIER.html", help="écrit et ouvre une carte HTML")
    p.set_defaults(fonction=cmd_itineraire)

    args = parser.parse_args()
    args.fonction(args)


if __name__ == "__main__":
    main()