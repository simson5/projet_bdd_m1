// =====================================================================
// Exemple : 3 restaurants a Tours + les requetes de l'application
//   docker compose exec mongo mongosh --quiet livraison --file /scripts/exemple.js
// (charger schema.js avant)
// =====================================================================

db = db.getSiblingDB("livraison");

function titre(t) { print("\n=== " + t + " ==="); }

const CHEZ_PAUL = ObjectId("665f1c2e9b1e8a3d4c5b6a71");
const SUSHI_LOIRE = ObjectId("665f1c2e9b1e8a3d4c5b6a72");
const NAPOLI = ObjectId("665f1c2e9b1e8a3d4c5b6a73");
const BURGER = ObjectId("665f1c2e9b1e8a3d4c5b6b01");
const FRITES = ObjectId("665f1c2e9b1e8a3d4c5b6b02");
const TIRAMISU = ObjectId("665f1c2e9b1e8a3d4c5b6b03");

const noteVide = { moyenne: 0, somme: 0, nb_avis: 0 };

// ---------------------------------------------------------------------
titre("Insertion des restaurants");
// ---------------------------------------------------------------------
db.restaurants.insertMany([
  {
    _id: CHEZ_PAUL,
    nom: "Chez Paul",
    types_cuisine: ["burger", "americain"],
    adresse: {
      rue: "Place Plumereau", code_postal: "37000", ville: "Tours",
      position: { type: "Point", coordinates: [0.6829, 47.3955] }, // [lon, lat]
    },
    ouvert: true,
    note: noteVide,
    menu: [
      { _id: BURGER, nom: "Burger", description: "Boeuf, cheddar, oignons", prix: Decimal128("12.50"),
        categorie: "plat", disponible: true },
      { _id: FRITES, nom: "Frites maison", prix: Decimal128("3.00"),
        categorie: "plat", disponible: true },
      { _id: TIRAMISU, nom: "Tiramisu", prix: Decimal128("5.50"),
        categorie: "dessert", disponible: true },
    ],
  },
  {
    _id: SUSHI_LOIRE,
    nom: "Sushi Loire",
    types_cuisine: ["japonais", "sushi"],
    adresse: {
      rue: "Place du General Leclerc", code_postal: "37000", ville: "Tours",
      position: { type: "Point", coordinates: [0.6934, 47.3897] },
    },
    ouvert: true,
    note: { moyenne: 4.5, somme: 18, nb_avis: 4 },
    menu: [
      { _id: ObjectId(), nom: "Plateau 18 pieces", prix: Decimal128("19.90"),
        categorie: "plat", disponible: true },
      { _id: ObjectId(), nom: "Mochi", prix: Decimal128("4.00"),
        categorie: "dessert", disponible: true },
    ],
  },
  {
    _id: NAPOLI,
    nom: "Pizzeria Napoli",
    types_cuisine: ["italien", "pizza"],
    adresse: {
      rue: "Avenue de Grammont", code_postal: "37000", ville: "Tours",
      position: { type: "Point", coordinates: [0.6880, 47.3825] },
    },
    ouvert: false, // fermeture exceptionnelle
    note: { moyenne: 4, somme: 12, nb_avis: 3 },
    menu: [
      { _id: ObjectId(), nom: "Pizza margherita", prix: Decimal128("10.00"),
        categorie: "plat", disponible: true },
    ],
  },
]);
print(db.restaurants.countDocuments(), "restaurants");

// ---------------------------------------------------------------------
titre("R1 : restaurants ouverts a Tours, mieux notes d'abord");
// ---------------------------------------------------------------------
db.restaurants
  .find({ "adresse.ville": "Tours", ouvert: true }, { _id: 0, nom: 1, "note.moyenne": 1 })
  .sort({ "note.moyenne": -1 })
  .forEach((r) => print(" ", r.nom, "-", r.note.moyenne, "/5"));

// ---------------------------------------------------------------------
titre("R2 : restaurants ouverts a moins de 1,5 km du client (10 rue Nationale)");
// ---------------------------------------------------------------------
db.restaurants
  .aggregate([
    { $geoNear: {
        near: { type: "Point", coordinates: [0.6848, 47.3941] },
        distanceField: "distance_m",
        maxDistance: 1500,
        query: { ouvert: true },
    } },
    { $project: { _id: 0, nom: 1, distance_m: { $round: ["$distance_m", 0] } } },
  ])
  .forEach((r) => print(" ", r.nom, "-", r.distance_m, "m"));

// ---------------------------------------------------------------------
titre("R3 : recherche plein texte \"pizza\"");
// ---------------------------------------------------------------------
db.restaurants
  .find({ $text: { $search: "pizza" } }, { _id: 0, nom: 1, ouvert: 1, score: { $meta: "textScore" } })
  .sort({ score: { $meta: "textScore" } })
  .forEach((r) => print(" ", r.nom, r.ouvert ? "" : "(ferme)"));

// ---------------------------------------------------------------------
titre("R4 : l'admin met le tiramisu en rupture de stock");
// ---------------------------------------------------------------------
const maj = db.restaurants.updateOne(
  { _id: CHEZ_PAUL, "menu._id": TIRAMISU },
  { $set: { "menu.$.disponible": false } }
);
print("  modifie :", maj.modifiedCount);

// ---------------------------------------------------------------------
titre("R5 : menu de Chez Paul, plats disponibles seulement");
// ---------------------------------------------------------------------
db.restaurants
  .aggregate([
    { $match: { _id: CHEZ_PAUL } },
    { $project: {
        _id: 0, nom: 1,
        menu: { $filter: { input: "$menu", as: "p", cond: "$$p.disponible" } },
    } },
  ])
  .forEach((r) => r.menu.forEach((p) => print(" ", p.nom, "-", p.prix.toString(), "EUR")));

// ---------------------------------------------------------------------
titre("R6 : le client note sa commande (avis + note du restaurant)");
// ---------------------------------------------------------------------
function noter(idRestaurant, idClient, idCommande, note, commentaire) {
  db.avis.insertOne({
    id_restaurant: idRestaurant, id_client: idClient, id_commande: idCommande,
    note: NumberInt(note), commentaire, date: new Date(),
  });
  // Mise a jour atomique en une requete (pipeline) : pas de lecture puis ecriture
  db.restaurants.updateOne({ _id: idRestaurant }, [
    { $set: {
        "note.somme": { $add: ["$note.somme", note] },
        "note.nb_avis": { $add: ["$note.nb_avis", 1] },
        "note.moyenne": { $round: [
          { $divide: [{ $add: ["$note.somme", note] }, { $add: ["$note.nb_avis", 1] }] }, 2] },
    } },
  ]);
}
noter(CHEZ_PAUL, "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa", "11111111-1111-1111-1111-111111111111", 4, "Tres bon burger");
noter(CHEZ_PAUL, "cccccccc-cccc-cccc-cccc-cccccccccccc", "22222222-2222-2222-2222-222222222222", 5, "Parfait");
printjson(db.restaurants.findOne({ _id: CHEZ_PAUL }, { _id: 0, note: 1 }).note);

// ---------------------------------------------------------------------
titre("R7 : derniers avis de Chez Paul");
// ---------------------------------------------------------------------
db.avis
  .find({ id_restaurant: CHEZ_PAUL }, { _id: 0, note: 1, commentaire: 1 })
  .sort({ date: -1 })
  .limit(10)
  .forEach((a) => print(" ", a.note, "/5 -", a.commentaire));

// ---------------------------------------------------------------------
titre("Controles : ce que la base refuse");
// ---------------------------------------------------------------------
try {
  noter(CHEZ_PAUL, "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa", "11111111-1111-1111-1111-111111111111", 1, "2e avis");
} catch (e) {
  print("  2e avis sur la meme commande ->", e.code === 11000 ? "refuse : cle en double (11000)" : "refuse : validation $jsonSchema (121)");
}
try {
  db.restaurants.insertOne({ nom: "Sans adresse", ouvert: true, note: noteVide, menu: [] });
} catch (e) {
  print("  restaurant sans adresse      ->", e.code === 11000 ? "refuse : cle en double (11000)" : "refuse : validation $jsonSchema (121)");
}
try {
  db.avis.insertOne({ id_restaurant: CHEZ_PAUL, id_client: "x", id_commande: "y", note: NumberInt(7), date: new Date() });
} catch (e) {
  print("  note de 7/5                  ->", e.code === 11000 ? "refuse : cle en double (11000)" : "refuse : validation $jsonSchema (121)");
}
printjson(db.restaurants.findOne({ _id: CHEZ_PAUL }, { _id: 0, note: 1 }).note);
