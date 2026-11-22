-- =====================================================================
-- Exemple : une commande de bout en bout + les 5 requetes
--   docker compose exec cassandra cqlsh -f /scripts/exemple.cql
-- (charger schema.cql avant)
-- =====================================================================
USE livraison;

-- 1. Le client valide : la commande est ecrite dans les 2 tables d'un
--    coup (BATCH logged = toutes les ecritures passent ou aucune).
BEGIN BATCH
  INSERT INTO commandes (id_commande, date_commande, id_client, id_restaurant,
                         nom_restaurant, adresse_livraison, plats, prix_total, statut)
  VALUES (11111111-1111-1111-1111-111111111111, '2026-11-22 12:00:00+0000',
          aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa, '665f1c2e9b1e8a3d4c5b6a71', 'Chez Paul',
          {rue: '10 rue Nationale', code_postal: '37000', ville: 'Tours',
           position: {latitude: 47.3941, longitude: 0.6848}},
          [{id_plat: '665f1c2e9b1e8a3d4c5b6b01', nom: 'Burger', prix_unitaire: 12.50, quantite: 2},
           {id_plat: '665f1c2e9b1e8a3d4c5b6b02', nom: 'Frites maison', prix_unitaire: 3.00, quantite: 1}],
          28.00, 'CREEE');
  INSERT INTO commandes_par_client (id_client, date_commande, id_commande, nom_restaurant, prix_total)
  VALUES (aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa, '2026-11-22 12:00:00+0000',
          11111111-1111-1111-1111-111111111111, 'Chez Paul', 28.00);
  INSERT INTO statuts_par_commande (id_commande, temps, statut)
  VALUES (11111111-1111-1111-1111-111111111111, '2026-11-22 12:00:00+0000', 'CREEE');
APPLY BATCH;

-- 2. Un livreur part : nouveau statut + statut courant mis a jour.
BEGIN BATCH
  UPDATE commandes SET statut = 'DEPART', id_livreur = bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb
  WHERE id_commande = 11111111-1111-1111-1111-111111111111;
  INSERT INTO statuts_par_commande (id_commande, temps, statut, id_livreur, position)
  VALUES (11111111-1111-1111-1111-111111111111, '2026-11-22 12:15:00+0000', 'DEPART',
          bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb, {latitude: 47.3900, longitude: 0.6890});
APPLY BATCH;

-- 3. Positions GPS archivees (chaque point va dans les 2 tables GPS).
BEGIN UNLOGGED BATCH
  INSERT INTO positions_par_commande (id_commande, temps, id_livreur, latitude, longitude)
  VALUES (11111111-1111-1111-1111-111111111111, '2026-11-22 12:15:01+0000', bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb, 47.3901, 0.6889);
  INSERT INTO positions_par_commande (id_commande, temps, id_livreur, latitude, longitude)
  VALUES (11111111-1111-1111-1111-111111111111, '2026-11-22 12:15:02+0000', bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb, 47.3903, 0.6887);
APPLY BATCH;
BEGIN UNLOGGED BATCH
  INSERT INTO positions_par_livreur (id_livreur, jour, temps, id_commande, latitude, longitude)
  VALUES (bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb, '2026-11-22', '2026-11-22 12:15:01+0000', 11111111-1111-1111-1111-111111111111, 47.3901, 0.6889);
  INSERT INTO positions_par_livreur (id_livreur, jour, temps, id_commande, latitude, longitude)
  VALUES (bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb, '2026-11-22', '2026-11-22 12:15:02+0000', 11111111-1111-1111-1111-111111111111, 47.3903, 0.6887);
APPLY BATCH;

-- 4. Livraison terminee.
BEGIN BATCH
  UPDATE commandes SET statut = 'ARRIVE' WHERE id_commande = 11111111-1111-1111-1111-111111111111;
  INSERT INTO statuts_par_commande (id_commande, temps, statut, id_livreur, position)
  VALUES (11111111-1111-1111-1111-111111111111, '2026-11-22 12:31:00+0000', 'ARRIVE',
          bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb, {latitude: 47.3941, longitude: 0.6848});
APPLY BATCH;

-- ---------------------------------------------------------------------
-- Les 5 requetes
-- ---------------------------------------------------------------------
-- Q1
SELECT id_commande, nom_restaurant, prix_total, statut FROM commandes
WHERE id_commande = 11111111-1111-1111-1111-111111111111;
-- Q2
SELECT * FROM commandes_par_client WHERE id_client = aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa LIMIT 20;
-- Q3
SELECT temps, statut FROM statuts_par_commande WHERE id_commande = 11111111-1111-1111-1111-111111111111;
-- Q4
SELECT temps, latitude, longitude FROM positions_par_commande WHERE id_commande = 11111111-1111-1111-1111-111111111111;
-- Q4b (suivi en direct : derniere position)
SELECT temps, latitude, longitude FROM positions_par_commande
WHERE id_commande = 11111111-1111-1111-1111-111111111111 ORDER BY temps DESC LIMIT 1;
-- Q5
SELECT temps, latitude, longitude FROM positions_par_livreur
WHERE id_livreur = bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb AND jour = '2026-11-22';
