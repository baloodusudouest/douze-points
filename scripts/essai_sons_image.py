"""1.34.2 : la mise au niveau des sons essayée avec le ffmpeg de l'image Docker (lancé par docker.yml, avant la publication).

Des sons fabriqués, courts et longs, doux ou à fortes pointes (deux coups graves, comme un battement de cœur), en wav et mp3, passent par app/sons.py ; un échec arrête la publication. L'ancienne correction
(`loudnorm`) est aussi essayée sur chaque durée, pour information : son résultat est écrit au journal du contrôle.
"""
import logging
import subprocess
import tempfile
from pathlib import Path

from app import sons

logging.basicConfig(level=logging.WARNING, format="      %(message)s")
COUP = "exp(-14*mod(t,0.5))*sin(2*PI*78*t)"
SOURCES = {"doux": "0.06*sin(2*PI*440*t)*(0.75+0.25*sin(2*PI*3*t))", "coups": f"0.9*{COUP}*lt(t,1)",
           "plein": f"0.98*{COUP}+0.02*sin(2*PI*900*t)"}
print(subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True).stdout.splitlines()[0], flush=True)
rates = 0
with tempfile.TemporaryDirectory() as d:
    for sorte, formule in SOURCES.items():
        for ext, codec in (("wav", []), ("mp3", ["-c:a", "libmp3lame", "-b:a", "256k"])):
            for duree in (0.25, 0.5, 1.0, 2.3, 3.2, 4.0, 13.0):
                entree, sortie = Path(d) / f"e.{ext}", Path(d) / "s.m4a"
                subprocess.run(["ffmpeg", "-nostdin", "-y", "-f", "lavfi", "-i", f"aevalsrc='{formule}|{formule}':d={duree}:s=48000",
                                *codec, str(entree)], check=True, capture_output=True)
                ancienne = "-"
                if duree >= sons.COURT_S:
                    m = sons.mesurer(entree)
                    try:
                        sons._ecrire(entree, sortie, f"loudnorm=I=-16:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
                                     f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
                        ancienne = "acceptée"
                    except sons.SonIllisible:
                        ancienne = "REFUSÉE"
                try:
                    r = sons.niveler(entree, sortie)
                    print(f"{sorte} {ext} {duree} s : ancienne méthode {ancienne} ; {r}, crête {sons._crete(sortie)} dB", flush=True)
                except sons.SonIllisible as e:
                    rates += 1
                    print(f"{sorte} {ext} {duree} s : ancienne méthode {ancienne} ; ÉCHEC, {e}", flush=True)
raise SystemExit(1 if rates else 0)
