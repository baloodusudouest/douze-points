"""1.34 : l'écran « Inviter » (message d'invitation pour tous, billet nominatif par invité), sur PC et sur iPhone.
Serveur de démonstration et navigateur de tests/test_ecrans.py ; carnet remplacé par un faux (personnes inventées) ; l'IA du
PC est simulée (aucun réseau). Vérifié : le bouton « Inviter », le texte (jury, public, lien), le choix du ton, « Autre
version », la copie, le billet (1080 × 1500, QR décodable du lien, un invité de plus), le téléchargement, « Partager »
seulement quand le navigateur sait partager un fichier, une colonne sur iPhone, aucun débordement, contraste des boutons
à bascule (choisi : fond plein ; pas choisi : pourtour)."""
from __future__ import annotations

import dataclasses
import io

import pytest
from PIL import Image

from app import invitation, main
from tests.conftest import connecter
from tests.test_ecrans import MOT_DE_PASSE, PC, TELEPHONE, Ecran, navigateur, serveur  # noqa: F401
from tests.test_ecrans_1333 import logo_png
from tests.test_ecrans_ouverture_121 import PERSONNES, api, lieux  # noqa: F401

PARTAGE = """
window.__PARTAGES = []
Object.defineProperty(navigator, 'canShare', { value: (d) => !!(d && d.files && d.files.length), configurable: true })
Object.defineProperty(navigator, 'share', { value: async (d) => { window.__PARTAGES.push({ nom: d.files[0].name, type: d.files[0].type,
  taille: d.files[0].size, texte: d.text, actif: navigator.userActivation.isActive, presse: window.__PRESSE }) }, configurable: true })
window.__PRESSE = null
if (navigator.clipboard) { const vrai = navigator.clipboard.writeText.bind(navigator.clipboard)
  navigator.clipboard.writeText = (t) => { window.__PRESSE = t; return vrai(t).catch(() => {}) } }
"""
LUMINANCE = """
(sel) => {
  const c = document.createElement('canvas').getContext('2d', { willReadFrequently: true })
  const rvb = (v) => { c.clearRect(0, 0, 1, 1); c.fillStyle = '#000'; c.fillStyle = v; c.fillRect(0, 0, 1, 1)
    const d = c.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3]] }
  const lum = (x) => { const f = (u) => { u /= 255; return u <= 0.03928 ? u / 12.92 : ((u + 0.055) / 1.055) ** 2.4 }
    return 0.2126 * f(x[0]) + 0.7152 * f(x[1]) + 0.0722 * f(x[2]) }
  const sortie = []
  for (const b of document.querySelectorAll(sel)) {
    const s = getComputedStyle(b)
    let fond = rvb(s.backgroundColor)
    if (fond[3] < 250) { let p = b.parentElement; while (p) { const f = rvb(getComputedStyle(p).backgroundColor); if (f[3] >= 250) { fond = f; break } p = p.parentElement } }
    const t = rvb(s.color), a = lum(t), z = lum(fond)
    sortie.push({ nom: b.textContent.trim(), choisi: b.getAttribute('aria-pressed'), contraste: (Math.max(a, z) + 0.05) / (Math.min(a, z) + 0.05),
      fond: s.backgroundColor, bordure: s.borderTopColor })
  }
  return sortie
}
"""


def soiree_a_inviter(api, date="2027-05-14"):
    connecter(api)
    sid = api.post("/api/soirees", json={"concours": "Eurovision", "annee": 2014, "emission": "finale", "ville": "Copenhagen",
                                         "date": date}).json()["id"]
    assert api.put(f"/api/soirees/{sid}/image/logo", content=logo_png((0, 0, 0, 255))).status_code == 200
    ids = []
    for p in PERSONNES[:4]:
        i = api.post("/api/invites", json={"carnet_id": p["carnet_id"]}).json()["id"]
        ids.append(i)
        if p["prenom"] in ("Anouk", "Basile"):
            assert api.put(f"/api/invites/{i}", json={"jury": True}).status_code == 200
    assert api.put(f"/api/soirees/{sid}/attendus", json={"invites": ids}).status_code == 200
    return sid, api.get(f"/api/soirees/{sid}").json()["lien"]


def ouvrir(pc, serveur, sid):
    p = pc.page
    p.goto(serveur + f"/#/soiree/{sid}")
    p.get_by_label("Mot de passe").fill(MOT_DE_PASSE)
    p.get_by_role("button", name="Se connecter").click()
    p.locator("[data-inviter]").first.click()
    p.get_by_role("heading", name="Inviter").wait_for()
    p.locator("[data-message-invitation]").wait_for()
    p.locator("[data-source]").filter(has_text="tout prêt").wait_for()
    return p


def billet(p):
    """Le billet affiché, relu depuis le canvas."""
    p.wait_for_function("document.querySelector('[data-billet-toile]')?.dataset.billet")
    octets = p.evaluate("(async () => { const b = await new Promise((ok) => document.querySelector('[data-billet-toile]').toBlob(ok, 'image/png'));"
                        " return Array.from(new Uint8Array(await b.arrayBuffer())) })()")
    return Image.open(io.BytesIO(bytes(octets)))


def decoder(img):
    cv2 = pytest.importorskip("cv2")
    np = pytest.importorskip("numpy")
    texte, _, _ = cv2.QRCodeDetector().detectAndDecode(cv2.cvtColor(np.asarray(img.convert("RGB")), cv2.COLOR_RGB2BGR))
    return texte


def test_inviter_sur_pc(serveur, navigateur, api, lieux, tmp_path):
    sid, lien = soiree_a_inviter(api)
    pc = Ecran(navigateur, PC)
    pc.contexte.grant_permissions(["clipboard-read", "clipboard-write"], origin=serveur)
    try:
        p = ouvrir(pc, serveur, sid)
        texte = p.locator("[data-message-invitation]").input_value()
        assert "Au jury : Anouk et Basile." in texte and "Dans le public : Capucine et Dorian." in texte
        assert lien in texte and "vendredi 14 mai 2027" in texte
        # pas d'IA réglée : message tout prêt, et la phrase le dit
        assert "l'IA du PC n'est pas réglée" in p.locator("[data-source]").inner_text()
        # le lien, dans un champ en lecture seule
        assert p.locator("[data-lien-invites]").get_attribute("readonly") is not None and p.locator("[data-lien-invites]").input_value() == lien
        # deux colonnes côte à côte
        g = p.locator("#titre-message").bounding_box(), p.locator("#titre-image").bounding_box()
        assert g[1]["x"] > g[0]["x"] + 300 and abs(g[1]["y"] - g[0]["y"]) < 20
        pc.verifier("inviter-pc")

        # le ton et « Autre version »
        p.locator("[data-ton='Court']").click()
        p.wait_for_function("document.querySelector('[data-ton=\"Court\"]').getAttribute('aria-pressed') === 'true'")
        court = p.locator("[data-message-invitation]").input_value()
        assert court != texte and len(court) < len(texte)
        p.locator("[data-autre-version]").click()
        p.wait_for_function("(v) => document.querySelector('[data-message-invitation]').value !== v", arg=court)
        assert p.locator("[data-message-invitation]").input_value() != court

        # modifiable, puis copie
        p.locator("[data-message-invitation]").fill("Mon texte à moi : " + lien)
        p.locator("[data-copier-message]").click()
        p.locator("[data-message-copie]").filter(has_text="Message copié").wait_for()
        assert p.evaluate("navigator.clipboard.readText()") == "Mon texte à moi : " + lien
        p.locator("[data-copier-lien]").click()
        p.locator("[data-message-copie]").filter(has_text="Lien copié").wait_for()
        assert p.evaluate("navigator.clipboard.readText()") == lien

        # le billet : 1080 × 1500, QR du lien, un autre invité, JURY / PUBLIC
        img = billet(p)
        assert img.size == (1080, 1500)
        assert p.locator("[data-billet-toile]").get_attribute("aria-label") == "Billet d'invitation de Anouk, jury"
        assert decoder(img) == lien
        assert p.locator("[data-partager-image]").count() == 0          # ce navigateur ne partage pas de fichier
        p.locator("[data-invite-billet='Dorian']").click()
        p.wait_for_function("document.querySelector('[data-billet-toile]').dataset.billet === 'Dorian'")
        assert p.locator("[data-billet-toile]").get_attribute("aria-label") == "Billet d'invitation de Dorian, public"
        autre = billet(p)
        assert autre.size == (1080, 1500) and list(autre.tobytes()) != list(img.tobytes())
        assert decoder(autre) == lien

        # téléchargement
        with p.expect_download() as d:
            p.locator("[data-telecharger-image]").click()
        chemin = tmp_path / "billet.png"
        d.value.save_as(chemin)
        assert d.value.suggested_filename == "invitation-dorian.png"
        assert Image.open(chemin).size == (1080, 1500)
        pc.verifier("inviter-pc-billet")

        # contraste des boutons à bascule (choisi : fond plein ; pas choisi : pourtour)
        for r in p.evaluate(LUMINANCE, "[aria-pressed]"):
            assert r["contraste"] >= 4.5, r
        etats = {r["choisi"] for r in p.evaluate(LUMINANCE, "[aria-pressed]")}
        assert etats == {"true", "false"}
    finally:
        pc.contexte.close()


def test_heure_saisie_dans_la_soiree_reprise_dans_le_message_et_le_billet(serveur, navigateur, api, lieux):
    """1.35 : date et heure saisies dans « Modifier la soirée », relues sur l'écran « Inviter »."""
    sid, _ = soiree_a_inviter(api, date="")
    pc = Ecran(navigateur, PC)
    try:
        p = pc.page
        p = ouvrir(pc, serveur, sid)
        p.get_by_role("button", name="La soirée").click()
        p.get_by_role("button", name="Modifier la soirée").click()
        bloc = p.locator("[data-modifier-soiree]")
        bloc.locator("input[type=date]").fill("2027-05-14")
        bloc.locator("input[type=time]").fill("20:30")
        bloc.get_by_role("button", name="Enregistrer les informations").click()
        bloc.get_by_text("Informations enregistrées.").wait_for()
        assert api.get(f"/api/soirees/{sid}").json()["heure"] == "20:30"
        pc.verifier("heure-modifier-pc")
        p.locator("[data-inviter]").click()
        p.wait_for_function("document.querySelector('[data-message-invitation]')?.value.includes('à 20 h 30')")
        billet(p)
        pc.verifier("heure-billet-pc")
    finally:
        pc.contexte.close()


def test_date_passee_avertie(serveur, navigateur, api, lieux):
    sid, _ = soiree_a_inviter(api, date="2020-05-14")
    pc = Ecran(navigateur, PC)
    try:
        p = ouvrir(pc, serveur, sid)
        p.locator("[data-date-passee]").filter(has_text="passée").wait_for()
        assert api.put(f"/api/soirees/{sid}", json={"date": "2099-05-14"}).status_code == 200
        p.reload()
        p.locator("[data-inviter]").first.click()
        p.locator("[data-message-invitation]").wait_for()
        assert p.locator("[data-date-passee]").count() == 0
        pc.verifier("date-passee")
    finally:
        pc.contexte.close()


def test_inviter_sur_iphone_une_colonne_et_partage(serveur, navigateur, api, lieux):
    sid, lien = soiree_a_inviter(api)
    tel = Ecran(navigateur, TELEPHONE, tactile=True)
    tel.contexte.add_init_script(PARTAGE)
    try:
        p = ouvrir(tel, serveur, sid)
        g = p.locator("#titre-message").bounding_box(), p.locator("#titre-image").bounding_box()
        assert g[1]["y"] > g[0]["y"] + 300 and abs(g[1]["x"] - g[0]["x"]) < 20        # une colonne : l'image sous le message
        assert p.locator("[data-partager-image]").count() == 1
        img = billet(p)
        assert img.size == (1080, 1500)
        p.locator("[data-partager-image]").scroll_into_view_if_needed()
        p.locator("[data-partager-image]").click()
        p.wait_for_function("window.__PARTAGES.length === 1")
        envoi = p.evaluate("window.__PARTAGES[0]")
        assert envoi["type"] == "image/png" and envoi["taille"] > 5000 and envoi["nom"] == "invitation-anouk.png"
        assert lien in envoi["texte"]
        assert envoi["actif"] is True                                      # appelé dans le geste, sans attente avant
        assert envoi["presse"] == envoi["texte"]                           # le texte est aussi copié avant le partage
        # le billet ne dépasse pas de l'écran
        boite = p.locator("[data-billet-toile]").bounding_box()
        assert boite["x"] >= 0 and boite["x"] + boite["width"] <= 390
        tel.verifier("inviter-iphone")
    finally:
        tel.contexte.close()


def test_inviter_avec_l_ia_du_pc_simulee(serveur, navigateur, api, lieux, monkeypatch):
    sid, lien = soiree_a_inviter(api)
    vrai = main.cfg()
    appels = []

    async def faux(url, modele, consigne, delai=30.0):
        appels.append(consigne)
        return f"Salut la bande ! (version {len(appels)})\n[QUI]\nNotez ici : [LIEN]"
    monkeypatch.setattr(invitation, "appeler_ollama", faux)
    main.ETAT["cfg"] = dataclasses.replace(vrai, ollama_url="http://ia.exemple:11434", ollama_modele="modele-d-essai")
    pc = Ecran(navigateur, PC)
    try:
        p = pc.page
        p.goto(serveur + f"/#/soiree/{sid}")
        p.get_by_label("Mot de passe").fill(MOT_DE_PASSE)
        p.get_by_role("button", name="Se connecter").click()
        p.locator("[data-inviter]").first.click()
        p.locator("[data-source='ia']").wait_for()
        assert "Rédigé par l'IA du PC." in p.locator("[data-source]").inner_text()
        t = p.locator("[data-message-invitation]").input_value()
        assert t.startswith("Salut la bande") and t.endswith(lien) and "Au jury : Anouk et Basile." in t
        assert appels and lien not in appels[0]
        # un ton déjà fabriqué n'est pas redemandé à l'IA quand on y revient
        p.locator("[data-ton='Chic']").click()
        p.wait_for_function("document.querySelector('[data-ton=\"Chic\"]').getAttribute('aria-pressed') === 'true'")
        p.wait_for_function("document.querySelector('[data-message-invitation]').value.includes('version 2')")
        assert len(appels) == 2
        p.locator("[data-ton='Chaleureux']").click()
        p.wait_for_function("document.querySelector('[data-message-invitation]').value.includes('version 1')")
        assert len(appels) == 2
        # retouché à la main : changer de ton demande d'abord (dans la page), « Garder » ne change rien
        p.locator("[data-message-invitation]").fill("Mon texte retouché " + lien)
        p.locator("[data-ton='Drôle']").click()
        p.locator("[data-confirmer-remplacer]").wait_for()
        p.get_by_role("button", name="Garder mon texte").click()
        assert p.locator("[data-message-invitation]").input_value() == "Mon texte retouché " + lien and len(appels) == 2
        p.locator("[data-autre-version]").click()
        p.locator("[data-confirmer-remplacer]").wait_for()
        p.get_by_role("button", name="Remplacer").click()
        p.wait_for_function("document.querySelector('[data-message-invitation]').value.includes('version 3')")
        assert len(appels) == 3
        # le PC s'éteint : « Autre version » retombe sur un message tout prêt, sans erreur
        async def panne(*a, **k):
            raise OSError("éteint")
        monkeypatch.setattr(invitation, "appeler_ollama", panne)
        p.locator("[data-autre-version]").click()
        p.locator("[data-source='modele']").wait_for()
        assert "ne répond pas" in p.locator("[data-source]").inner_text()
        pc.verifier("inviter-ia")
    finally:
        main.ETAT["cfg"] = vrai
        pc.contexte.close()


def test_inviter_invite_retire_et_image_stable(serveur, navigateur, api, lieux):
    """Un invité retiré de la liste n'a ni billet ni place dans le message ; le billet n'est pas redessiné quand la soirée
    ouverte est relue toutes les 3 secondes."""
    sid, lien = soiree_a_inviter(api)
    texte = "\n".join(f"Pays {i}\tArtiste {i}\tTitre {i}" for i in range(3))
    assert api.put(f"/api/soirees/{sid}/chansons", json={"texte": texte}).status_code == 200
    with main.base(main.cfg().data) as cx:                    # le serveur de test tourne dans ce processus
        cx.execute("UPDATE invite SET actif=0 WHERE prenom='Dorian'")
    assert api.post(f"/api/soirees/{sid}/ouvrir").status_code == 200
    pc = Ecran(navigateur, PC)
    pc.contexte.add_init_script("""window.__DESSINS = 0
      const f = CanvasRenderingContext2D.prototype.fillRect
      CanvasRenderingContext2D.prototype.fillRect = function (x, y, l, h) { if (l === 1080 && h === 1500) window.__DESSINS++; return f.call(this, x, y, l, h) }""")
    try:
        p = pc.page
        p.goto(serveur + f"/#/soiree/{sid}")
        p.get_by_label("Mot de passe").fill(MOT_DE_PASSE)
        p.get_by_role("button", name="Se connecter").click()
        p.locator("[data-inviter]").first.click()
        p.locator("[data-source]").filter(has_text="tout prêt").wait_for()
        p.wait_for_function("document.querySelector('[data-billet-toile]')?.dataset.billet")
        assert "Dorian" not in p.locator("[data-message-invitation]").input_value()
        assert p.locator("[data-invite-billet='Dorian']").count() == 0 and p.locator("[data-invite-billet]").count() == 3
        p.wait_for_timeout(1500)
        avant = p.evaluate("window.__DESSINS")
        p.wait_for_timeout(7500)                                # la soirée ouverte est relue 2 ou 3 fois
        assert p.evaluate("window.__DESSINS") == avant
        pc.verifier("inviter-stable")
    finally:
        pc.contexte.close()


def test_billet_titre_et_prenom_trop_longs_et_image_impossible(serveur, navigateur, api, lieux):
    connecter(api)
    long_nom = "Grande soirée de gala annuelle du fan-club international des amateurs de refrains entêtants et de paillettes"
    sid = api.post("/api/soirees", json={"concours": "Eurovision", "annee": 2014, "emission": "finale", "nom": long_nom,
                                         "date": "2027-05-01"}).json()["id"]
    i = api.post("/api/invites", json={"prenom": "Maximilien-Alexandre de la Tour d'Auvergne-Lauraguais"}).json()["id"]
    assert api.put(f"/api/soirees/{sid}/attendus", json={"invites": [i]}).status_code == 200
    lien = api.get(f"/api/soirees/{sid}").json()["lien"]
    pc = Ecran(navigateur, PC)
    try:
        p = ouvrir(pc, serveur, sid)
        img = billet(p)
        assert img.size == (1080, 1500) and decoder(img) == lien
        pc.verifier("inviter-long")
        # le premier du mois s'écrit « 1er », comme dans le message
        assert "samedi 1er mai 2027" in p.locator("[data-message-invitation]").input_value()
    finally:
        pc.contexte.close()
    # toBlob qui échoue : une erreur visible, pas de fichier vide
    pc = Ecran(navigateur, PC)
    pc.contexte.add_init_script("HTMLCanvasElement.prototype.toBlob = function (cb) { cb(null) }")
    try:
        p = ouvrir(pc, serveur, sid)
        p.get_by_role("alert").filter(has_text="L'image n'a pas pu être fabriquée").wait_for()
        assert p.locator("[data-telecharger-image]").is_disabled()
    finally:
        pc.contexte.close()


def test_a_traiter_tuiles_lisibles(serveur, navigateur, api):
    """Les tuiles d'À traiter gardent leur propre rendu de sélection (data-selection="propre") : icône, nombre et aide lisibles."""
    connecter(api)
    sid = api.post("/api/soirees", json={"concours": "Eurovision", "annee": 2027, "emission": "finale", "nom": "Finale à traiter 134"}).json()["id"]
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET etat='devoilee' WHERE id=?", (sid,))
    pc = Ecran(navigateur, PC)
    try:
        p = pc.page
        p.goto(serveur + "/#/a-traiter")
        p.get_by_label("Mot de passe").fill(MOT_DE_PASSE)
        p.get_by_role("button", name="Se connecter").click()
        p.locator("#a-cloturer").wait_for(timeout=10000)
        assert p.locator("#a-cloturer").get_attribute("data-selection") == "propre"
        for etat in ("true", "false"):
            p.evaluate("(e) => document.querySelector('#a-cloturer').setAttribute('aria-pressed', e)", etat)
            mesures = p.evaluate(LUMINANCE, "#a-cloturer span, #a-cloturer svg")
            assert len(mesures) >= 3 and all(m["contraste"] >= 4.5 for m in mesures), (etat, mesures)
        pc.verifier("a-traiter-tuiles")
    finally:
        pc.contexte.close()
