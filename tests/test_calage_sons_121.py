"""1.21 : les sons fabriqués par l'appli (lib/sons.js) sonnent au niveau des fichiers de l'hôte (−16 LUFS ± 1,5 LU),
sans saturer (crête ≤ 0 dBFS). Rendu hors ligne dans Chromium, mesure ffmpeg (scripts/mesurer_sons.py)."""
from __future__ import annotations

import importlib.util
import shutil
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
playwright = pytest.importorskip("playwright.sync_api")
pytestmark = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg absent")


def _module():
    spec = importlib.util.spec_from_file_location("mesurer_sons", RACINE / "scripts/mesurer_sons.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_chaque_son_fabrique_au_niveau():
    m = _module()
    with playwright.sync_playwright() as p:
        try:
            nav = p.chromium.launch()
        except Exception as e:
            pytest.skip(f"pas de navigateur : {e}")
        try:
            page = nav.new_page()
            niveaux = m.mesurer(calage=True, page=page)
            cretes = page.evaluate("""async (noms) => {
              const sortie = {}
              for (const [nom, s] of noms) {
                const [g, d] = await window.__sons.rendreHorsLigne(nom, s, 48000, { calage: true })
                let c = 0
                for (let i = 0; i < g.length; i++) c = Math.max(c, Math.abs(g[i]), Math.abs(d[i]))
                sortie[nom] = c
              }
              return sortie
            }""", [[n, m.DUREES.get(n, 4)] for n in m.noms_fabriques()])
        finally:
            nav.close()
    ecarts = {nom: v for nom, v in niveaux.items() if abs(v - (-16.0)) > 1.5}
    assert not ecarts, f"sons hors du niveau : {ecarts} (relancer scripts/mesurer_sons.py et recopier CALAGE)"
    saturent = {nom: c for nom, c in cretes.items() if c > 1.0}
    assert not saturent, saturent
