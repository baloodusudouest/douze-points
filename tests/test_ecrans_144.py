"""1.44 à l'écran : la trame de cœurs (attente, « Stop voting », compte à rebours, podium), le drapeau ailleurs."""
from __future__ import annotations

from tests.conftest import Soiree
from tests.test_ecrans import Ecran, navigateur, serveur  # noqa: F401
from tests.test_ecrans_141 import COURTS, api, entrer, wav_long  # noqa: F401

SCENE = """(s) => { const c = document.querySelector('canvas[data-coeurs]'); return !!c && c.dataset.scene === s }"""

ECARTS = """() => {
  const m = (n) => { const r = n.getBoundingClientRect(); return r.top + r.height / 2 }
  const numeros = Object.fromEntries([...document.querySelectorAll('.echelle li')].map((n) => [parseInt(n.textContent), m(n)]))
  return [...document.querySelectorAll('.drapeau-seul')].map((f) => { const p = parseInt(f.title.split(', ').pop()); return [p, Math.abs(m(f) - numeros[p])] })
}"""


def test_les_coeurs_sur_leurs_quatre_ecrans(serveur, navigateur, api):
    assert api.put("/api/sons/devoilement", content=wav_long(28)).status_code == 200
    assert api.put("/api/reglages", json={"devoilement_reperes": COURTS}).status_code == 200
    s = Soiree(api, n=5)
    s.tout_le_monde()
    e = Ecran(navigateur, {"width": 1280, "height": 720})
    p = e.page
    try:
        entrer(p, serveur + "/#/tele")
        p.locator("[data-allumer]").click()
        p.locator('[data-veille] [data-coeurs="attente"]').wait_for(timeout=9000)
        p.wait_for_timeout(300)
        rose = p.evaluate("""() => { const c = document.querySelector('[data-coeurs]'), d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data
          let n = 0; for (let i = 0; i < d.length; i += 4) if (d[i] > 150) n++; return n / (d.length / 4) }""")
        assert rose > 0.01, rose
        e.verifier("coeurs-attente")
        assert api.post(f"/api/soirees/{s.id}/devoiler", json={"forcer": True}).status_code == 200
        api.post(f"/api/soirees/{s.id}/terminer")
    finally:
        e.contexte.close()
    # l'essai, au format d'un iPhone couché : l'annonce du compte n'est pas sous les boutons
    e = Ecran(navigateur, {"width": 844, "height": 390})
    p = e.page
    try:
        entrer(p, serveur + "/#/habillage/decors")
        p.get_by_label("Soirée finie à rejouer").select_option(str(s.id))
        p.locator("[data-essayer-devoilement]").click()
        p.wait_for_function(SCENE, arg="stop", timeout=9000)
        p.get_by_text("Les points du public").wait_for(timeout=20000)
        p.wait_for_function(SCENE, arg="pays", timeout=3000)                       # 1.48 : le drapeau, en cœurs lui aussi
        p.wait_for_function(SCENE, arg="rebours", timeout=20000)
        assert p.locator(".compte .grand").is_hidden() and p.locator(".compte .annonce").is_visible()
        droite, gauche = p.evaluate("""() => { const a = document.createRange(); a.selectNodeContents(document.querySelector('.compte .annonce'))
          return [a.getBoundingClientRect().right, Math.min(...[...document.querySelectorAll('.commandes button')].map((b) => b.getBoundingClientRect().left))] }""")
        assert droite < gauche, (droite, gauche)
        e.verifier("coeurs-rebours-tel")
        p.locator(".sur-fond .remontee").wait_for(timeout=20000)
        p.wait_for_timeout(2500)
        ecarts = p.evaluate(ECARTS)                                               # chaque drapeau en face de son numéro
        assert len(ecarts) == 3 and max(x for _, x in ecarts) < 1.5, ecarts
        p.wait_for_function(SCENE, arg="remontee", timeout=5000)
        p.wait_for_function(SCENE, arg="podium", timeout=30000)
    finally:
        e.contexte.close()
