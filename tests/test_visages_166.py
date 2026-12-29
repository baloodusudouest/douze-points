"""1.66 (remarque du propriétaire du 29/12/2026) : dans le cœur, on voyait le plafond. Le visage est cherché dans la photo ; Immich ne dit plus
que lequel. Le portrait des tests a été créé par une IA : personne de réel."""
import io
from pathlib import Path

import pytest
from PIL import Image

from app import ecran, immich, main
from tests.test_arrivees_161 import monde  # noqa: F401

pytest.importorskip("cv2")
PORTRAIT = Image.open(Path(__file__).parent / "donnees/portrait-invente.jpg").convert("RGB")


def octets(im) -> bytes:
    t = io.BytesIO()
    im.save(t, "JPEG", quality=92)
    return t.getvalue()


def scene(*places, l=900, h=1200, cote=420) -> Image.Image:
    im = Image.new("RGB", (l, h), (60, 80, 120))
    for x, y in places:
        p = PORTRAIT.copy()
        p.thumbnail((cote, cote))
        im.paste(p, (x, y))
    return im


def centre(chemin) -> tuple[float, float, float]:
    v = ecran.visages(Image.open(chemin).convert("RGB"))[0]
    return (v[0] + v[2]) / 2, (v[1] + v[3]) / 2, v[3] - v[1]


def test_immich_se_trompe_de_hauteur(tmp_path):
    im = scene((250, 640))
    v = ecran.visages(im)[0]
    faux = (v[0], v[1] * 0.4, v[2], v[1] * 0.4 + v[3] - v[1])                      # bonne largeur, bien trop haut
    assert ecran.cadrer(octets(im), tmp_path / "a.jpg", faux)
    x, y, taille = centre(tmp_path / "a.jpg")
    assert abs(x - 0.5) < 0.06 and abs(y - 0.48) < 0.08 and taille > 0.38


def test_le_bon_visage_dans_un_groupe(tmp_path):
    im = scene((20, 300), (470, 300))
    g, d = sorted(ecran.visages(im)[:2])
    for v in (g, d):
        c = (v[0], v[1] * 0.6, v[2], v[1] * 0.6 + v[3] - v[1])
        assert ecran._le_bon([g, d], c) == v
    # sans indication : les deux tiennent dans l'image
    assert ecran.cadrer(octets(im), tmp_path / "b.jpg", None)
    assert len(ecran.visages(Image.open(tmp_path / "b.jpg").convert("RGB"))) == 2


def test_sans_visage(tmp_path):
    vide = octets(Image.new("RGB", (800, 600), (90, 90, 90)))
    assert not ecran.cadrer(vide, tmp_path / "c.jpg", None, seulement_visage=True) and not (tmp_path / "c.jpg").exists()
    assert ecran.cadrer(vide, tmp_path / "c.jpg", None)


def test_photo_du_telephone_et_photo_deja_choisie(client, monde, monkeypatch):  # noqa: F811
    s, ids, _ = monde
    main.SANS_VISAGE.clear()
    h, part = ids["Hortense"], s.part["Hortense"]
    url = f"/api/soirees/{s.id}/invites/{part}/portrait"
    im = scene((250, 640))
    monkeypatch.setattr(immich, "vignette", lambda cfg, a: (octets(im), "image/jpeg"))
    client.get(f"/api/invites/{h}/photos-arrivee")
    client.put(f"/api/invites/{h}/photo-arrivee", json={"photo": "bon"})
    # une photo choisie avant la 1.66, mal cadrée : relue et recadrée à la première demande
    f = main._fichier_arrivee(h)
    f.write_bytes(octets(im.crop((0, 0, 600, 600))))
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE invite SET cadrage=0")
    f2 = io.BytesIO(client.get(url).content)
    x, y, taille = centre(f2)
    assert abs(x - 0.5) < 0.06 and abs(y - 0.48) < 0.08 and taille > 0.38
    with main.lecture(main.cfg().data) as cx:
        assert cx.execute("SELECT cadrage FROM invite WHERE id=?", (h,)).fetchone()[0] == ecran.CADRAGE
    # la photo prise au téléphone, elle aussi
    assert client.put(s.url("arrivee"), headers=s.entrer("Hortense"), content=octets(scene((40, 700)))).status_code == 200
    r = client.get(url).content
    assert Image.open(io.BytesIO(r)).size == (1024, 1024) and abs(centre(io.BytesIO(r))[1] - 0.48) < 0.12
    assert "cadrage-2" in main._donnees_ouverture(s.id)["arrivees"]
