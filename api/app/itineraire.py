"""Itineraire restaurant -> client par les rues de Tours (Neo4j).

1. Depart : l'intersection reliee au restaurant (`(:Restaurant)-[:PROCHE_DE]->(:Intersection)`),
   sinon l'intersection la plus proche de sa position.
2. Arrivee : l'intersection la plus proche de l'adresse du client.
3. Plus court chemin pondere par la longueur des rues (`ROUTE.length`, sens uniques respectes) :
   Dijkstra de Graph Data Science, sur une projection du reseau gardee en memoire.
   Plan B sans GDS : `shortestPath` de Cypher (nombre de rues, pas de metres).
"""

import math
import threading

from . import config

PROJECTION = "reseau_api"
_verrou = threading.Lock()


def distance_m(lat1, lon1, lat2, lon2):
    """Distance a vol d'oiseau (haversine), en metres."""
    r = 6_371_000
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _intersection_la_plus_proche(session, lat, lon):
    rec = session.run(
        """
        MATCH (i:Intersection)
        WITH i, point.distance(point({latitude: i.latitude, longitude: i.longitude}),
                               point({latitude: $lat, longitude: $lon})) AS d
        ORDER BY d LIMIT 1
        RETURN i.osmid AS osmid
        """,
        lat=lat, lon=lon,
    ).single()
    return rec["osmid"] if rec else None


def _intersection_du_restaurant(session, id_restaurant, lat, lon):
    rec = session.run(
        "MATCH (:Restaurant {mongo_id: $id})-[:PROCHE_DE]->(i:Intersection) RETURN i.osmid AS osmid LIMIT 1",
        id=id_restaurant,
    ).single()
    return rec["osmid"] if rec else _intersection_la_plus_proche(session, lat, lon)


def _projeter(session):
    """Projection GDS du reseau (une seule fois, puis reutilisee par toutes les commandes)."""
    with _verrou:
        existe = session.run("CALL gds.graph.exists($g) YIELD exists RETURN exists", g=PROJECTION).single()["exists"]
        if not existe:
            session.run(
                "CALL gds.graph.project($g, 'Intersection', 'ROUTE', {relationshipProperties: 'length'}) "
                "YIELD graphName RETURN graphName",
                g=PROJECTION,
            ).consume()


def _chemin_gds(session, depart, arrivee):
    _projeter(session)
    rec = session.run(
        """
        MATCH (a:Intersection {osmid: $a}), (b:Intersection {osmid: $b})
        CALL gds.shortestPath.dijkstra.stream($g, {
            sourceNode: a, targetNode: b, relationshipWeightProperty: 'length'
        })
        YIELD totalCost, nodeIds
        RETURN totalCost,
               [nid IN nodeIds | [gds.util.asNode(nid).latitude, gds.util.asNode(nid).longitude]] AS points
        """,
        a=depart, b=arrivee, g=PROJECTION,
    ).single()
    return (rec["points"], rec["totalCost"]) if rec else (None, None)


def _chemin_cypher(session, depart, arrivee):
    """Plan B : le moins de rues possible (sens uniques ignores si besoin)."""
    for motif in ("-[:ROUTE*..400]->", "-[:ROUTE*..400]-"):
        rec = session.run(
            f"""
            MATCH (a:Intersection {{osmid: $a}}), (b:Intersection {{osmid: $b}})
            MATCH p = shortestPath((a){motif}(b))
            RETURN [n IN nodes(p) | [n.latitude, n.longitude]] AS points,
                   reduce(s = 0.0, r IN relationships(p) | s + r.length) AS cout
            """,
            a=depart, b=arrivee,
        ).single()
        if rec:
            return rec["points"], rec["cout"]
    return None, None


def calculer(neo4j, id_restaurant, depart, arrivee):
    """`depart` (restaurant) et `arrivee` (client) : tuples (lat, lon).

    Retourne {distance_m, duree_s, methode, points: [{latitude, longitude}, ...]}.
    Sans reseau routier dans Neo4j : ligne droite (methode "vol d'oiseau")."""
    points, cout, methode = None, None, "vol d'oiseau"
    try:
        with neo4j.session() as session:
            a = _intersection_du_restaurant(session, id_restaurant, *depart)
            b = _intersection_la_plus_proche(session, *arrivee)
            if a is not None and b is not None:
                try:
                    points, cout = _chemin_gds(session, a, b)
                    methode = "Dijkstra (Neo4j GDS)"
                except Exception:
                    points, cout = _chemin_cypher(session, a, b)
                    methode = "shortestPath (Cypher)"
    except Exception:
        points = None

    if points:
        trace = [list(depart), *points, list(arrivee)]
        # + les bouts restaurant -> 1re intersection et derniere intersection -> client
        total = (cout or 0.0) + distance_m(*trace[0], *trace[1]) + distance_m(*trace[-2], *trace[-1])
    else:
        trace, methode = [list(depart), list(arrivee)], "vol d'oiseau"
        total = distance_m(*depart, *arrivee)
    return {
        "distance_m": round(total, 1),
        "duree_s": round(total / config.SIMULATION_VITESSE_MS),
        "methode": methode,
        "points": [{"latitude": la, "longitude": lo} for la, lo in trace],
    }
