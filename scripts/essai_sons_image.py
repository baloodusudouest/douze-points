"""1.34.2 : la mise au niveau des sons essayée avec le ffmpeg de l'image Docker (lancé par docker.yml, avant la publication).

Des sons fabriqués, courts et longs, passent par app/sons.py ; un échec arrête la publication. L'ancienne correction
(`loudnorm`) est aussi essayée sur chaque durée, pour information : son résultat est écrit au journal du contrôle.
"""
import subprocess
import tempfile
from pathlib import Path

from app import sons

print(subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True).stdout.splitlines()[0])
rates = 0
with tempfile.TemporaryDirectory() as d:
    for duree in (0.25, 0.5, 1.0, 2.3, 3.2, 4.0, 13.0):
        entree, sortie = Path(d) / "e.wav", Path(d) / "s.m4a"
        subprocess.run(["ffmpeg", "-nostdin", "-y", "-f", "lavfi", "-i", f"sine=frequency=440:duration={duree}:sample_rate=48000",
                        "-af", "tremolo=f=3:d=0.5,volume=-20dB", str(entree)], check=True, capture_output=True)
        if duree >= sons.COURT_S:
            m = sons.mesurer(entree)
            try:
                sons._ecrire(entree, sortie, f"loudnorm=I=-16:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
                             f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
                print(f"{duree} s : loudnorm accepté")
            except sons.SonIllisible:
                print(f"{duree} s : loudnorm REFUSÉ (ancienne méthode)")
        try:
            print(f"{duree} s : {sons.niveler(entree, sortie)}, crête {sons._crete(sortie)} dB")
        except sons.SonIllisible as e:
            rates += 1
            print(f"{duree} s : ÉCHEC, {e}")
raise SystemExit(1 if rates else 0)
