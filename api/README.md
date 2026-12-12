# API (FastAPI)

Lancement et installation : voir [`TUTO.md`](../TUTO.md). Documentation Swagger : http://localhost:8000/docs

## Organisation

| Fichier | Base | Contenu |
|---|---|---|
| `app/routers/restaurants.py` | MongoDB | R1 a R7 (catalogue, menus, avis) |
| `app/routers/commandes.py` | Cassandra | Q1 a Q4b + `POST /commandes` (les 3 bases) |
| `app/routers/livreurs.py` | Neo4j + Cassandra | flotte de livreurs, positions GPS (Q5) |
| `app/routers/admin.py` | MongoDB + Neo4j | ajout / modification / suppression des restaurants et menus (front `web_admin`) |
| `app/neo4j_livreurs.py` | Neo4j | flotte commune : creation au demarrage, livreur pris au hasard, liberation |
| `app/itineraire.py` | Neo4j | plus court chemin restaurant -> client (Dijkstra GDS, plan B Cypher) |
| `app/simulation.py` | Cassandra + Neo4j | livraison simulee : statuts + 1 point GPS par seconde, puis livreur libere |
| `app/suivi.py` | Cassandra | ecritures communes : statut d'une commande, position d'un livreur |
| `app/schemas.py` | - | formats JSON en entree / sortie (Pydantic) |
| `app/parametres.py` | - | id dans l'URL (valides + exemples Swagger), reponses d'erreur |
| `app/db.py` | - | connexions, ouvertes une seule fois au demarrage |

Les requetes a ecrire existent deja : `mongo/exemple.js`, `cassandra/exemple.cql`
et la section 7 du notebook (`trouver_livreur`, `maj_livreur`).

## Coder une route

Remplacer `raise a_implementer()` par la logique. La base arrive en parametre
(ne jamais creer de `MongoClient` / `Cluster` / `driver` dans une route) :

```python
@router.get("/{id_restaurant}", response_model=Restaurant, ...)
def fiche_restaurant(mongo: MongoDep, id_restaurant: IdRestaurant, disponibles: bool = True):
    doc = mongo.restaurants.find_one({"_id": ObjectId(id_restaurant)})
    if doc is None:
        raise HTTPException(404, "Restaurant introuvable")
    ...
    return {...}  # FastAPI verifie la reponse avec response_model
```

## Pieges a connaitre

**MongoDB**
- L'id arrive deja valide (24 hexa) : `ObjectId(id_restaurant)` ne peut pas echouer.
- En sortie, renommer `_id` en `id` et le convertir en texte : `str(doc["_id"])`.
- Prix : `Decimal128` -> `plat["prix"].to_decimal()` (et `Decimal128(str(x))` pour ecrire).
- GeoJSON : `coordinates` = `[lon, lat]`, notre `Position` = `{latitude, longitude}`.
- Avis en double : attraper `pymongo.errors.DuplicateKeyError` -> `HTTPException(409, ...)`.

**Cassandra**
- Requetes preparees avec `?` (une fois, puis reutilisees) :
  `stmt = cassandra.prepare("SELECT * FROM commandes WHERE id_commande = ?")`
  puis `cassandra.execute(stmt, [id_commande]).one()` (`None` si absent -> 404).
- Ecriture dans plusieurs tables : `BatchStatement` (comme le `BEGIN BATCH` de `exemple.cql`).
- Les UDT (`adresse`, `position`, `ligne_commande`) reviennent comme des objets :
  `row.adresse_livraison.rue`, `row.adresse_livraison.position.latitude`.
- Les `uuid`, `decimal` et `timestamp` sont deja des types Python (`UUID`, `Decimal`, `datetime`).

**Neo4j**
- `with neo4j.session() as session: session.run("...", id=str(id_livreur)).data()`
- Les id de livreur sont des UUID **en texte** (meme valeur que dans Cassandra).
- Le restaurant : `MATCH (:Restaurant {mongo_id: $id})-[:PROCHE_DE]->(cible:Intersection)`
  (cree par `python neo4j/restaurants.py`).
- Livreurs : `app/neo4j_livreurs.py` (flotte commune, pas de recherche par la route).
- Itineraire : `app/itineraire.py` (projection GDS `reseau_api` gardee en memoire dans Neo4j).

**Simulation de la livraison** (variables d'environnement, valeurs par defaut) :
`NB_LIVREURS=10`, `SIMULATION=1` (0 pour faire avancer les commandes a la main dans Swagger),
`SIMULATION_PREPARATION_S=10`, `SIMULATION_VITESSE_MS=15` (vitesse acceleree pour la demo).

## Tester

Swagger (`/docs`) > une route > *Execute* : les id d'exemple sont proposes dans une liste.
Une route pas encore codee repond `501`, un parametre au mauvais format `422`.
