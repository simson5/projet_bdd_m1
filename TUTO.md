# Comment lancer projet

Taper dans le terminal :
```
docker compose up -d
```

/!\ Démarrer Docker Desktop si vous êtes sous Windows.

## Tester que les services sont bien démarrés

- Tester MongoDB:
```
docker compose exec mongo mongosh --eval "db.runCommand({ping: 1})"
```
Si tout fonctionne, vous pouvez ouvrir un terminal MongoDB:
```
docker compose exec -it mongo mongosh
```
Sélectionner le keyspace: ``use dropmeal_mongo``
Vous pouvez ensuite exécuter des commandes sur les deux collections existantes: ``restaurants`` et ``avis``
Pour quitter, utiliser Ctrl + C.

Vous pouvez également consulter la base de données avec MongoDB Compass, en utilisant le port par défaut ``27017``.

<br>

- Tester Cassandra :
```
docker compose exec cassandra nodetool status
```

Si tout fonctionne, vous pouvez ouvrir un terminal Cassandra :
```
docker compose exec -it cassandra cqlsh
```
Sélectionner le keyspace: ``use livraison;``
Afficher les tables disponibles: ``DESCRIBE TABLES;``
Vous pouvez ensuite explorer les tables et exécuter des requêtes SQL. Amusez-vous ! ;)
Pour quitter, taper `exit`
 
<br>

- Tester Neo4j:

Dans votre navigateur, ouvrir l'adresse suivante :
```
http://localhost:7474/
```

identifiant : 
- Nom d'utilisateur: `neo4j`
- Mot de passe: `password`

Tester le plugin Graph Data Science (GDS) de Neo4j :
```
docker compose exec neo4j cypher-shell -u neo4j -p password "RETURN gds.version()"
```

# Comment tester l'API ?
La documentation Swagger est disponible à l'adresse suivante :
```
http://localhost:8000/docs
```

Le point de contrôle de santé (health check) est disponible à l'adresse suivante :
```
http://localhost:8000/sante
```

# Comment tester le Web Admin et le Web Client ?

## Web Admin
Ouvrir votre navigateur et saisir l'URL suivante :
```
http://localhost:5174/
```

## Web Client
Ouvrir votre navigateur et saisir l'URL suivante :
```
http://localhost:5173/
```


# Arrêter les serveurs

Conserver les données :
```
docker compose down
```

Tout supprimer (y compris les volumes et donc les données) :
```
docker compose down -v
```

/!\ Attention : Au premier démarrage, Neo4j télécharge le plugin GDS. Une connexion Internet est donc nécessaire. Il faut également patienter quelques instants avant que le service soit opérationnel.