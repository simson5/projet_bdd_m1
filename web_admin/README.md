# web_admin : interface d'administration (React + Vite)

Même stack que `web_client` (React 19, react-router-dom, lucide-react).

## Lancer

Prérequis : les bases et l'API tournent (`docker compose up -d` à la racine, voir `TUTO.md`).

```
cd web_admin
npm install        (la première fois)
npm run dev        -> http://localhost:5174
```

Les appels `/api/...` sont redirigés par Vite vers l'API (`http://localhost:8000`) :
pas besoin de CORS. Autre adresse d'API : `API_URL=http://... npm run dev`.

## Fonctions

| Écran | Ce que fait l'admin | Routes de l'API | Bases |
|---|---|---|---|
| Restaurants | liste (ouverts **et** fermés), recherche par nom, filtre, ouvrir / fermer, supprimer | `GET /admin/restaurants`, `PATCH /restaurants/{id}`, `DELETE /admin/restaurants/{id}` | Mongo, Neo4j |
| Ajouter / modifier | nom, cuisines, adresse ; « Trouver la position » géocode l'adresse (Base Adresse Nationale) | `POST` / `PUT /admin/restaurants`, `GET /admin/geocodage` | Mongo + Neo4j (intersection la plus proche) |
| Fiche : menu | ajouter, modifier, retirer un plat, rupture de stock | `POST` / `PUT` / `DELETE /admin/restaurants/{id}/plats`, `PATCH /restaurants/{id}/plats/{id}` | Mongo |
| Liste : livreurs | voir la flotte (disponibles / en livraison), rafraîchi toutes les 5 s | `GET /admin/livreurs` | Neo4j |
| Fiche : avis | derniers avis | `GET /restaurants/{id}/avis` | Mongo |

Les routes admin sont dans `api/app/routers/admin.py` (documentées dans Swagger, section *Administration*).

Règles :
- supprimer un restaurant supprime sa fiche et ses avis (Mongo) et son nœud (Neo4j) ;
  l'historique des commandes reste dans Cassandra ;
- les livreurs ne sont pas rattachés à un restaurant : une flotte commune (`NB_LIVREURS`, 10 par défaut)
  est créée au démarrage de l'API et chaque commande prend un livreur disponible au hasard
  (`POST /commandes` répond 503 si toute la flotte est occupée).
