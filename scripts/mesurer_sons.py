"""1.21 : mesure le niveau (LUFS intégrés) de chaque son fabriqué par l'appli (frontend/src/lib/sons.js).

Chaque son est rendu hors ligne dans Chromium (OfflineAudioContext, aucun haut-parleur), puis mesuré par ffmpeg
(loudnorm, comme les fichiers de l'hôte au dépôt). Sans argument : la mesure brute (calage coupé) et la table CALAGE à
recopier dans sons.js pour amener chaque son à −16 LUFS. tests/test_calage_sons_121.py remesure avec le calage.

Usage : python3 scripts/mesurer_sons.py   (playwright et ffmpeg installés)
"""
from __future__ import annotations

import base64
import sys
import tempfile
import wave
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from app import sons as niveau  # noqa: E402

DUREES = {"attente": 20, "chant": 18, "tambour": 20, "ouverture": 14, "fanfare": 7, "applaudissements": 7, "depasse": 5}
TAUX = 48000

ENTREE = """
async (args) => {
  const [nom, secondes, taux, calage] = args
  const [g, d] = await window.__sons.rendreHorsLigne(nom, secondes, taux, { calage })
  const n = g.length, pcm = new Int16Array(n * 2)
  for (let i = 0; i < n; i++) {
    pcm[2 * i] = Math.max(-1, Math.min(1, g[i])) * 32767
    pcm[2 * i + 1] = Math.max(-1, Math.min(1, d[i])) * 32767
  }
  const octets = new Uint8Array(pcm.buffer)
  let texte = ''
  for (let i = 0; i < octets.length; i += 0x8000) texte += String.fromCharCode.apply(null, octets.subarray(i, i + 0x8000))
  return btoa(texte)
}
"""


def noms_fabriques() -> list[str]:
    source = (RACINE / "frontend/src/lib/sons.js").read_text(encoding="utf-8")
    debut = source.index("export const CALAGE = {")
    bloc = source[debut:source.index("}", debut)]
    return [x.split(":")[0].strip() for x in bloc.split("{", 1)[1].replace("\n", " ").split(",") if ":" in x]


def mesurer(calage: bool = True, page=None) -> dict[str, float]:
    """{nom: LUFS} pour chaque son fabriqué. `page` : une page Playwright déjà ouverte (sinon Chromium est lancé)."""
    source = (RACINE / "frontend/src/lib/sons.js").read_text(encoding="utf-8")
    module = source + "\nwindow.__sons = { rendreHorsLigne }\n"
    if page is None:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            nav = p.chromium.launch()
            try:
                return mesurer(calage, nav.new_page())
            finally:
                nav.close()
    page.set_content("<!doctype html><title>mesure</title>")
    page.add_script_tag(content=module, type="module")
    page.wait_for_function("() => !!window.__sons")
    sortie = {}
    with tempfile.TemporaryDirectory() as dossier:
        for nom in noms_fabriques():
            secondes = DUREES.get(nom, 4)
            brut = base64.b64decode(page.evaluate(ENTREE, [nom, secondes, TAUX, calage]))
            chemin = Path(dossier) / f"{nom}.wav"
            with wave.open(str(chemin), "wb") as w:
                w.setnchannels(2)
                w.setsampwidth(2)
                w.setframerate(TAUX)
                w.writeframes(brut)
            sortie[nom] = round(niveau.mesure_i(chemin), 1)
    return sortie


if __name__ == "__main__":
    brut = mesurer(calage=False)
    print("Mesure brute (LUFS) :", brut)
    print("CALAGE à recopier dans frontend/src/lib/sons.js :")
    print("{ " + ", ".join(f"{k}: {round(niveau.CIBLE_I - v, 1)}" for k, v in brut.items()) + " }")
