"""1.34.1 : IA du PC par le Wi-Fi, puis par le câble seulement si la connexion échoue."""
import asyncio
import dataclasses

import httpx
import pytest

from app import ia_adresses, invitation, main

WIFI, CABLE = "http://pc-wifi:11434", "http://pc-cable:11434"


@pytest.fixture
def reseau(monkeypatch):
    ia_adresses._memoire.clear()
    pannes: dict = {}                     # hôte ou (hôte, chemin) -> exception ou code HTTP
    appels: list[tuple[str, str]] = []

    def repondre(requete):
        cle = (requete.url.host, requete.url.path)
        appels.append(cle)
        panne = pannes.get(cle) or pannes.get(requete.url.host)
        if isinstance(panne, Exception):
            raise panne
        if panne:
            return httpx.Response(panne, request=requete)
        if requete.url.path == "/api/tags":
            return httpx.Response(200, json={"models": [{"name": "modele-essai"}]}, request=requete)
        return httpx.Response(200, json={"message": {"content": "Bonsoir"}}, request=requete)

    Vrai = httpx.AsyncClient

    class Faux(Vrai):
        def __init__(self, **kw):
            super().__init__(transport=httpx.MockTransport(repondre), **kw)

    monkeypatch.setattr(invitation.httpx, "AsyncClient", Faux)
    monkeypatch.setattr(main.httpx, "get", lambda url, **kw: repondre(httpx.Request("GET", url)))
    yield pannes, appels
    ia_adresses._memoire.clear()


def demander():
    return asyncio.run(invitation.appeler_ollama(WIFI, "modele-essai", "consigne", 5, CABLE))


def test_principale_ok_secours_jamais_appelee(reseau):
    _, appels = reseau
    assert demander() == "Bonsoir" and {h for h, _ in appels} == {"pc-wifi"}


@pytest.mark.parametrize("panne", [httpx.ConnectError("[Errno 113] No route to host"), httpx.ConnectTimeout("t")])
def test_principale_coupee_puis_memoire(reseau, panne):
    pannes, appels = reseau
    pannes["pc-wifi"] = panne
    assert demander() == "Bonsoir"
    assert appels == [("pc-wifi", "/api/tags"), ("pc-cable", "/api/tags"), ("pc-cable", "/api/chat")]
    appels.clear()
    demander()
    assert {h for h, _ in appels} == {"pc-cable"}


@pytest.mark.parametrize("panne", [500, httpx.ReadTimeout("lent")])
def test_erreur_http_ou_generation_lente_sans_secours(reseau, panne):
    pannes, appels = reseau
    pannes[("pc-wifi", "/api/chat")] = panne
    with pytest.raises(httpx.HTTPError):
        demander()
    assert appels == [("pc-wifi", "/api/tags"), ("pc-wifi", "/api/chat")]


def test_les_deux_coupees_et_verifier(reseau, client):
    pannes, _ = reseau
    main.ETAT["cfg"] = dataclasses.replace(main.cfg(), ollama_url=WIFI, ollama_url_secours=CABLE, ollama_modele="modele-essai")
    assert main._essai_ia_du_pc() == (True, "Le PC répond et le modèle réglé y est, par le Wi-Fi.")
    pannes["pc-wifi"] = httpx.ConnectError("[Errno 113] No route to host")
    assert main._essai_ia_du_pc() == (True, "Le PC répond et le modèle réglé y est, par le câble (secours).")
    pannes["pc-cable"] = pannes["pc-wifi"]
    ok, detail = main._essai_ia_du_pc()
    assert not ok and detail == "PC injoignable par le Wi-Fi ni par le câble ([Errno 113] No route to host)."
    with pytest.raises(ia_adresses.DeuxCoupees):
        demander()
