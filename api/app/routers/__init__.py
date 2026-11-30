from fastapi import HTTPException


def a_implementer() -> HTTPException:
    """Reponse 501 des routes pas encore codees (a retirer au fur et a mesure)."""
    return HTTPException(status_code=501, detail="Route pas encore implementee")
