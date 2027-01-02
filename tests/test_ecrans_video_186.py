"""1.86 : le dévoilement des décors dessinés se filme aussi, par la page du PC et le vrai circuit (aperçu, tournage, dépôt) ; et en direct, le nom du
vainqueur s'affiche avant le podium même quand l'ordinateur traîne. Personnes inventées."""
import time

import pytest

from tests.conftest import PRENOMS, Soiree
from tests.test_ecrans import FAUX_AUDIO, PC, Ecran, navigateur, serveur  # noqa: F401
from tests.test_ecrans_141 import COURTS, TELE, api, entrer, wav_long  # noqa: F401
from tests.test_ecrans_habillages_151 import EDITIONS, porte

PETIT = "window.__DOUZE_POINTS_TOURNAGE = { largeur: 480, hauteur: 270, fps: 5, debit: 400000 }"
# à 26,8 s, la première marche du podium a une hauteur infime (un arrondi) : Vienne 2015 s'y figeait
REPERES = {**COURTS, "podium": 26400}
DESSINES = [e for e in EDITIONS if not e.endswith("-photo")]
# la vidéo déposée, relue : sa durée, et combien de teintes à trois moments (une image vide ou unie n'en a qu'une ou deux)
RELIRE = """async ([url, instants]) => {
  const v = document.createElement('video'); v.muted = true; v.src = url
  await new Promise((ok, non) => { v.onloadeddata = ok; v.onerror = () => non(new Error('illisible')) })
  const c = Object.assign(document.createElement('canvas'), { width: 48, height: 27 }), g = c.getContext('2d', { willReadFrequently: true }), sortie = []
  for (const s of instants) {
    await new Promise((ok) => { v.onseeked = ok; v.currentTime = s })
    g.drawImage(v, 0, 0, 48, 27); const p = g.getImageData(0, 0, 48, 27).data, vus = new Set()
    for (let i = 0; i < p.length; i += 4) vus.add((p[i] >> 5) << 6 | (p[i + 1] >> 5) << 3 | p[i + 2] >> 5)
    sortie.push(vus.size)
  }
  return [v.duration, sortie] }"""


def soiree(api, edition):  # noqa: F811
    assert api.put("/api/sons/devoilement", content=wav_long(28)).status_code == 200
    assert api.put("/api/reglages", json={"devoilement_reperes": REPERES}).status_code == 200
    s = Soiree(api, n=8)
    assert api.put(f"/api/soirees/{s.id}/habillage", json={"habillage": porte(api, edition)}).status_code == 200
    for i in api.get("/api/invites").json():
        api.put(f"/api/invites/{i['id']}", json={"jury": i["prenom"] == "Aglaé"})
    return s


@pytest.mark.parametrize("edition", DESSINES)
def test_chaque_decor_se_filme(serveur, navigateur, api, edition):  # noqa: F811
    s = soiree(api, edition)
    assert api.post(f"/api/soirees/{s.id}/deroule", json={"action": "etape", "cible": "emission"}).status_code == 200
    pc = Ecran(navigateur, PC)
    try:
        for x in (FAUX_AUDIO, PETIT):
            pc.contexte.add_init_script(x)
        entrer(pc.page, serveur + "/#/")
        for k, x in enumerate(PRENOMS):
            s.noter(x, {i: ((i * (k + 3)) % 17) + 1 for i in range(1, 9)})
            assert s.envoyer(x).status_code == 200
        duree_voulue = api.get(f"/api/soirees/{s.id}/devoilement/apercu").json()["bords"]["reperes"]["fin"] / 1000          # un podium court dure plus que la musique
        fin, video = time.monotonic() + 240, {}
        while time.monotonic() < fin:
            video = api.get(f"/api/soirees/{s.id}/deroule").json().get("video") or {}
            if video.get("etat") in ("prete", "echec"):
                break
            time.sleep(0.5)
        assert video.get("etat") == "prete", video
        duree, teintes = pc.page.evaluate(RELIRE, [f"/api/soirees/{s.id}/devoilement/film", [7, 23, 28.5]])
        assert abs(duree - duree_voulue) < 1
        assert min(teintes) >= 5, f"stop, remontée, podium : {teintes} teintes"
    finally:
        pc.contexte.close()
        api.delete(f"/api/soirees/{s.id}")


def test_le_vainqueur_s_affiche_meme_sur_un_ordinateur_lent(serveur, navigateur, api):  # noqa: F811
    """Avant la 1.86 : chaque étape de la remontée attendait la fin de la précédente ; un ordinateur lent arrivait au podium sans avoir nommé le vainqueur."""
    s = soiree(api, "2018-lisbonne")
    for k, x in enumerate(PRENOMS):
        s.noter(x, {i: ((i * (k + 3)) % 17) + 1 for i in range(1, 9)})
        assert s.envoyer(x).status_code == 200
    e = Ecran(navigateur, TELE)
    # chaque image de la remontée coûte une demi-seconde
    e.contexte.add_init_script(FAUX_AUDIO + """; window.__VUS = []
      const freiner = () => { const t = performance.now(); if (document.querySelector('[data-remontee]')) while (performance.now() - t < 500); requestAnimationFrame(freiner) }
      requestAnimationFrame(freiner)
      addEventListener('DOMContentLoaded', () => new MutationObserver(() => { for (const [n, q] of [['vainqueur', '.grande .vainqueur'], ['podium', '.fin-soiree .m1']]) if (!window.__VUS.some((x) => x[0] === n) && document.querySelector(q)) window.__VUS.push([n, performance.now()]) }).observe(document.body, { childList: true, subtree: true }))""")
    p = e.page
    try:
        entrer(p, serveur + "/#/tele")
        p.locator("[data-allumer]").click()
        p.wait_for_timeout(1000)
        assert api.post("/api/tele", json={"action": "devoiler", "soiree_id": s.id, "forcer": True}).status_code == 200
        p.wait_for_function("window.__VUS.some((x) => x[0] === 'podium')", timeout=90000)
        vus = p.evaluate("window.__VUS")
        assert [x[0] for x in vus] == ["vainqueur", "podium"]
        assert vus[1][1] - vus[0][1] > 1000, "le temps de lire le nom"
    finally:
        e.contexte.close()
