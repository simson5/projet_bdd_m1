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
2. Il valide : ``MongoDB`` vérifie le restaurant et relit les prix, ``Neo4j`` prend un livreur disponible au hasard
   (flotte commune, pas rattachée à un restaurant), la commande est enregistrée dans ``Cassandra``.
3. ``Neo4j`` calcule l'itinéraire restaurant -> client : plus court chemin par les rues (Dijkstra, GDS).

### Pendant la livraison
On n'a pas d'application livreur : la livraison est **simulée** par l'API (`api/app/simulation.py`).
1. Statuts ``CREEE`` -> ``ACCEPTEE`` -> ``EN_PREPARATION`` -> ``DEPART`` -> ``ARRIVE``, archivés dans ``Cassandra``.
2. Pendant le trajet, le livreur suit l'itinéraire et sa position est écrite chaque seconde dans ``Cassandra``.
3. Le client voit le livreur avancer sur la carte et un compte à rebours (dernière position lue dans ``Cassandra``).
4. À l'arrivée, le livreur redevient disponible (``Neo4j``) et le client note le restaurant : son score est mis à jour dans ``MongoDB``.

## Distribution et réplication
...

## Mise en œuvre
... (metre une UML etc)

### Models :
#### MongoDB :
Base `livraison`. Schema (validation `$jsonSchema` + index) : [`mongo/schema.js`](mongo/schema.js), exemple de bout en bout : [`mongo/exemple.js`](mongo/exemple.js).

- `restaurants` : le **menu est integre** au restaurant (petit, toujours lu avec lui : une seule lecture).
- `avis` : **collection separee** (nombre d'avis illimite, un document MongoDB est limite a 16 Mo). La note du restaurant (`note.somme`, `note.nb_avis`, `note.moyenne`) est mise a jour a chaque avis, en une requete.

```mermaid
classDiagram
    class Restaurant {
        <<Collection restaurants>>
        +ObjectId _id
        +String nom
        +String[] types_cuisine
        +Adresse adresse
        +Boolean ouvert
        +Note note
        +Plat[] menu
    }
    class Adresse {
        <<Embedded>>
        +String rue
        +String code_postal
        +String ville
        +GeoJSON position
    }
    class Note {
        <<Embedded>>
        +Double moyenne
        +Int somme
        +Int nb_avis
    }
    class Plat {
        <<Embedded>>
        +ObjectId _id
        +String nom
        +String description
        +Decimal128 prix
        +String categorie
        +Boolean disponible
    }
    class Avis {
        <<Collection avis>>
        +ObjectId _id
        +ObjectId id_restaurant
        +String id_client
        +String id_commande
        +Int note
        +String commentaire
        +Date date
    }

    Restaurant *-- "1" Adresse
    Restaurant *-- "1" Note
    Restaurant *-- "0..*" Plat : menu
    Avis --> "1" Restaurant : id_restaurant
```

| Requete | Index |
|---|---|
| R1 restaurants ouverts d'une ville, mieux notes d'abord | `{adresse.ville: 1, note.moyenne: -1}` |
| R2 restaurants a moins de X km du client (`$geoNear`) | `2dsphere` sur `adresse.position` |
| R3 recherche plein texte ("pizza", nom de plat...) | `text` sur `nom`, `types_cuisine`, `menu.nom` |
| R4 rupture de stock d'un plat (`menu.$.disponible`) | `_id` | #
| R5 menu d'un restaurant, plats disponibles (`$filter`) | `_id` |
| R6 le client note sa commande (avis + note du restaurant) | `{id_commande: 1}` unique : 1 avis par commande | #
| R7 derniers avis d'un restaurant | `{id_restaurant: 1, date: -1}` | #

Liens avec les autres bases :
- `restaurants._id` -> Cassandra `commandes.id_restaurant` ; `menu._id` -> Cassandra `ligne_commande.id_plat`.
- `adresse.position` (GeoJSON `[longitude, latitude]`, attention a l'ordre) -> point de depart de l'itineraire Neo4j.
- `avis.id_client`, `avis.id_commande` -> UUID Cassandra. ?
- `restaurants._id` -> Neo4j `Restaurant.mongo_id` (copie par [`neo4j/restaurants.py`](neo4j/restaurants.py)).

#### Neo4j :
Notebook : [`reseau_routier_tours.ipynb`](reseau_routier_tours.ipynb) (import du réseau routier de Tours depuis OpenStreetMap, itinéraires, #recherche de livreurs#). # pas de livreur

```mermaid
flowchart LR
    L(["<b>Livreur</b>
    id : String
    statut : String"])
    I1(["<b>Intersection A</b>
    osmid : String
    latitude : Float
    longitude : Float"])
    I2(["<b>Intersection B</b>"])
    R(["<b>Restaurant</b>
    mongo_id : String
    nom : String
    position : Point"])

    R -- "<b>[PROCHE_DE]</b>" --> I2
    I1 -- "<b>[ROUTE]</b>
    name : String
    length : Float" --> I2
```
- `Intersection.osmid` : identifiant OpenStreetMap, unique (contrainte).
- `Livreur.id` : même identifiant que `id_livreur` dans Cassandra, unique (contrainte). `statut` : `disponible` ou `en_livraison`.
- Livreurs : une flotte commune (`NB_LIVREURS`, 10 par défaut) créée au démarrage de l'API, sans position ni restaurant ;
  une commande prend un livreur `disponible` au hasard (choix d'équipe : simple, pas de recherche par la route).
- Itinéraire : Dijkstra (GDS, pondéré par `ROUTE.length`) de l'intersection du restaurant à celle la plus proche du client.
- `Restaurant.mongo_id` : `_id` du restaurant dans MongoDB, unique (contrainte). MongoDB reste la source de vérité : Neo4j ne garde que la position et l'intersection la plus proche (`PROCHE_DE`), calculée à l'import (`script_demarage`) et à chaque ajout ou modification par l'admin. L'itinéraire part de cette intersection.

#### Cassandra :
Modele oriente requetes : une table par facon de lire les donnees (les donnees sont dupliquees entre tables).
Schema complet : [`cassandra/schema.cql`](cassandra/schema.cql), exemple de bout en bout : [`cassandra/exemple.cql`](cassandra/exemple.cql).

| Requete | Table | Cle de partition | Cle de clustering |
|---|---|---|---|
| Q1 detail d'une commande | `commandes` | `id_commande` | - |
| Q2 historique d'un client | `commandes_par_client` | `id_client` | `date_commande DESC, id_commande` |
| Q3 suivi des statuts | `statuts_par_commande` | `id_commande` | `temps ASC` |
| Q4 trajet GPS d'une livraison (litiges) | `positions_par_commande` | `id_commande` | `temps ASC` |
| Q4 bis derniere position du livreur (suivi par le client) | `positions_par_commande` + `ORDER BY temps DESC LIMIT 1` | `id_commande` | `temps ASC` |
| Q5 positions d'un livreur sur une journee (fraude) | `positions_par_livreur` | `(id_livreur, jour)` | `temps DESC` |

```mermaid
classDiagram
    class commandes {
        +UUID id_commande PK
        +Timestamp date_commande
        +UUID id_client
        +String id_restaurant
        +String nom_restaurant
        +UUID id_livreur
        +Adresse adresse_livraison
        +LigneCommande[] plats
        +Decimal prix_total
        +String statut
    }
    class commandes_par_client {
        +UUID id_client PK
        +Timestamp date_commande CK
        +UUID id_commande CK
        +String nom_restaurant
        +Decimal prix_total
    }
    class statuts_par_commande {
        +UUID id_commande PK
        +Timestamp temps CK
        +String statut
        +UUID id_livreur
        +Position position
    }
    class positions_par_commande {
        +UUID id_commande PK
        +Timestamp temps CK
        +UUID id_livreur
        +Double latitude
        +Double longitude
    }
    class positions_par_livreur {
        +UUID id_livreur PK
        +Date jour PK
        +Timestamp temps CK
        +UUID id_commande
        +Double latitude
        +Double longitude
    }
    class Adresse {
        <<UDT>>
        +String rue
        +String code_postal
        +String ville
        +Position position
    }
    class LigneCommande {
        <<UDT>>
        +String id_plat
        +String nom
        +Decimal prix_unitaire
        +Int quantite
    }
    class Position {
        <<UDT>>
        +Double latitude
        +Double longitude
    }
    commandes *-- Adresse
    commandes *-- LigneCommande
    Adresse *-- Position
    statuts_par_commande *-- Position
```
PK = cle de partition, CK = cle de clustering. Statuts : `CREEE`, `ACCEPTEE`, `EN_PREPARATION`, `DEPART`, `ARRIVE`, `ANNULEE`.

#### Redis -> promo (a voire)

--

### Architecture
```mermaid
flowchart TD
    Admin["👨‍💼 Admin"]
    Client["📱 Client"]
    API["⚙️ API Centrale (Orchestrateur)"]

    Mongo[("🍃 MongoDB\n(Catalogue & Disponibilités)")]
    Neo4j[("🕸️ Neo4j\n(Graphe des Routes)")]
    Cassandra[("👁️ Cassandra\n(Historique)")]

    %% Flux Admin
    Admin -- "Mise a jours d'un élément" --> API
    API -- "Mise a jours d'un élément" --> Mongo
    API -- "Mise a jours d'un élément" --> Neo4j

    %% Flux Client
    Client -- "Consulte les élément" --> API
    Mongo -- "Renvoie la catalogue" --> API

    %% Flux Commande
    Client -- "Passer un commande" --> API
    Neo4j -- "Renvoie temps de trajet" --> API
    API -- "Enregistre statut 'DEPART'/'ARRIVE'" --> Cassandra
```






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


# script de recup des donnes ( a deplacer a meileur endrois cette chapitre)
liens de wiki : 
```
https://wiki.openstreetmap.org/wiki/Overpass_API
```

on a utiliser plusieurs liens car des fois certains sont satouré
les liens de api utiliser :
1. og (256 restau)
```
https://overpass-api.de/api
```
2. dispo que en europe avec 4 appelle paralel limite par IP (maj de bdd tt les 03:15 UTC), queries up to 16 GB RAM. (259 restau)
```
https://ovp.dresel.systems/api
```
3. ... (256 restau)
```
https://maps.vk.com/osm/tools/overpass/api
```
4. a lepoque connu comme ``overpass.kumi.systems`` (x restau)
```
https://overpass.private.coffee/api
```

/!\ a utiliser avec /interpreter a la fin de lien si on veut outiliser sans lib osmnx
lib osmnx ajout tt seul /interpreter

## il faut penser a metre headers sinon api peut penser qu'on est un bot et bloquer acces
```
headers = {"User-Agent": "dropmeal/1.0"} 
```
ou
```
ox.settings.http_user_agent = "dropmeal/1.0"
```

lib gerer tout seul les querry il faut just passer en parametre ce qu'on cherche
sinon les querry ressemble a ca 
```
query = f"""
[out:json][timeout:15];
area["name"="Tours"]["admin_level"="8"]->.zone;
nwr["amenity"="restaurant"](area.zone);
out count;
"""
```
puis 
```
res = requests.post(
            url, data={"data": query}, headers=headers, timeout=35
        )
```
