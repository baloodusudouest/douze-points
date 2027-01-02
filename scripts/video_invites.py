"""1.85 : filme les écrans des invités pour la vidéo jointe à l'invitation (frontend/public/invitation/<écran de note>.mp4) : 1080 × 1920, sans son.
La vraie page du téléphone et ses films (lib/filmInvite.js), avec la soirée inventée. Le temps est tenu image par image : rien ne saute, même sur un
ordinateur lent. Depuis la racine, l'interface construite :
    [ECRANS=fusion,onglets,historique] [SORTIE=<dossier>] python -m pytest -s scripts/video_invites.py -p no:cacheprovider"""
import base64
import io
import os
import pathlib
import re
import subprocess

import pytest
from PIL import Image, ImageDraw

from tests.conftest import connecter
from tests.test_ecrans import navigateur, serveur  # noqa: F401
from tests.test_ecrans_141 import api, entrer  # noqa: F401

SORTIE = pathlib.Path(os.environ.get("SORTIE", "frontend/public/invitation"))
ECRANS = os.environ.get("ECRANS", "fusion,onglets,historique").split(",")
L, H, LT, HT, FPS = 1080, 1920, 390, 700, 30
K = 1.96                                                     # le téléphone : 764 × 1372
X, Y = (L - round(LT * K)) // 2, 462
PAS = 1000 / FPS
# la page avance d'une image : les minuteurs et `requestAnimationFrame` par l'horloge de Playwright, les animations CSS ici ; un défilement doux devient le nôtre
TEMPS = """(() => { Element.prototype.scrollIntoView = function (o = {}) { const b = this.closest('ol, .texte, [data-corps]') && null
    let e = this.parentElement; while (e && !(e.scrollHeight > e.clientHeight + 2 && /auto|scroll/.test(getComputedStyle(e).overflowY))) e = e.parentElement
    const c = e || document.scrollingElement, r = this.getBoundingClientRect(), v = e ? e.getBoundingClientRect() : { top: 0, bottom: innerHeight }
    const bas = e ? 0 : 90, de = r.top < v.top ? r.top - v.top - 12 : r.bottom > v.bottom - bas ? r.bottom - v.bottom + bas + 12 : 0
    if (!de) return; const a = c.scrollTop; let u = 0; const t = () => { u = Math.min(1, u + 1 / 14); c.scrollTop = a + de * u * u * (3 - 2 * u); if (u < 1) requestAnimationFrame(t) }; requestAnimationFrame(t) }
  window.__avancer = (ms) => { for (const a of document.getAnimations()) { if (a.__t === undefined) { a.__t = 0; try { a.pause() } catch { continue } }
      a.__t += ms; const f = a.effect?.getComputedTiming().endTime; if (Number.isFinite(f) && a.__t >= f) { try { a.finish() } catch { a.cancel() } } else a.currentTime = a.__t } } })()"""
CARTE = """([titre, dit, k, n, grand]) => { document.body.innerHTML = `<div id="c" style="position:fixed;inset:0;background:radial-gradient(ellipse 90% 60% at 50% 18%,#4a1638 0%,#1b0d17 55%,#0c0a09 100%);color:#f2ece2;font-family:Inter Variable,Inter,sans-serif;display:flex;flex-direction:column;${grand ? 'justify-content:center' : 'padding-top:96px'};align-items:center;text-align:center">
   <p style="margin:0 90px;font-size:${grand ? 104 : 62}px;font-weight:${grand ? 650 : 650};line-height:1.12;letter-spacing:-.01em;text-wrap:balance">${titre}</p>
   <p style="margin:${grand ? 44 : 26}px 100px 0;font-size:${grand ? 50 : 42}px;line-height:1.35;color:#d9cdbf;text-wrap:balance">${dit}</p>
   ${n ? `<div style="position:absolute;bottom:34px;display:flex;gap:14px">${Array.from({ length: n }, (_, i) => `<span style="width:${i === k ? 44 : 14}px;height:14px;border-radius:9px;background:${i === k ? '#e5559f' : '#5b4a52'}"></span>`).join('')}</div>` : ''}</div>` }"""


def films():
    s = pathlib.Path("frontend/src/lib/filmInvite.js").read_text(encoding="utf8")
    lus = re.findall(r"\{ cle: '(\w+)', etape: '(\w+)', nom: (?:\"[^\"]*\"|'[^']*'), dit: (\"[^\"]*\"|'[^']*')", s)
    return [(c, e, d[1:-1]) for c, e, d in lus]


NOMS = {"noter": "Note chaque chanson", "commentaire": "Écris un mot signé", "paroles": "Lis les paroles", "infos": "Découvre l'artiste", "decor": "Repère les clins d'œil",
        "classement": "Range ton classement", "envoyer": "Envoie-le", "jumeaux": "Trouve ton jumeau de vote", "explorer": "Lis toutes les notes"}


@pytest.mark.parametrize("ecran", ECRANS)
def test_filmer(serveur, navigateur, api, ecran):  # noqa: F811
    SORTIE.mkdir(parents=True, exist_ok=True)
    connecter(api)
    assert api.put("/api/reglages", json={"ecran_note": ecran}).status_code == 200
    liste = films()
    assert len(liste) == len(NOMS)
    cartes = navigateur.new_context(viewport={"width": L, "height": H}).new_page()
    entrer(cartes, f"{serveur}/")

    def carte(*a):
        cartes.evaluate(CARTE, list(a))
        return Image.open(io.BytesIO(cartes.screenshot())).convert("RGB")
    encodeur = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{L}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "25",
                                 "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.1", "-vf", "scale=in_range=pc:out_range=tv:out_color_matrix=bt709", "-colorspace", "bt709", "-color_primaries", "bt709",
                                 "-color_trc", "bt709", "-movflags", "+faststart", str(SORTIE / f"{ecran}.mp4")], stdin=subprocess.PIPE)
    dernier = None

    def mettre(im, fois=1, fondu=0):
        nonlocal dernier
        for k in range(fondu):
            encodeur.stdin.write(Image.blend(dernier, im, (k + 1) / (fondu + 1)).tobytes())
        for _ in range(fois):
            encodeur.stdin.write(im.tobytes())
        dernier = im
    masque = Image.new("L", (round(LT * K) * 2, round(HT * K) * 2), 0)
    ImageDraw.Draw(masque).rounded_rectangle((0, 0, masque.width - 1, masque.height - 1), 92, fill=255)
    masque = masque.resize((round(LT * K), round(HT * K)), Image.LANCZOS)
    mettre(carte("12 points, la soirée", "Voici ce que tu feras sur ton téléphone", 0, 0, True), 66)
    for i, (cle, etape, dit) in enumerate(liste):
        c = navigateur.new_context(viewport={"width": LT, "height": HT}, device_scale_factor=K, has_touch=True, is_mobile=True, locale="fr-FR", storage_state=cartes.context.storage_state())
        c.add_init_script(TEMPS)
        p = c.new_page()
        p.clock.install(time=1_000_000)
        p.clock.pause_at(1_001_000)          # l'heure n'avance plus que par `run_for`
        fini = []
        p.expose_function("__fini", lambda: fini.append(1))
        p.add_init_script("addEventListener('message', (e) => { if (e.data?.filmFini) window.__fini() })")
        p.goto(f"{serveur}/#/tele?invite={etape}&film={cle}")
        fond = carte(NOMS[cle], dit, i, len(liste), False)
        d = ImageDraw.Draw(fond)
        d.rounded_rectangle((X - 16, Y - 16, X + masque.width + 15, Y + masque.height + 15), 106, fill="#2f2a26", outline="#5a5048", width=2)
        cdp = c.new_cdp_session(p)
        n = vues = 0
        while not fini and n < 3000:
            p.clock.run_for(34 if n % 3 == 2 else 33)
            p.evaluate(f"__avancer({PAS})")
            la = vues or p.evaluate("!!document.querySelector('.doigt-film')")
            if la:
                im = Image.open(io.BytesIO(base64.b64decode(cdp.send("Page.captureScreenshot", {"format": "jpeg", "quality": 95})["data"]))).convert("RGB")
                if im.size != masque.size:
                    im = im.resize(masque.size, Image.LANCZOS)
                vue = fond.copy()
                vue.paste(im, (X, Y), masque)
                mettre(vue, 1, 0 if vues else 8)
                vues += 1
            else:
                p.wait_for_timeout(20)
            n += 1
        print(ecran, cle, vues, "images")
        assert fini and vues > 90, cle
        c.close()
    mettre(carte("À toi de jouer !", "Ton lien est dans l'invitation. Ouvre-le le soir venu.", 0, 0, True), 84, 8)
    encodeur.stdin.close()
    assert encodeur.wait() == 0
    print(ecran, (SORTIE / f"{ecran}.mp4").stat().st_size // 1000, "ko")
