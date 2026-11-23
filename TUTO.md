# comment lancer les serveurs bdd

taper dans terminal:
```
docker compose up -d
```

/!\ demarer docker desktop si sur windows

## tester que les services sont bien demarer

tester mongo:
```
docker compose exec mongo mongosh --eval "db.runCommand({ping: 1})"
```

<br>

tester redis:
```
docker compose exec redis redis-cli ping
```

<br>

tester cassandra:
```
docker compose exec cassandra nodetool status
```
 
<br>

tester neo4j:

dans navigeteur taper
```
http://localhost:7474/
```

(identifiant : `neo4j` / mot de passe : `password`)

tester le plugin Graph Data Science (GDS) de neo4j :
```
docker compose exec neo4j cypher-shell -u neo4j -p password "RETURN gds.version()"
```

## arreter les serveurs

garder les donnees :
```
docker compose down
```

tout effacer (supprime aussi les volumes, donc les donnees) :
```
docker compose down -v
```

/!\ au premier demarrage, neo4j telecharge le plugin GDS : il faut une connexion internet et attendre un peu avant qu'il reponde.

## reseau (pour l'API)

les 4 bdd sont sur le meme reseau docker `dropmeal-net`.

- API lancee sur la machine (python dans le terminal) : utiliser `localhost`
  (`mongodb://localhost:27017`, `redis://localhost:6379`, `localhost:9042`, `bolt://localhost:7687`)
- API lancee dans un conteneur : l'ajouter au reseau `dropmeal-net` et utiliser le nom du service
  (`mongodb://mongo:27017`, `redis://redis:6379`, `cassandra:9042`, `bolt://neo4j:7687`)

## creer les tables cassandra

```
docker compose exec cassandra cqlsh -f /scripts/schema.cql
```

(optionnel) inserer une commande d'exemple et lancer les 5 requetes :
```
docker compose exec cassandra cqlsh -f /scripts/exemple.cql
```

## creer les collections mongodb

(efface et recree les collections `restaurants` et `avis` de la base `livraison`)
```
docker compose exec mongo mongosh --quiet livraison --file /scripts/schema.js
```

(optionnel) inserer 3 restaurants d'exemple et lancer les requetes :
```
docker compose exec mongo mongosh --quiet livraison --file /scripts/exemple.js
```

## lancer l'API (FastAPI)

prerequis : les bdd sont demarrees et les schemas cassandra et mongo sont charges (voir plus haut).

une seule fois, creer un environnement python et installer les dependances :
```
cd api
python -m venv .venv
.venv\Scripts\activate        (windows)
source .venv/bin/activate     (mac / linux)
pip install -r requirements.txt
```

lancer (depuis le dossier `api`, venv active) :
```
uvicorn app.main:app --reload
```

- documentation interactive (Swagger) : http://localhost:8000/docs
- verifier que l'API joint les 3 bdd : http://localhost:8000/sante
- les routes pas encore codees repondent `501 Route pas encore implementee`
