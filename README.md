# projet BDD : Livraison
application de livraison, bute est de faire la manipulation des diferent base de donnes
## techno de BDD:
- ``Neo4j`` (graphes)
- ``MongoDB`` (flexible/JSON)
- ``Cassandra`` (gro volumes)
- ``Redis`` (cache)

``Neo4j`` itineraire plus proche, on retiens un cart de ville avec des point de collect, les rues, carfoures, surcharge de trafique etc.

``MongoDB`` retiens en JSON les information sur les plats, les resteu et menu.

``Cassandra`` Historique des commandes, status de livraison, historiques de GPS (règlement des litiges , detection fraude)

``Redis`` Position temps reels de livreurs, pubs + promotions, cache (seesion de connexion etc)

## Resumé
### Quand un client passe commande
1. Il parcourt les restaurants et les menus dans ``MongoDB`` (avec un cache ``Redis`` pour les plus consultés).
2. Il valide : la commande est enregistrée dans ``Cassandra``.
3. ``Redis`` trouve les livreurs disponibles les plus proches.
4. ``Neo4j`` calcule l'itinéraire livreur -> restaurant -> client.

### Pendant la livraison
1. Le livreur envoie sa position toutes les secondes : elle remplace l'ancienne dans Redis.
2. Chaque position et chaque changement de statut sont aussi archivés dans Cassandra.
3. Le client voit le livreur avancer sur la carte (lecture dans Redis).
4. Livreur mets a jours status de livraison. Le client note le restaurant : son score est mis à jour dans MongoDB.

## Distribution et réplication
...

## Mise en œuvre
... (metre une UML etc)


MongoDB :
```mermaid
classDiagram
    class Restaurant {
        <<Collection>>
        +ObjectId _id
        +String name
        +String gradeG
        +Adresse adresse
        +Menu[] menu
    }

    class Adresse {
        <<Embedded>>
        +String rue
        +String code_postal
        +String ville
    }

    class Menu {
        <<Embedded>>
        +ObjectId id
        +String name
        +Float prix
        +String recette
    }

    Restaurant *-- "1" Adresse : possède
    Restaurant *-- "0..*" Menu : propose
```



Neo4j:
(intersection) -[Route]-> (intersection)

intersection {
    id
    latitude
    longitude
    osmid
}

Route {
    id
    length
    name
}

Cassandra {
    id
    idCommande
    idUser {
        longitude
        altitude
        name
    }
    temps
    statut 
}

Redis -> promo (a voire)

--








# les membres:
- Amine
- Claver
- Rodanim
- Romain
- Simoni

# TODO (✅ | ...)
- creation de BDD ``MongoDB``
- creation de BDD ``Cassandra``
- creation de BDD ``Redis``
- creation de BDD ``Neo4j``
- API (par bdd ou 1 pour tout les bdd)
- Application
