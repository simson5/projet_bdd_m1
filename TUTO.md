# comment lancer les serveurs bdd

taper dans terminal:
```
docker compose run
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
