"""1.34.1 : dire en clair pourquoi l'IA du PC (Ollama) ne répond pas (même logique que Gazette : toute panne de réseau,
c'est le PC injoignable ; une réponse d'Ollama, c'est que le PC est là). Le détail technique reste entre parenthèses."""
from __future__ import annotations

import httpx

INJOIGNABLE = "PC injoignable : éteint, en veille ou hors du réseau"
TROP_LONG = "Délai dépassé : le PC n'a pas répondu à temps"
INATTENDU = "Réponse inattendue de l'IA du PC"


# le nom du modèle réglé n'est pas écrit sur la fiche (aucune valeur de la stack dans une réponse)
MODELE_ABSENT = "PC joignable, mais le modèle réglé (DOUZE_POINTS_OLLAMA_MODELE) n'y est pas (ollama pull sur le PC)"


def phrase(exc: BaseException) -> str:
    # délai de connexion dépassé : le PC dort ou est éteint ; délai dépassé une fois relié : « Délai dépassé »
    if isinstance(exc, httpx.HTTPStatusError):
        base, detail = INATTENDU, f"code {exc.response.status_code}"
    elif isinstance(exc, httpx.TimeoutException) and not isinstance(exc, httpx.ConnectTimeout):
        base, detail = TROP_LONG, str(exc)
    elif isinstance(exc, (httpx.TransportError, httpx.InvalidURL, OSError)):
        base, detail = INJOIGNABLE, str(exc)
    else:
        base, detail = INATTENDU, type(exc).__name__
    detail = (detail.strip().splitlines() or [""])[0][:60]
    return f"{base} ({detail or type(exc).__name__})"
