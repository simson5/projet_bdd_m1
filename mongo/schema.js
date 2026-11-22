// =====================================================================
// Modele MongoDB : catalogue des restaurants, menus et avis
// =====================================================================
// Collections :
//   restaurants  fiche + adresse + menu INTEGRE (le menu est petit et
//                toujours lu avec le restaurant : 1 seule lecture)
//   avis         1 document par avis client (nombre illimite : on ne
//                l'integre pas, un document MongoDB est limite a 16 Mo)
//
// Liens avec les autres bases :
//   restaurants._id (hex)        -> Cassandra commandes.id_restaurant
//   restaurants.menu._id (hex)   -> Cassandra ligne_commande.id_plat
//   adresse.position [lon, lat]  -> Neo4j trouver_livreur(lat, lon)
//   avis.id_commande             -> Cassandra commandes.id_commande
//
// Chargement (recree les collections, efface les donnees) :
//   docker compose exec mongo mongosh --quiet livraison --file /scripts/schema.js
// =====================================================================

db = db.getSiblingDB("livraison");

db.restaurants.drop();
db.avis.drop();

// ---------------------------------------------------------------------
// restaurants
// ---------------------------------------------------------------------
db.createCollection("restaurants", {
  validator: {
    $jsonSchema: {
      bsonType: "object",
      required: ["nom", "adresse", "ouvert", "note", "menu"],
      properties: {
        nom: { bsonType: "string" },
        types_cuisine: { bsonType: "array", items: { bsonType: "string" } },
        adresse: {
          bsonType: "object",
          required: ["rue", "code_postal", "ville", "position"],
          properties: {
            rue: { bsonType: "string" },
            code_postal: { bsonType: "string", pattern: "^[0-9]{5}$" },
            ville: { bsonType: "string" },
            // GeoJSON : coordinates = [longitude, latitude] (dans cet ordre)
            position: {
              bsonType: "object",
              required: ["type", "coordinates"],
              properties: {
                type: { enum: ["Point"] },
                coordinates: {
                  bsonType: "array",
                  minItems: 2,
                  maxItems: 2,
                  items: { bsonType: "number" },  // int ou double
                },
              },
            },
          },
        },
        // Interrupteur de l'admin / du restaurateur (pause, fermeture exceptionnelle)
        ouvert: { bsonType: "bool" },
        // somme et nombre gardes pour recalculer la moyenne sans erreur d'arrondi
        note: {
          bsonType: "object",
          required: ["moyenne", "somme", "nb_avis"],
          properties: {
            moyenne: { bsonType: "number", minimum: 0, maximum: 5 },
            somme: { bsonType: "int", minimum: 0 },
            nb_avis: { bsonType: "int", minimum: 0 },
          },
        },
        menu: {
          bsonType: "array",
          items: {
            bsonType: "object",
            required: ["_id", "nom", "prix", "categorie", "disponible"],
            properties: {
              _id: { bsonType: "objectId" },
              nom: { bsonType: "string" },
              description: { bsonType: "string" },
              prix: { bsonType: "decimal", minimum: 0 },  // Decimal128 : pas d'erreur d'arrondi
              categorie: { enum: ["entree", "plat", "dessert", "boisson"] },
              disponible: { bsonType: "bool" },  // rupture de stock
            },
          },
        },
      },
    },
  },
});

// Restaurants autour du client ($near / $geoNear)
db.restaurants.createIndex({ "adresse.position": "2dsphere" });
// Liste par ville, meilleurs d'abord
db.restaurants.createIndex({ "adresse.ville": 1, "note.moyenne": -1 });
// Recherche plein texte : "pizza", "sushi", nom du restaurant ou d'un plat
db.restaurants.createIndex(
  { nom: "text", types_cuisine: "text", "menu.nom": "text" },
  { default_language: "french" }
);

// ---------------------------------------------------------------------
// avis
// ---------------------------------------------------------------------
db.createCollection("avis", {
  validator: {
    $jsonSchema: {
      bsonType: "object",
      required: ["id_restaurant", "id_client", "id_commande", "note", "date"],
      properties: {
        id_restaurant: { bsonType: "objectId" },
        id_client: { bsonType: "string" },   // UUID Cassandra
        id_commande: { bsonType: "string" }, // UUID Cassandra
        note: { bsonType: "int", minimum: 1, maximum: 5 },
        commentaire: { bsonType: "string", maxLength: 1000 },
        date: { bsonType: "date" },
      },
    },
  },
});

// Derniers avis d'un restaurant
db.avis.createIndex({ id_restaurant: 1, date: -1 });
// 1 seul avis par commande
db.avis.createIndex({ id_commande: 1 }, { unique: true });

print("schema livraison cree :", db.getCollectionNames().join(", "));
