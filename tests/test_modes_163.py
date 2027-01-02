"""1.63 : trois modes par édition ; ce qui n'est pas fait est annoncé « en cours », jamais proposé."""
from pathlib import Path

from app import habillages
from tests.conftest import connecter

IMAGES = Path(__file__).parent.parent / "frontend/public/modes"


def test_chaque_edition_a_ses_trois_modes(client):
    connecter(client)
    r = client.get("/api/habillages").json()
    ids, lieux = {h["id"] for h in r["habillages"]}, r["lieux"]
    autres = [x for x in lieux if x.get("concours")]          # 1.85 : Eurovision Asia, Junior, Intervision
    editions = [x for x in lieux if x["annee"] and not x.get("concours")]
    assert [x["annee"] for x in editions] == list(range(2027, 2009, -1))
    assert all(len(x[m]) == 1 for x in editions for m in habillages.MODES)
    assert all(x["graphique"][0]["habillage"] == x["id"] for x in editions)
    prets = [v["habillage"] for x in lieux for m in habillages.MODES for v in x[m] if v["habillage"]]
    assert len(prets) == len(set(prets)) and set(prets) <= ids
    assert {h["id"] for h in r["habillages"] if h["groupe"] == "editions"} == set(prets)      # aucun habillage fait n'est oublié
    # chaque case annoncée a son nom, sa phrase et son image ; et aucune image ne traîne
    cases = [v for x in lieux for m in ("volume", "photo") for v in x[m]] + [v for x in autres for v in x["graphique"]]
    assert all(x["concours"] in ("asia", "junior", "intervision") for x in autres) and len(autres) == 11
    assert all(x["graphique"][0]["nom"] for x in editions)
    assert all(v["nom"] and v["resume"] for v in cases)
    assert {f.stem for f in IMAGES.glob("*.webp")} == {v["image"] for v in cases}


def test_un_habillage_annonce_trop_tot_reste_en_cours(monkeypatch):
    monkeypatch.setattr(habillages, "LIEUX", [{"id": "x", "ville": "X", "annee": 2030, "graphique": [], "volume": [], "photo": [{"nom": "a", "resume": "b", "image": "c", "habillage": "pas-la"}]}])
    assert habillages.lieux()[0]["photo"][0]["habillage"] is None
