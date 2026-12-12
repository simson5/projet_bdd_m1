"""Simulation d'une livraison (on n'a pas d'application livreur).

Lancee par POST /commandes, dans un thread : le livreur suit l'itineraire calcule par
Neo4j et on ecrit exactement ce qu'ecrirait une vraie appli livreur :
- les statuts : CREEE -> ACCEPTEE -> EN_PREPARATION -> DEPART -> ARRIVE (Cassandra) ;
- un point GPS par seconde pendant le trajet (Cassandra, `positions_par_commande`
  et `positions_par_livreur`) ;
- a l'arrivee, le livreur redevient `disponible` (Neo4j).
Le client suit la commande avec Q1 (statut), Q3 (statuts), Q4b (derniere position).

Si quelqu'un passe la commande en ARRIVE ou ANNULEE a la main (Swagger), la simulation s'arrete.
Desactivable avec SIMULATION=0 (on fait alors avancer la commande a la main).
"""

import logging
import threading
import time

from . import config, neo4j_livreurs, suivi
from .itineraire import distance_m

log = logging.getLogger("simulation")
FINIS = ("ARRIVE", "ANNULEE")


def _position_sur_trace(trace, cumul, d):
    """Point a `d` metres du depart le long de la trace (interpolation lineaire)."""
    for i in range(1, len(trace)):
        if cumul[i] >= d:
            seg = cumul[i] - cumul[i - 1]
            f = (d - cumul[i - 1]) / seg if seg else 1.0
            (la1, lo1), (la2, lo2) = trace[i - 1], trace[i]
            return la1 + f * (la2 - la1), lo1 + f * (lo2 - lo1)
    return trace[-1]


def _livrer(cassandra, neo4j, id_commande, id_livreur, itineraire):
    trace = [(p["latitude"], p["longitude"]) for p in itineraire["points"]]
    cumul = [0.0]
    for a, b in zip(trace, trace[1:]):
        cumul.append(cumul[-1] + distance_m(*a, *b))
    longueur = cumul[-1]

    def arretee_a_la_main():
        # ARRIVE / ANNULEE via POST /commandes/{id}/statuts : la route a deja libere le livreur
        return suivi.statut_actuel(cassandra, id_commande) in FINIS

    try:
        time.sleep(2)
        if arretee_a_la_main():
            return
        suivi.ajouter_statut(cassandra, id_commande, "ACCEPTEE", id_livreur)
        time.sleep(1)
        suivi.ajouter_statut(cassandra, id_commande, "EN_PREPARATION", id_livreur)
        time.sleep(config.SIMULATION_PREPARATION_S)
        if arretee_a_la_main():
            return
        suivi.ajouter_statut(cassandra, id_commande, "DEPART", id_livreur, trace[0])

        parcouru, t = 0.0, 0
        while parcouru < longueur:
            t += 1
            parcouru = min(longueur, t * config.SIMULATION_VITESSE_MS)
            lat, lon = _position_sur_trace(trace, cumul, parcouru)
            suivi.ecrire_position(cassandra, id_livreur, lat, lon, id_commande)
            if t % 5 == 0 and arretee_a_la_main():
                return
            time.sleep(1)

        if arretee_a_la_main():
            return
        neo4j_livreurs.liberer_livreur(neo4j, str(id_livreur))  # avant ARRIVE : jamais "livree" avec un livreur occupe
        suivi.ajouter_statut(cassandra, id_commande, "ARRIVE", id_livreur, trace[-1])
    except Exception:
        log.exception("simulation de la commande %s interrompue", id_commande)
        neo4j_livreurs.liberer_livreur(neo4j, str(id_livreur))


def lancer(cassandra, neo4j, id_commande, id_livreur, itineraire):
    if not config.SIMULATION:
        return
    threading.Thread(
        target=_livrer, args=(cassandra, neo4j, id_commande, id_livreur, itineraire),
        name=f"livraison-{id_commande}", daemon=True,
    ).start()
