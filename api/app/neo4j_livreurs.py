"""Neo4j Livreur {id, id_restaurant, statut})

    Pour info, la logique a été corrigée par rapport à la version initiale : 
    on ne fait plus de requêtes séparées pour réserver un livreur proche d'un restaurant et le passer en livraison
    ça facilite la gestion des cas de concurrence (ptit argument)
    Reste à voir si la logique est bonne  

"""


def maj_livreur(driver, id_livreur, id_restaurant, statut="disponible"):
    """Crée le livreur ou met à jour son restaurant et son statut."""
    with driver.session() as session:
        session.run(
            "MERGE (l:Livreur {id: $id}) SET l.id_restaurant = $resto, l.statut = $statut",
            id=id_livreur, resto=id_restaurant, statut=statut,
        )


def reserver_livreur(driver, id_restaurant):
    """Prend un livreur disponible de ce restaurant et le passe `en_livraison`
    (en une requête). Retourne son id, ou None s'il n'y en a aucun."""
    with driver.session() as session:
        rec = session.run(
            "MATCH (l:Livreur {id_restaurant: $resto, statut: 'disponible'}) "
            "WITH l LIMIT 1 SET l.statut = 'en_livraison' RETURN l.id AS id",
            resto=id_restaurant,
        ).single()
    return rec["id"] if rec else None


def liberer_livreur(driver, id_livreur):
    with driver.session() as session:
        session.run("MATCH (l:Livreur {id: $id}) SET l.statut = 'disponible'", id=id_livreur)