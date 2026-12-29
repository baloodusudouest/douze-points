"""1.48 à l'écran : une soirée entière à la télé, tout en cœurs ; et « Tout est prêt ? » sur le téléphone."""
from __future__ import annotations

import io
import re

import pytest
from PIL import Image, ImageDraw

from app import main, pc
from tests.conftest import PRENOMS, Soiree, connecter
from tests.test_ecrans import FAUX_AUDIO, TELEPHONE, Ecran, navigateur, serveur  # noqa: F401
from tests.test_ecrans_141 import COURTS, api, entrer, wav_long  # noqa: F401
from tests.test_ecrans_hymne_128 import lieux, ouvrir_accueil, soiree_finale, wav_de_demo  # noqa: F401

PAYS = ["Suède", "Italie", "Ukraine", "Grèce", "Suisse", "Finlande", "Norvège", "Estonie", "Portugal", "Bosnie-Herzégovine", "Islande", "Malte"]
# les textes de la télé restent lisibles : jamais un cœur dessous. Part des points clairs du décor dans la place d'un texte
# 1.58 : le décor passe au ras des lignes : on regarde juste sous chaque ligne de texte, sauf dans une boîte opaque (un téléphone, une carte ; 1.67 : un médaillon plein)
SOUS_LE_TEXTE = """() => { const c = document.querySelector('canvas[data-coeurs]'), r0 = c.getBoundingClientRect(), g = c.getContext('2d'), k = c.width / r0.width, sortie = []
  const opaque = (e, h) => { for (; e && e !== h.parentElement; e = e.parentElement) { const f = getComputedStyle(e).backgroundColor, a = f.startsWith('rgba') ? parseFloat(f.slice(f.lastIndexOf(',') + 1)) : f === 'transparent' ? 0 : 1; if (a >= 0.85 || (getComputedStyle(e).clipPath !== 'none' && getComputedStyle(e).backgroundImage !== 'none')) return true } return false }
  const visible = (e) => { let o = 1; for (; e; e = e.parentElement) o *= getComputedStyle(e).opacity; return o > 0.5 }                 // pas encore apparu : rien à dégager
  for (const e of document.querySelectorAll('[data-trou]')) { let vu = 0
    for (const w = document.createTreeWalker(e, NodeFilter.SHOW_TEXT); w.nextNode();) { if (!w.currentNode.data.trim() || opaque(w.currentNode.parentElement, e) || !visible(w.currentNode.parentElement)) continue
      const q = document.createRange(); q.selectNodeContents(w.currentNode)
      for (const r of q.getClientRects()) { if (r.width < 6 || r.height < 6) continue
        if ('monde' in document.documentElement.dataset && getComputedStyle(w.currentNode.parentElement).textShadow !== 'none') { sortie.push([w.currentNode.data.trim().slice(0, 25), 0]); vu++; continue }      // 1.67 : cerné d'un contour
        const x = Math.max(0, Math.floor((r.left - r0.left) * k)), y = Math.max(0, Math.floor((r.top - r0.top + r.height * 0.12) * k)), l = Math.min(c.width - x, Math.floor(r.width * k)), h = Math.min(c.height - y, Math.floor(r.height * 0.76 * k))
        if (l < 1 || h < 1) continue
        const d = g.getImageData(x, y, l, h).data; let n = 0
        for (let i = 0; i < d.length; i += 4) if (d[i] + d[i + 1] + d[i + 2] > 260) n++
        sortie.push([w.currentNode.data.trim().slice(0, 25), n / (d.length / 4)]); vu++ } }
    if (!vu) sortie.push([e.textContent.trim().slice(0, 25), 0]) }
  return sortie }"""


def lisible(p):
    p.wait_for_timeout(900)
    for _ in range(12):                       # sur une machine lente, le passage d'un écran à l'autre peut durer encore : le texte doit se dégager
        vus = p.evaluate(SOUS_LE_TEXTE)
        if vus and all(part < 0.03 for _, part in vus):
            break
        p.wait_for_timeout(400)
    assert vus and all(part < 0.03 for _, part in vus), [x for x in vus if x[1] >= 0.03]


def test_la_soiree_en_coeurs(serveur, navigateur, api):
    assert api.put("/api/sons/devoilement", content=wav_long(28)).status_code == 200
    assert api.put("/api/sons/hymne", content=wav_de_demo()).status_code == 200
    assert api.put("/api/reglages", json={"devoilement_reperes": COURTS, "ouverture_style": "hymne"}).status_code == 200
    s = Soiree(api, n=12, ouvrir=False)
    lu = api.put(f"/api/soirees/{s.id}/chansons", json={"texte": "\n".join(f"{x}\tArtiste {i}\tTitre {i}" for i, x in enumerate(PAYS))}).json()
    s.chansons = [c["id"] for c in lu["chansons"]]
    for i in api.get("/api/invites").json():
        api.put(f"/api/invites/{i['id']}", json={"jury": i["prenom"] == "Aglaé"})
    api.put(f"/api/soirees/{s.id}/attendus", json={"invites": [i["id"] for i in api.get("/api/invites").json() if i["prenom"] in PRENOMS]})
    geste = lambda a, **k: api.post(f"/api/soirees/{s.id}/deroule", json={"action": a, **k})            # noqa: E731
    e = Ecran(navigateur, {"width": 1920, "height": 1080})
    e.contexte.add_init_script(FAUX_AUDIO)
    p = e.page
    try:
        entrer(p, serveur + "/#/tele")
        p.locator("[data-allumer]").click()
        p.locator("[data-veille]").wait_for()
        lisible(p)
        e.verifier("148-01-attente")
        assert geste("lancer").status_code == 200
        p.locator("[data-preparation-tele]").wait_for(timeout=6000)
        lisible(p)
        e.verifier("148-015-la-soiree-se-prepare")
        assert geste("continuer").status_code == 200
        p.get_by_alt_text("QR code du lien des invités").wait_for(timeout=6000)
        lisible(p)
        e.verifier("148-02-accueil")
        p.locator("[data-case]").first.wait_for()               # l'écran a lu la salle : l'invité qui vient ensuite est une arrivée
        s.noter(PRENOMS[0], {1: 14})
        p.locator("[data-sachet]").wait_for(timeout=6000)
        p.wait_for_timeout(1000)
        e.verifier("148-03-sachets")
        p.wait_for_timeout(2100)
        e.verifier("148-04-ouverture-du-sachet")
        p.wait_for_timeout(2100)
        e.verifier("148-05-dos")
        p.wait_for_timeout(2600)
        e.verifier("148-06-invite")
        p.locator("[data-sachet]").wait_for(state="detached", timeout=9000)
        assert p.locator("[data-case].pleine").count() == 1
        lisible(p)
        e.verifier("148-07-un-arrive")
        for x in PRENOMS[1:]:
            s.noter(x, {1: 12})
        p.get_by_role("region", name="Mode d'emploi").wait_for(timeout=60000)              # 1.58 : après les cartes, le mode d'emploi
        p.wait_for_timeout(2600)
        lisible(p)
        e.verifier("148-09-mode-d-emploi")
        assert "attente" in p.evaluate("window.__DOUZE_POINTS_SONS")        # 1.54.0 : la musique d'attente, plus celle du générique
        geste("passer")                                                                   # refusé s'il vient de finir seul
        p.locator("[data-depart]").wait_for(timeout=20000)
        lisible(p)
        e.verifier("148-08-tout-le-monde")
        assert geste("maintenant").status_code == 200
        p.locator("[data-ouverture]").first.wait_for(state="attached", timeout=40000)      # un sachet encore en route passe avant
        assert geste("passer").status_code == 200
        p.locator("[data-emission]").wait_for(timeout=6000)
        lisible(p)
        s.tout_le_monde()
        assert geste("devoiler").status_code == 200
        p.locator("[data-preparation-tele]").wait_for(timeout=6000)
        lisible(p)
        e.verifier("148-10-preparation")
        assert geste("partir").status_code == 200
        p.locator("[data-stop-vote]").wait_for(timeout=9000)
        p.wait_for_timeout(4500)
        e.verifier("148-11-stop")
        p.get_by_text("Le jury a parlé").wait_for(timeout=15000)
        lisible(p)
        e.verifier("148-12-jury")
        p.locator(".pays-public").wait_for(timeout=15000)
        lisible(p)
        e.verifier("148-13-public")
        p.locator(".compte").first.wait_for(state="attached", timeout=30000)
        p.wait_for_timeout(2500)
        e.verifier("148-14-compte")
        p.locator(".grande").wait_for(timeout=20000)                       # avec cette musique courte, « Les pays en lice » ne dure que 0,6 s
        p.locator(".grande .nombre").wait_for(timeout=10000)
        p.wait_for_timeout(900)
        e.verifier("148-15-remontee")
        p.locator(".grande .vainqueur").wait_for(timeout=15000)
        p.wait_for_timeout(700)
        e.verifier("148-16-vainqueur")
        p.locator(".fin-soiree .m1").wait_for(timeout=10000)
        p.wait_for_timeout(1700)
        e.verifier("148-17-podium")
        coupes = p.locator(".fin-soiree .marche .pays").evaluate_all("(n) => n.filter((x) => x.scrollWidth > x.clientWidth).map((x) => x.textContent)")
        assert coupes == []                                                # 1.50 : un nom rétrécit, jamais de « Autric… »
        p.get_by_role("heading", name="Tout le monde debout !").wait_for(timeout=25000)      # 1.50 : dix secondes avant les duos
        p.wait_for_timeout(2500)
        lisible(p)
        e.verifier("150-debout")
        assert p.get_by_role("heading", name="Les jumeaux de vote").count() == 0
        p.get_by_role("heading", name="Les jumeaux de vote").wait_for(timeout=15000)
        assert p.get_by_text("Immortalisez vos jumeaux de vote").is_visible()
        p.wait_for_timeout(2500)
        lisible(p)
        e.verifier("148-18-jumeaux")
    finally:
        e.contexte.close()


MOMENTS = """{ ce_soir: d.titre - 300, titre: d.titre + 1500, hote: d.impact + 1500, logo: d.montee + 1500, competition: d.competition + 1200, passage: d.cartonsA[1] + 150,
  pays: d.cartonsA[1] + 1200, big5: d.cartonsA.at(-1) + 2500, invites: d.invites.titre + 1200, invite: d.invites.cartes + 2600, ensemble: d.invites.ensemble + 5000, noir: d.accord - 200, douze: d.accord + 2500 }"""


def test_l_hymne_en_coeurs(serveur, navigateur, api, lieux):
    """Chaque moment de l'hymne, dessiné par la scène du direct (la même que celle du film)."""
    sid = soiree_finale(api)
    assert api.put("/api/sons/hymne", content=wav_de_demo()).status_code == 200
    assert api.put("/api/reglages", json={"ouverture_style": "hymne"}).status_code == 200
    e = Ecran(navigateur, {"width": 1920, "height": 1080})
    e.contexte.add_init_script(FAUX_AUDIO + "\nwindow.quand = 'ce_soir'; window.__DOUZE_POINTS_HYMNE_FIGE = (d) => (" + MOMENTS + ")[window.quand]")
    p = e.page
    copie = "() => document.querySelector('[data-hymne]').toDataURL('image/jpeg', 0.5)"
    try:
        ouvrir_accueil(e, serveur, sid)
        p.locator('[data-hymne="21"]').wait_for(state="attached", timeout=30000)
        vues = {}
        for k, nom in enumerate(re.findall(r"(\w+): d\.", MOMENTS)):
            p.evaluate("q => { window.quand = q }", nom)
            p.wait_for_timeout(500)
            vues[nom] = p.evaluate(copie)
            p.wait_for_timeout(200)
            assert p.evaluate(copie) == vues[nom], nom                     # même temps, même image : le film est celui du direct
            e.verifier(f"148-h{k:02}-{nom}")
            if nom == "big5":                                               # 1.48.2 : une allée de petits cœurs entre les drapeaux
                im = Image.open(io.BytesIO(p.locator("[data-hymne]").screenshot())).convert("L")
                assert all(im.getpixel((x, y)) < 90 for x in (640, 1280) for y in range(5, 1000, 20)), "deux drapeaux se touchent"
                assert all(im.getpixel((x, 522)) < 90 and im.getpixel((x, 558)) < 90 for x in range(20, 1900, 40))
        assert len(set(vues.values())) == len(vues)
    finally:
        e.contexte.close()
        api.put("/api/reglages", json={"ouverture_style": "terre"})
        api.delete("/api/sons/hymne")


def groupe(l, m):
    """Une photo dont chaque bord a sa couleur : rognée, une couleur manque."""
    im = Image.new("RGB", (l, m), (120, 120, 120))
    d, b = ImageDraw.Draw(im), 40
    d.rectangle((0, 0, l, b), fill=(0, 255, 0))
    d.rectangle((0, m - b, l, m), fill=(0, 0, 255))
    d.rectangle((0, b, b, m - b), fill=(0, 255, 255))
    d.rectangle((l - b, b, l, m - b), fill=(255, 0, 255))
    tampon = io.BytesIO()
    im.save(tampon, "JPEG", quality=95)
    return tampon.getvalue()


@pytest.mark.parametrize("taille", [(1600, 1200), (1200, 1600), (2400, 1000)], ids=["paysage", "portrait", "large"])
def test_la_photo_apero_en_entier(serveur, navigateur, api, lieux, taille):
    sid = soiree_finale(api)
    assert api.put(f"/api/soirees/{sid}/apero", content=groupe(*taille)).status_code == 200
    assert api.put("/api/sons/hymne", content=wav_de_demo()).status_code == 200
    assert api.put("/api/reglages", json={"ouverture_style": "hymne"}).status_code == 200
    e = Ecran(navigateur, {"width": 1920, "height": 1080})
    e.contexte.add_init_script(FAUX_AUDIO + "\nwindow.__DOUZE_POINTS_HYMNE_FIGE = (d) => d.noir - 300")       # la photo au plus grand
    p = e.page
    try:
        ouvrir_accueil(e, serveur, sid)
        p.locator('[data-hymne="21"]').wait_for(state="attached", timeout=30000)
        p.wait_for_timeout(800)
        e.verifier(f"148-apero-{taille[0]}")
        im = Image.open(io.BytesIO(p.locator("[data-hymne]").screenshot())).convert("RGB")
        px = im.load()
        lg = lambda c: [(x, y) for x in range(0, im.width, 3) for y in range(0, im.height, 3) if all(abs(px[x, y][k] - c[k]) < 45 for k in range(3))]  # noqa: E731
        haut, bas, gauche, droite = (lg(c) for c in ((0, 255, 0), (0, 0, 255), (0, 255, 255), (255, 0, 255)))
        assert min(map(len, (haut, bas, gauche, droite))) > 100, [len(x) for x in (haut, bas, gauche, droite)]
        l = max(x for x, _ in droite) - min(x for x, _ in gauche)
        m = max(y for _, y in bas) - min(y for _, y in haut)
        assert abs(l / m - taille[0] / taille[1]) < 0.03                                  # ses vraies proportions
        assert max(y for _, y in bas) < im.height * 0.75                                   # au-dessus des portraits
    finally:
        e.contexte.close()
        api.put("/api/reglages", json={"ouverture_style": "terre"})
        api.delete("/api/sons/hymne")


def test_tout_est_pret(serveur, navigateur, api, monkeypatch):
    monkeypatch.setattr(main, "adresse", lambda: serveur)
    connecter(api)
    sid = api.post("/api/soirees", json={"concours": "Eurovision", "annee": 2027, "emission": "finale", "nom": "Finale à venir"}).json()["id"]
    cle = re.search(rb"\$Jeton = '([^']+)'", api.post("/api/pc/programme").content)[1].decode()
    tour = lambda n=0, e="": api.post("/ha/pc", headers={"X-Jeton-PC": cle}, json={"version": pc.VERSION, "numero": n, "etat": e}).json()  # noqa: E731
    tour()
    tel, tele = Ecran(navigateur, TELEPHONE, tactile=True), Ecran(navigateur, {"width": 1920, "height": 1080})
    try:
        tele.contexte.add_init_script(FAUX_AUDIO)
        p, t = tel.page, tele.page
        entrer(p, serveur + f"/#/soiree/{sid}")
        p.locator("[data-controle-lancer]").click()
        p.locator('[data-point="pc"][data-etat="ok"]').wait_for(timeout=6000)
        o = tour()
        assert o["ordre"] == "recopier" and o["veille"] is True
        t.goto(serveur + "/ha/pc/ecran/" + o["billet"])
        t.locator("[data-controle]").wait_for(timeout=9000)
        p.locator("[data-son-oui]").wait_for(timeout=9000)
        t.get_by_text("Tu entends ?").wait_for(timeout=6000)
        lisible(t)
        tele.verifier("148-20-essai-tele")
        p.locator("[data-son-oui]").scroll_into_view_if_needed()
        tel.verifier("148-21-essai-telephone")
        p.locator("[data-son-oui]").click()
        p.get_by_text("Tout est prêt.", exact=True).wait_for(timeout=6000)
        t.locator("[data-veille]").wait_for(timeout=6000)
        assert tour(o["numero"], "fait")["ordre"] == "couper"
        assert api.get(f"/api/soirees/{sid}").json()["etat"] == "brouillon"
        tel.verifier("148-22-tout-est-pret")
    finally:
        tel.contexte.close()
        tele.contexte.close()
