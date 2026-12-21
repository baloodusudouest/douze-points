"""Les images de l'évènement : logo, bannière, poster déposés par l'hôte."""
from tests.conftest import connecter

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 64
WEBP = b"RIFF\x00\x00\x00\x00WEBP" + b"\x00" * 64


def test_deposer_lire_remplacer_retirer(client, soiree, tmp_path):
    base = f"/api/soirees/{soiree.id}"
    assert client.get(base).json()["images"] == {"logo": None, "banniere": None, "poster": None, "apero": None, "logo_plaque": ""}
    for sorte, contenu, type_mime in (("logo", PNG, "image/png"), ("banniere", JPEG, "image/jpeg"), ("poster", WEBP, "image/webp")):
        assert client.put(f"{base}/image/{sorte}", content=contenu).status_code == 200
        r = client.get(f"{base}/image/{sorte}")
        assert r.status_code == 200 and r.content == contenu and r.headers["content-type"] == type_mime
    premier = client.get(base).json()["images"]["logo"]
    client.put(f"{base}/image/logo", content=JPEG)
    second = client.get(base).json()["images"]["logo"]
    assert second != premier and second.endswith(".jpg")              # le nom change : les écrans rechargent
    assert not (tmp_path / "images" / premier).exists()               # l'ancien fichier est retiré
    assert client.delete(f"{base}/image/logo").status_code == 200
    assert client.get(base).json()["images"]["logo"] is None and client.get(f"{base}/image/logo").status_code == 404
    assert not (tmp_path / "images" / second).exists()


def test_refus(client, soiree):
    base = f"/api/soirees/{soiree.id}/image"
    assert client.put(f"{base}/logo", content=b"<svg xmlns='http://www.w3.org/2000/svg'><script/></svg>").status_code == 415
    assert client.put(f"{base}/logo", content=b"pas une image").status_code == 415
    assert client.put(f"{base}/logo", content=PNG + b"\x00" * (6 * 1024 * 1024)).status_code == 413
    assert client.put(f"{base}/fond", content=PNG).status_code == 404
    client.cookies.clear()
    assert client.put(f"{base}/logo", content=PNG).status_code == 401
    assert client.get(f"{base}/logo").status_code == 401


def test_les_invites_voient_les_images_par_leur_lien(client, soiree):
    client.put(f"/api/soirees/{soiree.id}/image/poster", content=PNG)
    client.cookies.clear()
    etat = client.get(soiree.url("etat")).json()
    assert etat["images"]["poster"] and etat["images"]["logo"] is None
    r = client.get(f"/invite/{soiree.jeton}/image/poster")
    assert r.status_code == 200 and r.content == PNG
    assert client.get(f"/invite/{soiree.jeton}/image/logo").status_code == 404
    assert client.get("/invite/pas-le-bon/image/poster").status_code == 404
    assert client.get(f"/invite/{soiree.jeton}/image/../douze-points.db").status_code in (404, 405)


def _png_lourd(largeur, hauteur, alpha=False):
    """Une image bruitée qui ne se compresse pas : plus de 512 Ko en PNG."""
    import io
    import os

    from PIL import Image
    mode = "RGBA" if alpha else "RGB"
    im = Image.frombytes(mode, (largeur, hauteur), os.urandom(largeur * hauteur * len(mode)))
    tampon = io.BytesIO()
    im.save(tampon, "PNG", compress_level=1)
    return tampon.getvalue()


def test_image_lourde_allegee_en_webp(client, soiree, tmp_path):
    """1.22.1 (audit du 12/12/2026) : un poster de plusieurs Mo est rangé en WebP réduit à 2400 px pour les invités."""
    import io

    from PIL import Image
    lourd = _png_lourd(3000, 600)                    # 3000 px de large, ≈ 5,4 Mo : sous la limite de 6 Mo
    assert 512 * 1024 < len(lourd) < 6 * 1024 * 1024
    base = f"/api/soirees/{soiree.id}"
    assert client.put(f"{base}/image/poster", content=lourd).status_code == 200
    nom = client.get(base).json()["images"]["poster"]
    assert nom.endswith(".webp")
    assert [f.name for f in (tmp_path / "images").iterdir() if f.name.startswith(".")] == []    # pas de reste
    client.cookies.clear()
    r = client.get(f"/invite/{soiree.jeton}/image/poster")
    assert r.status_code == 200 and r.headers["content-type"] == "image/webp"
    with Image.open(io.BytesIO(r.content)) as im:
        assert max(im.size) == 2400                                   # réduit au plus grand côté
    assert len(r.content) < len(lourd)


def test_logo_transparent_lourd_garde_sa_transparence(client, soiree):
    import io

    from PIL import Image
    lourd = _png_lourd(1400, 900, alpha=True)
    base = f"/api/soirees/{soiree.id}"
    assert client.put(f"{base}/image/logo", content=lourd).status_code == 200
    r = client.get(f"{base}/image/logo")
    with Image.open(io.BytesIO(r.content)) as im:
        assert im.format == "WEBP" and "A" in im.getbands()


def test_petite_image_gardee_telle_quelle(client, soiree):
    """Sous 512 Ko, rien ne change : l'image est rendue octet pour octet."""
    base = f"/api/soirees/{soiree.id}"
    client.put(f"{base}/image/logo", content=PNG)
    assert client.get(f"{base}/image/logo").content == PNG
