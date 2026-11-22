-- =====================================================================
-- Modele Cassandra : historique des commandes, statuts et positions GPS
-- =====================================================================
-- En Cassandra on part des requetes, pas des entites : une table par
-- facon de lire les donnees. Les donnees sont donc dupliquees entre
-- tables (ecrire est peu couteux, lire doit taper une seule partition).
--
-- Requetes couvertes :
--   Q1  detail d'une commande                       -> commandes
--   Q2  historique des commandes d'un client        -> commandes_par_client
--   Q3  suivi des statuts d'une commande            -> statuts_par_commande
--   Q4  trajet GPS d'une livraison (litiges)        -> positions_par_commande
--   Q4b derniere position (suivi par le client)     -> positions_par_commande
--   Q5  positions d'un livreur sur une journee      -> positions_par_livreur
--       (detection de fraude)
--
-- Chargement :
--   docker compose exec -T cassandra cqlsh < cassandra/schema.cql
-- =====================================================================

-- 1 seul noeud dans docker-compose -> facteur de replication 1.
-- En production : NetworkTopologyStrategy, par ex. {'dc1': 3}.
CREATE KEYSPACE IF NOT EXISTS livraison
  WITH replication = {'class': 'SimpleStrategy', 'replication_factor': 1};

USE livraison;

-- ---------------------------------------------------------------------
-- Types (UDT)
-- ---------------------------------------------------------------------
CREATE TYPE IF NOT EXISTS position (
  latitude  double,
  longitude double
);

CREATE TYPE IF NOT EXISTS adresse (
  rue         text,
  code_postal text,
  ville       text,
  position    frozen<position>
);

-- Copie du plat au moment de la commande : si le menu change dans
-- MongoDB, l'historique garde le nom et le prix payes.
CREATE TYPE IF NOT EXISTS ligne_commande (
  id_plat       text,     -- id du plat dans MongoDB
  nom           text,
  prix_unitaire decimal,
  quantite      int
);

-- ---------------------------------------------------------------------
-- Q1 : detail d'une commande
--   SELECT * FROM commandes WHERE id_commande = ?;
-- `statut` = statut courant, mis a jour a chaque changement (upsert).
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS commandes (
  id_commande       uuid PRIMARY KEY,
  date_commande     timestamp,
  id_client         uuid,
  id_restaurant     text,                 -- ObjectId MongoDB
  nom_restaurant    text,
  id_livreur        uuid,
  adresse_livraison frozen<adresse>,
  plats             list<frozen<ligne_commande>>,
  prix_total        decimal,
  statut            text
);

-- ---------------------------------------------------------------------
-- Q2 : historique d'un client, plus recentes d'abord
--   SELECT * FROM commandes_par_client WHERE id_client = ? LIMIT 20;
-- id_commande en clustering : deux commandes a la meme milliseconde
-- ne s'ecrasent pas.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS commandes_par_client (
  id_client      uuid,
  date_commande  timestamp,
  id_commande    uuid,
  nom_restaurant text,
  prix_total     decimal,
  PRIMARY KEY ((id_client), date_commande, id_commande)
) WITH CLUSTERING ORDER BY (date_commande DESC, id_commande ASC);

-- ---------------------------------------------------------------------
-- Q3 : chronologie des statuts d'une commande
--   SELECT * FROM statuts_par_commande WHERE id_commande = ?;
-- Statuts : CREEE, ACCEPTEE, EN_PREPARATION, DEPART, ARRIVE, ANNULEE
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS statuts_par_commande (
  id_commande uuid,
  temps       timestamp,
  statut      text,
  id_livreur  uuid,
  position    frozen<position>,          -- ou etait le livreur
  PRIMARY KEY ((id_commande), temps)
) WITH CLUSTERING ORDER BY (temps ASC);

-- ---------------------------------------------------------------------
-- Q4 : trajet GPS complet d'une livraison (reglement des litiges)
--   SELECT * FROM positions_par_commande WHERE id_commande = ?;
-- Q4b : suivi en direct par le client (a relire toutes les 2-3 s)
--   SELECT temps, latitude, longitude FROM positions_par_commande
--   WHERE id_commande = ? ORDER BY temps DESC LIMIT 1;
-- 1 point / seconde, ~30 min -> ~1 800 lignes par partition : OK.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS positions_par_commande (
  id_commande uuid,
  temps       timestamp,
  id_livreur  uuid,
  latitude    double,
  longitude   double,
  PRIMARY KEY ((id_commande), temps)
) WITH CLUSTERING ORDER BY (temps ASC);

-- ---------------------------------------------------------------------
-- Q5 : positions d'un livreur sur une journee (detection de fraude)
--   SELECT * FROM positions_par_livreur
--   WHERE id_livreur = ? AND jour = '2026-11-22';
-- Partition (livreur, jour) : sans `jour` la partition grossirait sans
-- fin (86 400 points par jour max).
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS positions_par_livreur (
  id_livreur  uuid,
  jour        date,
  temps       timestamp,
  id_commande uuid,
  latitude    double,
  longitude   double,
  PRIMARY KEY ((id_livreur, jour), temps)
) WITH CLUSTERING ORDER BY (temps DESC);
