"""
    en gros l'idée est de se faciliter la tache voilà
    On prépare les requêtes une seule fois et on convertit aussi les UDT qui sont des namedtuple en dict 
    Voila voila
"""

_prepares = {}


def preparer(session, cql):
    # Ceci est pour préparer une requête une seule fois et l'utiliser après au lieu d'une fois par appel.
    if cql not in _prepares:
        _prepares[cql] = session.prepare(cql)
    return _prepares[cql]


def en_dict(v):
    """Ligne Cassandra -> dict. Les types UDT lus (adresse, position, ligne_commande)
    sont des namedtuple : on les convertit aussi, récursivement."""
    # en gros conversion en dictionnaire de tout ce qui est namedtuple
    if hasattr(v, "_asdict"):
        return {k: en_dict(x) for k, x in v._asdict().items()}
    if isinstance(v, (list, tuple)):
        return [en_dict(x) for x in v]
    return v