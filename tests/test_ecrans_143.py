"""1.43 à l'écran : la remontée à 25 pays (13 places à gauche, 12 à droite), chaque drapeau en face de son numéro."""
from __future__ import annotations

from tests.conftest import Soiree
from tests.test_ecrans import TELEPHONE, Ecran, navigateur, serveur  # noqa: F401
from tests.test_ecrans_141 import COURTS, api, entrer, wav_long  # noqa: F401

ECARTS = """() => {
  const m = (n) => { const r = n.getBoundingClientRect(); return r.top + r.height / 2 }
  const numeros = Object.fromEntries([...document.querySelectorAll('.echelle li')].map((n) => [parseInt(n.textContent), m(n)]))
  return [...document.querySelectorAll('.drapeau-seul')].map((f) => { const p = parseInt(f.title.split(', ').pop()); return [p, Math.abs(m(f) - numeros[p])] })
}"""


def test_les_drapeaux_en_face_de_leur_numero(serveur, navigateur, api):
    assert api.put("/api/sons/devoilement", content=wav_long(28)).status_code == 200
    assert api.put("/api/reglages", json={"devoilement_reperes": COURTS}).status_code == 200
    s = Soiree(api, n=25, ouvrir=False)
    noms = ["Suède", "Italie", "Royaume-Uni"] + [f"Pays {i}" for i in range(4, 26)]
    lu = api.put(f"/api/soirees/{s.id}/chansons", json={"texte": "\n".join(f"{x}\tArtiste\tTitre {i}" for i, x in enumerate(noms))}).json()
    s.chansons = [c["id"] for c in lu["chansons"]]
    assert api.post(f"/api/soirees/{s.id}/ouvrir").status_code == 200
    s.tout_le_monde()
    e = Ecran(navigateur, {"width": 1280, "height": 720})                      # un seul écran télé à la fois : on change sa taille
    p = e.page
    try:
        entrer(p, serveur + "/#/tele")
        p.locator("[data-allumer]").click()
        p.wait_for_timeout(1500)
        assert api.post("/api/tele", json={"action": "devoiler", "soiree_id": s.id, "forcer": True}).status_code == 200
        p.locator('[data-fond][data-drapeaux="3"]').wait_for(timeout=9000)          # les vrais drapeaux, d'après le nom du pays
        p.locator(".carte.dernier-pays").wait_for(timeout=45000)
        # 1.43.2 : un point de plus au centre, un point de moins « pour gagner » : relevé à chaque image pendant la remontée
        lus = p.evaluate("""() => new Promise((ok) => { const lus = new Set(), fin = performance.now() + 1500
          const n = (q) => { const e = document.querySelector(q); return e ? parseInt(e.textContent.replace(/[^0-9]/g, '')) : null }
          const tour = () => { const m = n('.dernier-pays .etiquette.manque'); if (m !== null) lus.add([n('.dernier-pays .points'), m, n('.carte.tete .points')].join())
            performance.now() < fin ? requestAnimationFrame(tour) : ok([...lus].map((x) => x.split(',').map(Number))) }
          tour() })""")
        assert len(lus) >= 3 and all(points + manque == tete + 1 for points, manque, tete in lus), lus
        for nom, taille in (("tele", None), ("tel", TELEPHONE)):
            if taille:
                p.set_viewport_size(taille)
            p.wait_for_timeout(300)
            for _ in range(30):                                                # un drapeau dépassé glisse d'une place : attendre qu'il soit posé
                ecarts = p.evaluate(ECARTS)
                if max(x for _, x in ecarts) < 1.5:
                    break
                p.wait_for_timeout(100)
            assert p.locator(".echelle").count() == 2, nom
            e.verifier(f"dernier-aligne-{nom}")
            assert len(ecarts) == 23 and max(x for _, x in ecarts) < 1.5, (nom, ecarts)
    finally:
        e.contexte.close()


def test_le_tour_de_l_ecran_reste_libre(serveur, navigateur, api):
    """1.43.1 (essai filmé par le propriétaire) : « Essayer le dévoilement » sur le PC recopié : les panneaux laissent la bande du bord aux lampes."""
    finie = next(x["id"] for x in api.get("/api/soirees").json() if x["etat"] in ("devoilee", "devoilement"))
    api.post(f"/api/soirees/{finie}/terminer")
    assert api.put("/api/sons/devoilement", content=wav_long(28)).status_code == 200
    assert api.put("/api/reglages", json={"devoilement_reperes": COURTS}).status_code == 200
    e = Ecran(navigateur, {"width": 1920, "height": 1080})
    p = e.page
    try:
        entrer(p, serveur + "/#/reglages")
        p.get_by_label("Soirée finie à rejouer").select_option(str(finie))
        p.locator("[data-essayer-devoilement]").click()
        p.get_by_text("Les points du public").wait_for(timeout=20000)
        marges = """(q) => [...document.querySelectorAll(q)].map((n) => n.getBoundingClientRect()).map((b) => [b.left / innerWidth, b.top / innerHeight, 1 - b.right / innerWidth, 1 - b.bottom / innerHeight])"""
        liste, carte = p.evaluate(marges, ".sur-fond .tableau .panneau")
        assert liste[0] > 0.095 and min(liste[1], liste[3]) > 0.04, liste
        assert carte[2] > 0.06 and min(carte[1], carte[3]) > 0.15, carte
        e.verifier("essai-pc-marges")
        p.locator(".sur-fond .remontee").wait_for(timeout=30000)
        (g, h, d, b), = p.evaluate(marges, ".sur-fond .remontee")
        assert min(g, d) > 0.12 and min(h, b) > 0.05, (g, h, d, b)
    finally:
        e.contexte.close()
