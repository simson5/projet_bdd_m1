from pymongo import GEOSPHERE, MongoClient
from pymongo.errors import PyMongoError
import time

class MongoManager:
    def __init__(self, mongo_uri, mongo_db, tentatives=30):
        self.client = MongoClient(mongo_uri)

        # tester si mongo est bien lancé
        for i in range(1, tentatives + 1):
            try:
                self.client.admin.command("ping")
                break
            except PyMongoError:
                print(f"MongoDB pas prêt ({i}/{tentatives})...")
                time.sleep(2)
        else:
            raise RuntimeError(f"MongoDB injoignable ({mongo_uri})")

        self.db = self.client[mongo_db]
        self.restaurants = self.db.restaurants
        # les index pour rendre recherche plus rapide
        self.restaurants.create_index([("adresse.position", GEOSPHERE)])
        self.restaurants.create_index("intersection_osmid")
        self.restaurants.create_index([("adresse.ville", 1), ("note.moyenne", -1)])
        self.restaurants.create_index(
            [("nom", "text"), ("types_cuisine", "text"), ("menu.nom", "text")], default_language="french")
        # avis : derniers avis d'un restaurant, et un seul avis par commande
        self.db.avis.create_index([("id_restaurant", 1), ("date", -1)])
        self.db.avis.create_index("id_commande", unique=True)

    def restaurants_deja_importes(self):
        return self.db.restaurants.count_documents({}) > 0

    def nb_restaurants(self):
        return self.restaurants.count_documents({})

    def inserer_restaurants(self, docs):
        if docs:
            self.restaurants.insert_many(docs)
        #print(f"{len(docs)} restaurants ajoutés dans MongoDB.")

    def tous_les_restaurants(self):
        return list(self.restaurants.find({"intersection_osmid": {"$exists": True}}))

    def fermer(self):
        self.client.close()