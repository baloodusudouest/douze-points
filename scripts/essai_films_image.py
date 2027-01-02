"""1.84 : l'assemblage des films du mode d'emploi essayé avec le ffmpeg de l'image Docker (lancé par docker.yml, avant la publication).

Un film fabriqué (1920 × 1080, quatre groupes) passe par app/assemblage.py. L'encodeur de l'image doit écrire les en-têtes des films livrés (sinon
chaque film serait refait en entier sur le NAS), et la durée d'un passage est écrite au journal du contrôle."""
import subprocess
import tempfile
import time
from pathlib import Path

import cv2
import numpy as np

from app import assemblage, montage

print(subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True).stdout.splitlines()[0], flush=True)
with tempfile.TemporaryDirectory() as dossier:
    d = Path(dossier)
    film, sortie = d / "film.mp4", d / "sortie.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "1920x1080", "-r", "30", "-i", "-", "-f", "lavfi", "-t", "4", "-i", "sine=440",
                    "-vf", assemblage.COULEURS, *assemblage.X264, "-crf", "19", "-c:a", "aac", str(film)], input=np.full((1080, 1920, 3), 90, np.uint8).tobytes() * 120, check=True)
    entetes = assemblage._reglage(assemblage._flux(film)).hex()
    douze = cv2.imencode(".webp", np.dstack([np.full((300, 600, 3), (0, 255, 0), np.uint8), np.full((300, 600), 255, np.uint8)]))[1].tobytes()
    assemblage.etiqueter(film, {"version": 1, "sorte": "film", "emission": "finale", "decor": "", "nom": "Essai", "images": 120, "fps": 30, "largeur": 1920, "hauteur": 1080,
                                "douze": {"rapport": 0.5, "lueurs": [[[255, 255, 255], 0.8, 22]], "places": {str(n): [[900, 0, 0, 900, 960, 540, 1, 0]] for n in range(60, 90)}}}, {"douze.webp": douze})
    debut = time.monotonic()
    bilan = assemblage.assembler(film, "essai", sortie, d / "passages", None, None)
    print(f"Assemblé en {time.monotonic() - debut:.1f} s : {bilan}", flush=True)
    lu = montage.decrire(sortie)
    assert bilan == {"refaits": 1, "gardes": 0, "groupes": 1}, "un seul groupe était à refaire"
    assert abs(lu["duree"] - 4) < 0.1 and lu["son"], lu
    assert entetes == assemblage.ENTETES, f"en-têtes différents de ceux des films livrés : {entetes}"
