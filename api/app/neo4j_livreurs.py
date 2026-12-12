"""Livreurs dans Neo4j : (:Livreur {id, statut}).

Decision d'equipe : les livreurs ne sont PAS rattaches a un restaurant.
Une flotte commune de NB_LIVREURS livreurs est creee au demarrage de l'API ;
a chaque commande on prend un livreur `disponible` au hasard, qui passe
`en_livraison`, puis redevient `disponible` a l'arrivee (ou a l'annulation).

`id` : UUID en texte, le meme que `id_livreur` dans Cassandra (positions GPS).
"""

from uuid import uuid4

# UUID en texte : ecarte d'anciens noeuds de demo (notebook) qui n'en ont pas
UUID_REGEX = "^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"


def initialiser_flotte(driver, nb_livreurs):
    """Au demarrage : complete la flotte jusqu'a `nb_livreurs` et remet tout le monde
    `disponible` (les livraisons simulees en cours sont perdues quand l'API redemarre)."""
    with driver.session() as session:
        try:
            session.run("CREATE CONSTRAINT livreur_id IF NOT EXISTS FOR (l:Livreur) REQUIRE l.id IS UNIQUE").consume()
        except Exception:
            pass  # contrainte deja creee sous un autre nom (notebook) : pas grave
        existants = session.run(
            "MATCH (l:Livreur) WHERE l.id =~ $re SET l.statut = 'disponible' RETURN count(l) AS n",
            re=UUID_REGEX,
        ).single()["n"]
        nouveaux = [str(uuid4()) for _ in range(max(0, nb_livreurs - existants))]
        if nouveaux:
            session.run(
                "UNWIND $ids AS id CREATE (:Livreur {id: id, statut: 'disponible'})", ids=nouveaux
            )
    return existants + len(nouveaux)


def maj_livreur(driver, id_livreur, statut="disponible"):
    """Cree le livreur ou change son statut."""
    with driver.session() as session:
        session.run("MERGE (l:Livreur {id: $id}) SET l.statut = $statut", id=id_livreur, statut=statut)


def reserver_livreur(driver):
    """Prend un livreur `disponible` au hasard et le passe `en_livraison`, en une requete.
    Retourne son id, ou None si toute la flotte est occupee."""
    with driver.session() as session:
        rec = session.run(
            "MATCH (l:Livreur {statut: 'disponible'}) WHERE l.id =~ $re "
            "WITH l ORDER BY rand() LIMIT 1 "
            "SET l.statut = 'en_livraison' RETURN l.id AS id",
            re=UUID_REGEX,
        ).single()
    return rec["id"] if rec else None


def liberer_livreur(driver, id_livreur):
    with driver.session() as session:
        session.run("MATCH (l:Livreur {id: $id}) SET l.statut = 'disponible'", id=id_livreur)


def flotte(driver):
    """Tous les livreurs (pour l'admin)."""
    with driver.session() as session:
        return session.run(
            "MATCH (l:Livreur) WHERE l.id =~ $re RETURN l.id AS id, l.statut AS statut ORDER BY l.statut, l.id",
            re=UUID_REGEX,
        ).data()
