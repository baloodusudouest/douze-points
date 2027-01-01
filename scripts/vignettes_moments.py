"""1.82 : fabrique les vignettes des moments (Habillage › Le déroulé) : les vrais écrans, avec la soirée inventée. Reprend où il s'est arrêté.
Depuis la racine, l'interface construite : [VIGNETTES=<dossier>] [DECORS=lot-et-garonne,2027-burgas] python -m pytest scripts/vignettes_moments.py -p no:cacheprovider"""
import io, json, os, pathlib
import numpy as np
import pytest
from PIL import Image
from tests.test_ecrans import serveur, navigateur, Ecran  # noqa
from tests.test_ecrans_141 import api, entrer  # noqa
from tests.conftest import connecter
SEULS = [x for x in os.environ.get('MOMENTS', '').split(',') if x]          # refaire quelques moments seulement
T = {'accueil': (2, 3), 'arrivee': (3, 7), 'titre': (7, 7), 'defile': (8, 5), 'invites': (10, 8), 'ensemble': (11, 4.5), 'douze': (12, 4), 'stop': (15, 4), 'jury': (16, 5), 'public': (17, 8),
     'compte': (18, 2.5), 'remontee': (19, 9), 'vainqueur': (20, 3), 'podium': (21, 7), 'notre-pays': (22, 5), 'jumeaux': (24, 10.5)}
R = pathlib.Path(os.environ.get('VIGNETTES', 'frontend/public/moments'))
def ordre(f): return (f.stem.endswith('-photo'), f.stem.endswith('-3d'), f.stem)
TOUS = ['coeurs'] + [f.stem for f in sorted(pathlib.Path('app/habillages').glob('*.json'), key=ordre)]
CHOIX = os.environ.get('DECORS', '').split(',') if os.environ.get('DECORS') else TOUS
def ressemble(im):
    g = np.asarray(im.convert('L')).astype(float)
    return max(np.corrcoef(g.ravel(), np.asarray(m).astype(float).ravel())[0, 1] * g.std() for m in MODELES) if g.std() > 4 else 0
def _modele(k):
    a = Image.open('frontend/public/gabarits/12-gabarit.png').convert('RGB').getchannel('R'); f = Image.new('L', (480, 270))
    b = a.resize((round(480 * k), round(320 * k))); f.paste(b, ((480 - b.width) // 2, (270 - b.height) // 2 - 12)); return f
MODELES = [_modele(k) for k in (0.7, 0.85, 1.0)]
@pytest.mark.parametrize('D', CHOIX)
def test_v(serveur, navigateur, api, D):
    ici = R / D
    if not SEULS and len(list(ici.glob('*.webp'))) == len(T): return
    connecter(api); ici.mkdir(parents=True, exist_ok=True)
    d = None if D == 'coeurs' else json.load(open(f'app/habillages/{D}.json'))
    e = Ecran(navigateur, {'width': 1280, 'height': 720}); p = e.page; entrer(p, f'{serveur}/'); p.wait_for_timeout(1000)
    p.evaluate("""([d,D])=>{document.body.innerHTML='<iframe style="position:fixed;inset:0;width:1280px;height:720px;border:0;z-index:99"></iframe>';
      const f=document.querySelector('iframe'); window.__n=-1;
      addEventListener('message',(ev)=>{const m=ev.data?.visite; if(!m)return; if(m.pret)f.contentWindow.postMessage({visite:{ecran:2,fois:0,habillage:d?{id:D,donnees:d}:null}},location.origin); if(Number.isInteger(m.ecran))window.__n=m.ecran});
      f.src='/#/tele?visite=1'}""", [d, D])
    p.wait_for_function('window.__n>=0', timeout=60000); p.wait_for_timeout(3000)
    p.evaluate("document.querySelector('iframe').contentWindow.postMessage({visite:{tenir:true}},location.origin)")          # jamais l'écran suivant, même sur un ordinateur lent
    for k, (n, (i, s)) in enumerate(T.items(), 1):
        if SEULS and n not in SEULS: continue
        p.evaluate("([i,k])=>document.querySelector('iframe').contentWindow.postMessage({visite:{aller:i,fois:k}},location.origin)", [i, k])
        photo = lambda: Image.open(io.BytesIO(p.screenshot(timeout=90000))).convert('RGB').resize((480, 270), Image.LANCZOS)  # noqa: E731
        if n == 'douze':          # le 12 se construit et s'éteint : on garde l'image qui lui ressemble le plus
            im = max((photo() for _ in range(14) if not p.wait_for_timeout(450)), key=ressemble)
        else:
            p.wait_for_timeout(int(s * 1000)); im = photo()
        im.save(ici / f'{n}.webp', quality=62, method=6)
    e.contexte.close()
