"""1.72.1 : rend dans Chromium les bruitages du dévoilement (cloche des points, feutre) et les range dans app/bruits/, pour la vidéo de
l'album (app/bruitages.py). À relancer si `cloche` ou le feutre changent dans frontend/src/lib/sons.js.

Usage : python3 scripts/fabriquer_bruitages.py   (playwright et ffmpeg installés)"""
from __future__ import annotations

import base64
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from scripts.mesurer_sons import ENTREE, TAUX  # noqa: E402

DUREES = {**{f"cloche-{i}": 1.2 for i in range(7)}, "cloche-vide": 1.2, "cloche-douze": 1.8, "feutre": 3.5}

if __name__ == "__main__":
    from playwright.sync_api import sync_playwright
    module = (RACINE / "frontend/src/lib/sons.js").read_text(encoding="utf-8") + "\nwindow.__sons = { rendreHorsLigne }\n"
    with sync_playwright() as p:
        nav = p.chromium.launch(executable_path=sys.argv[1] if len(sys.argv) > 1 else None)
        page = nav.new_page()
        page.set_content("<!doctype html><title>bruitages</title>")
        page.add_script_tag(content=module, type="module")
        page.wait_for_function("() => !!window.__sons")
        for nom, secondes in DUREES.items():
            brut = base64.b64decode(page.evaluate(ENTREE, [nom, secondes, TAUX, False]))
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", str(TAUX), "-ac", "2", "-i", "-", "-af", "pan=mono|c0=c0",
                            "-c:a", "libopus", "-b:a", "96k", str(RACINE / "app/bruits" / f"{nom}.ogg")], input=brut, check=True)
        nav.close()
