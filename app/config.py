"""Réglages lus dans l'environnement du conteneur. Aucune valeur personnelle dans le code.

1.2 : seuls restent ici ce qui tient à l'installation (mot de passe et jeton communs, dossier de données, adresse
de carnet dans la stack). Les réglages d'usage se changent dans l'écran Réglages (voir main.REGLAGES_DEFAUTS).
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from . import maison

APPLI = "douze-points"
NOM = "Douze points"


# 1.21 : fonds de carte des zooms de l'ouverture (OpenFreeMap : tuiles OpenStreetMap gratuites, sans clé ni compte)
TUILES = "https://tiles.openfreemap.org/styles/liberty"
# 1.26 : fond satellite de l'ouverture. France : photographies aériennes de l'IGN (BD ORTHO, Géoplateforme, Licence ouverte
# Etalab 2.0, sans clé). Monde : Sentinel-2 cloudless 2024 d'EOX (usage non commercial, crédit affiché).
SATELLITE_FRANCE = ("https://data.geopf.fr/wmts?SERVICE=WMTS&REQUEST=GetTile&VERSION=1.0.0&LAYER=ORTHOIMAGERY.ORTHOPHOTOS"
                    "&STYLE=normal&TILEMATRIXSET=PM&FORMAT=image/jpeg&TILEMATRIX={z}&TILEROW={y}&TILECOL={x}")
SATELLITE_MONDE = "https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless-2024_3857/default/g/{z}/{y}/{x}.jpg"


@dataclass(frozen=True)
class Config:
    password: str
    data: Path
    static: Path
    attente_connexion: bool = True   # délai anti-essais ; coupé dans les tests
    limite_invite: int = 240         # demandes par minute et par téléphone sur la porte invité
    carnet_url: str = ""             # carnet vu depuis le conteneur ; avec le jeton : invités choisis en tapant leur nom
    carnet_jeton: str = ""           # le jeton commun MAISON_JETON ; vide : carnet n'est pas lu
    immich_url: str = ""             # 1.6 : Immich vu depuis le conteneur (défaut http://immich_server:2283)
    immich_cle: str = ""             # 1.6 : clé d'API Immich propre à Douze points ; vide : pas d'icône photo
    tuiles: str = TUILES             # 1.21 : style MapLibre des zooms de l'ouverture (tuiles OpenStreetMap) ; vide : pas de zoom
    satellite_france: str = SATELLITE_FRANCE   # 1.26 : photos aériennes (modèle d'adresse {z}/{x}/{y})
    satellite_monde: str = SATELLITE_MONDE     # 1.26 : images satellite du monde
    # 1.30 (choix du propriétaire du 19/12/2026) : l'ouverture est l'hymne seul ; « La Terre la nuit » reste dans le code,
    # en sommeil. DOUZE_POINTS_TERRE_EN_CHOIX=1 dans la stack la remet en choix dans Réglages. Vrai par défaut ici
    # pour les tests écrits avant la 1.30 ; faux dans charger() (la vraie installation).
    terre_en_choix: bool = True
    # 1.34 : l'IA du PC (Ollama) qui rédige le message d'invitation ; l'une ou l'autre vide : pas d'IA, dix messages tout prêts
    ollama_url: str = ""             # DOUZE_POINTS_OLLAMA_URL (http://<PC>:11434, adresse fixée dans la box)
    ollama_url_secours: str = ""     # DOUZE_POINTS_OLLAMA_URL_SECOURS : le câble, si le Wi-Fi est coupé
    ollama_modele: str = ""          # DOUZE_POINTS_OLLAMA_MODELE (un modèle de texte présent sur le PC ; aucune valeur par défaut)
    # 1.33 (charte 0.17.0) : le CHANGELOG.md lu par GET /api/changelog (vide : celui de l'image, /app/CHANGELOG.md)
    changelog: Path | None = None
    # Douze points n'a pas de mode lecture seule (il écrit chez carnet, Immich et Home Assistant sans variable pour le
    # couper) : faux partout, l'annuleur du Journal l'exige tout de même (écart à décider, dit dans CHANGELOG et REPRISE)
    lecture_seule: bool = False


def charger() -> Config:
    mot_de_passe = maison.mot_de_passe()                            # 1.2 : MAISON_PASSWORD seul
    if len(mot_de_passe) < 12:
        raise SystemExit("MAISON_PASSWORD est absent ou trop court (12 caractères au moins) : "
                         "Douze points ne démarre pas.")
    return Config(
        password=mot_de_passe,
        data=Path(os.environ.get("DOUZE_POINTS_DATA", "/data")),
        static=Path(__file__).parent / "static",
        carnet_url=os.environ.get("DOUZE_POINTS_CARNET_URL", "").strip().rstrip("/"),
        carnet_jeton=maison.jeton_a_envoyer(),                      # 1.2 : MAISON_JETON seul
        immich_url=os.environ.get("DOUZE_POINTS_IMMICH_URL", "http://immich_server:2283").strip().rstrip("/"),
        immich_cle=os.environ.get("DOUZE_POINTS_IMMICH_CLE", "").strip(),
        tuiles=os.environ.get("DOUZE_POINTS_TUILES", TUILES).strip(),
        satellite_france=os.environ.get("DOUZE_POINTS_SATELLITE_FRANCE", SATELLITE_FRANCE).strip(),
        satellite_monde=os.environ.get("DOUZE_POINTS_SATELLITE_MONDE", SATELLITE_MONDE).strip(),
        ollama_url=os.environ.get("DOUZE_POINTS_OLLAMA_URL", "").strip().rstrip("/"),
        ollama_url_secours=os.environ.get("DOUZE_POINTS_OLLAMA_URL_SECOURS", "").strip().rstrip("/"),
        ollama_modele=os.environ.get("DOUZE_POINTS_OLLAMA_MODELE", "").strip(),
        terre_en_choix=os.environ.get("DOUZE_POINTS_TERRE_EN_CHOIX", "").strip().lower() in ("1", "oui", "true", "vrai"),
    )
