"""1.30 à l'écran (PC et iPhone) : l'hymne seule ouverture (« La Terre la nuit » en sommeil : pas de choix, pas de
fond de carte, l'explication repliée en bas de Réglages, l'avertissement « hymne manquant » dans Réglages et À
traiter), l'export de la configuration puis son import (différences vues, puis appliquées)."""
from __future__ import annotations

import dataclasses

import pytest

from app import main
from tests.test_ecrans import playwright  # noqa: F401
from tests.test_ecrans import MOT_DE_PASSE, PC, Ecran, enregistrer_bloc, navigateur, serveur  # noqa: F401

IPHONE = {"width": 390, "height": 844}


@pytest.fixture()
def sans_terre():
    avant = main.ETAT["cfg"]
    main.ETAT["cfg"] = dataclasses.replace(avant, terre_en_choix=False)
    yield
    main.ETAT["cfg"] = avant


def connecter_page(p, serveur):
    p.goto(serveur)
    p.get_by_role("button", name="Passer l'ouverture").click()
    p.get_by_label("Mot de passe").fill(MOT_DE_PASSE)
    p.get_by_role("button", name="Se connecter").click()
    p.get_by_role("heading", name="Nouvelle soirée").wait_for()


@pytest.mark.parametrize("taille, nom", [(PC, "pc"), (IPHONE, "tel")])
def test_130_reglages_hymne_seul(serveur, navigateur, sans_terre, taille, nom):
    e = Ecran(navigateur, taille)
    p = e.page
    try:
        connecter_page(p, serveur)
        p.goto(f"{serveur}/#/a-traiter")
        p.locator("[data-hymne-manquant]").wait_for()
        e.verifier(f"{nom}-130-a-traiter-hymne-manquant")
        p.goto(f"{serveur}/#/habillage/sons")
        p.locator("[data-hymne-manquant]").wait_for()
        assert p.locator("[data-fond-carte]").count() == 0
        assert p.locator('input[name="style-ouverture"]').count() == 0
        p.locator("[data-decalage-hymne]").wait_for()
        p.locator("[data-hymne-manquant]").scroll_into_view_if_needed()
        e.verifier(f"{nom}-130-ouverture-hymne-seul")
        p.goto(f"{serveur}/#/reglages")
        resume = p.locator("[data-terre-en-sommeil] summary")
        resume.scroll_into_view_if_needed()
        resume.click()
        p.get_by_text("DOUZE_POINTS_TERRE_EN_CHOIX=1").wait_for()
        e.verifier(f"{nom}-130-remettre-la-terre")
    finally:
        e.contexte.close()


def test_130_exporter_puis_importer(serveur, navigateur, tmp_path):
    e = Ecran(navigateur, PC)
    p = e.page
    try:
        connecter_page(p, serveur)
        p.goto(f"{serveur}/#/reglages")
        p.locator("[data-exporter-config]").wait_for()
        with p.expect_download() as tele:
            p.locator("[data-exporter-config]").click()
        fichier = tmp_path / tele.value.suggested_filename
        tele.value.save_as(fichier)
        assert fichier.name.startswith("douze-points-configuration-") and fichier.stat().st_size > 100
        # un réglage change ici, puis l'import le remet
        p.goto(f"{serveur}/#/habillage/sons")
        p.wait_for_function("!document.querySelector('input[type=range]').disabled")
        assert p.get_by_label("Volume des sons").input_value() == "70"
        p.get_by_label("Volume des sons").fill("25")
        enregistrer_bloc(p, "sons")
        p.goto(f"{serveur}/#/reglages")
        p.locator("[data-importer-config]").set_input_files(str(fichier))
        p.locator("[data-import-vu]").wait_for()
        assert "Volume des sons" in p.locator("[data-import-vu]").inner_text()
        p.locator("[data-import-vu]").scroll_into_view_if_needed()
        e.verifier("pc-130-import-vu")
        p.locator("[data-appliquer-import]").click()
        p.locator("[data-import-message]").filter(has_text="Importé").wait_for()
        e.verifier("pc-130-import-fait")
        p.goto(f"{serveur}/#/habillage/sons")
        playwright.expect(p.get_by_label("Volume des sons")).to_have_value("70")
    finally:
        e.contexte.close()
