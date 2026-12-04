from neo4j import GraphDatabase
import time
import numpy as np

class Intersections:
    """Index en mémoire des intersections pour trouver la plus proche d'un point."""

    def __init__(self, osmids, lats, lons):
        self.osmids = list(osmids)
        self.lat = np.radians(np.asarray(lats, dtype=float))
        self.lon = np.radians(np.asarray(lons, dtype=float))

    def plus_proche(self, lat, lon):
        """Renvoie (osmid, distance en mètres) de l'intersection la plus proche (haversine)."""
        la, lo = np.radians(lat), np.radians(lon)
        a = (
            np.sin((self.lat - la) / 2) ** 2
            + np.cos(la) * np.cos(self.lat) * np.sin((self.lon - lo) / 2) ** 2
        )
        i = int(np.argmin(a))
        return self.osmids[i], float(2 * 6371000 * np.arcsin(np.sqrt(a[i])))

    

class Neo4jManager:
    def __init__(self, neo4j_uri, neo4j_user, neo4j_password, batch=5000, tentatives=30):
        self.batch = int(batch)
        self.driver = GraphDatabase.driver(neo4j_uri, auth=(neo4j_user, neo4j_password))

        # tester si neo4j est bien lancé
        for i in range(1, tentatives + 1):
            try:
                self.driver.verify_connectivity()
                break
            except Exception:
                print(f"Neo4j pas prêt ({i}/{tentatives})...")
                time.sleep(3)
        else:
            raise RuntimeError(f"Neo4j injoignable ({neo4j_uri})")

        with self.driver.session() as s:
            s.run("CREATE CONSTRAINT intersection_id IF NOT EXISTS "
                  "FOR (n:Intersection) REQUIRE n.osmid IS UNIQUE")
            s.run("CREATE CONSTRAINT restaurant_id IF NOT EXISTS "
                  "FOR (r:Restaurant) REQUIRE r.mongo_id IS UNIQUE")

    def reseau_deja_importe(self):
        with self.driver.session() as session:
            return session.run("MATCH (n:Intersection) RETURN count(n) AS c").single()["c"] > 0

    def nb_restaurants(self):
        with self.driver.session() as s:
            return s.run("MATCH (r:Restaurant) RETURN count(r) AS c").single()["c"]

    def importer_reseau(self, node_rows, edge_rows):
        """node_rows: [{osmid, lat, lon}], edge_rows: [{u, v, name, length}]."""
        b = self.batch
        with self.driver.session() as s:
            # Repart de zéro si un import précédent a été interrompu
            s.run("MATCH (n:Intersection) CALL { WITH n DETACH DELETE n } IN TRANSACTIONS OF 10000 ROWS")

            for i in range(0, len(node_rows), b):
                s.run(
                    "UNWIND $rows AS row "
                    "CREATE (:Intersection {osmid: row.osmid, latitude: row.lat, longitude: row.lon})",
                    rows=node_rows[i : i + b],
                )
                #print(f"  intersections : {min(i + b, len(node_rows))}/{len(node_rows)}")

            for i in range(0, len(edge_rows), b):
                s.run(
                    "UNWIND $rows AS row "
                    "MATCH (u:Intersection {osmid: row.u}) "
                    "MATCH (v:Intersection {osmid: row.v}) "
                    "CREATE (u)-[:ROUTE {name: row.name, length: row.length}]->(v)",
                    rows=edge_rows[i : i + b],
                )
                #print(f"  rues : {min(i + b, len(edge_rows))}/{len(edge_rows)}")

            s.run("MERGE (:Meta {nom: 'reseau'})")

    def charger_intersections(self):
        with self.driver.session() as s:
            rows = s.run(
                "MATCH (n:Intersection) RETURN n.osmid AS osmid, n.latitude AS lat, n.longitude AS lon"
            ).data()
        if not rows:
            raise RuntimeError("Aucune intersection dans Neo4j : importer d'abord le réseau.")
        return Intersections([r["osmid"] for r in rows], [r["lat"] for r in rows], [r["lon"] for r in rows])

    def synchroniser_restaurants(self, docs):
        """Crée un nœud Restaurant par document Mongo, relié à son intersection la plus proche."""
        rows = []
        for d in docs:
            lon, lat = d["adresse"]["position"]["coordinates"]
            rows.append({
                "mongo_id": str(d["_id"]),  # lien Neo4j -> Mongo
                "name": d["nom"],
                "lat": lat,
                "lon": lon,
                "osmid": d["intersection_osmid"],  # lien Mongo -> Neo4j
                "dist": d.get("distance_intersection_m", 0.0),
            })

        b = self.batch
        with self.driver.session() as s:
            for i in range(0, len(rows), b):
                s.run(
                    "UNWIND $rows AS row "
                    "MERGE (r:Restaurant {mongo_id: row.mongo_id}) "
                    "SET r.name = row.name, r.latitude = row.lat, r.longitude = row.lon "
                    "WITH r, row "
                    "MATCH (i:Intersection {osmid: row.osmid}) "
                    "MERGE (r)-[p:PROCHE_DE]->(i) SET p.distance = row.dist",
                    rows=rows[i : i + b],
                )
        #print(f"{len(rows)} restaurants synchronisés dans Neo4j.")

    def fermer(self):
        self.driver.close()