"""Aides de test pour le Journal commun (1.33.0) : relire toutes les lignes."""
from __future__ import annotations


def lignes(client, origine: str = "") -> list[dict]:
    """Toutes les lignes du Journal commun (GET /api/journal, toutes les pages), la plus récente d'abord."""
    res, page = [], 1
    while True:
        r = client.get("/api/journal", params={"page": page, **({"origine": origine} if origine else {})}).json()
        res += r["lignes"]
        if page >= r["pages"]:
            return res
        page += 1


def phrases(client, origine: str = "") -> list[str]:
    return [x["phrase"] for x in lignes(client, origine)]
