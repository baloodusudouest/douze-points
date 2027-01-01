"""1.58 (demande du propriétaire du 28/12/2026) : le générique déposé et l'ouverture calculée, en un seul film.

Le générique (mp4 ou webm de l'hôte) est ramené une fois au format du film tourné par le PC (WebM, même taille, mêmes images
par seconde) ; ensuite, les deux se mettent bout à bout sans rien réencoder : quelques secondes, même sur le NAS. Ce module ne
connaît ni la base ni les soirées ; tout échec lève une exception, et l'écran joue alors les deux l'un après l'autre, comme avant."""
from __future__ import annotations

import json
import os
import secrets
import subprocess
from pathlib import Path

ENCODEURS = {"vp9": ["libvpx-vp9", "-row-mt", "1"], "vp8": ["libvpx"]}
PRET_MAX_S = 3600               # le NAS est lent : un générique de quelques minutes prend plusieurs minutes, une seule fois
COLLE_MAX_S = 300


class MontageErreur(RuntimeError):
    pass


def _lancer(commande: list[str], delai: float) -> bytes:
    try:
        r = subprocess.run(commande, capture_output=True, timeout=delai, check=False)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise MontageErreur(type(e).__name__) from e
    if r.returncode:
        raise MontageErreur(r.stderr.decode("utf-8", "replace")[-400:])
    return r.stdout


def decrire(fichier: Path) -> dict:
    """{ codec, largeur, hauteur, fps, son, duree } d'une vidéo."""
    d = json.loads(_lancer(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,codec_name,width,height,r_frame_rate:format=duration",
                            "-of", "json", str(fichier)], 60))
    video = next((s for s in d.get("streams", []) if s.get("codec_type") == "video"), None)
    if not video:
        raise MontageErreur("Aucune image dans la vidéo.")
    a, _, b = str(video.get("r_frame_rate", "30/1")).partition("/")
    fps = float(a) / float(b or 1) if float(b or 1) else 30.0
    return {"codec": video["codec_name"], "largeur": int(video["width"]), "hauteur": int(video["height"]), "fps": round(fps) if 1 <= fps <= 120 else 30,
            "son": any(s.get("codec_type") == "audio" for s in d["streams"]), "duree": float(d.get("format", {}).get("duration") or 0)}


def duree(fichier: Path) -> float:
    """La durée (s) d'un son ou d'une vidéo."""
    return float(json.loads(_lancer(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(fichier)], 30)).get("format", {}).get("duration") or 0)


def image(fichier: Path, a: float = 0.0, large: int = 480) -> bytes:
    """Une image jpeg de la vidéo, à `a` secondes."""
    octets = _lancer(["ffmpeg", "-nostdin", "-v", "error", "-ss", f"{max(0.0, a):.2f}", "-i", str(fichier), "-frames:v", "1", "-vf", f"scale={large}:-2",
                      "-f", "image2pipe", "-c:v", "mjpeg", "-q:v", "5", "-"], 20)
    if not octets:
        raise MontageErreur("Aucune image.")
    return octets


def mettre_au_format(source: Path, sortie: Path, f: dict) -> None:
    """Le générique au format `f` (celui du film) : image entière, bandes noires si besoin, toujours une piste son."""
    if f["codec"] not in ENCODEURS:
        raise MontageErreur(f"Codec inattendu : {f['codec']}.")
    ici, l, h = decrire(source), f["largeur"], f["hauteur"]
    muet = [] if ici["son"] else ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
    temporaire = sortie.with_name(f".{sortie.stem}-{secrets.token_hex(4)}.webm")
    # `nice` : les autres services du NAS passent d'abord
    try:
        _lancer([*(["nice", "-n", "15"] if os.name == "posix" else []), "ffmpeg", "-nostdin", "-y", "-v", "error", "-i", str(source), *muet,
                 "-map", "0:v:0", "-map", "0:a:0" if ici["son"] else "1:a:0", "-shortest",
                 "-vf", f"scale={l}:{h}:force_original_aspect_ratio=decrease,pad={l}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={f['fps']},format=yuv420p",
                 "-c:v", *ENCODEURS[f["codec"]], "-deadline", "realtime", "-cpu-used", "8", "-b:v", "8M", "-g", str(f["fps"] * 2),
                 "-c:a", "libopus", "-b:a", "160k", "-ar", "48000", "-ac", "2", str(temporaire)], PRET_MAX_S)
        temporaire.replace(sortie)
    finally:
        temporaire.unlink(missing_ok=True)


def sonoriser(video: Path, musique: Path, sortie: Path, bruitages: Path | None = None) -> None:
    """1.72 : la vidéo du dévoilement est muette (la télé joue la musique à côté) : pour l'album, les deux ensemble, sans réencoder l'image.
    1.72.1 : `bruitages`, la piste de la cloche et du feutre (bruitages.py), par-dessus la musique, au même niveau qu'à la télé."""
    son = (["-map", "1:a:0"] if not bruitages else
           ["-i", str(bruitages), "-filter_complex", "[1:a:0]aformat=sample_rates=48000:channel_layouts=stereo[m];[2:a]pan=stereo|c0=c0|c1=c0[b];"
            "[m][b]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.95:level=disabled[a]", "-map", "[a]"])
    temporaire = sortie.with_name(f".{sortie.stem}-{secrets.token_hex(4)}.webm")
    try:
        _lancer(["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", str(video), "-i", str(musique), *son, "-map", "0:v:0", "-c:v", "copy",
                 "-c:a", "libopus", "-b:a", "160k", "-ar", "48000", "-ac", "2", "-t", f"{decrire(video)['duree'] or 3600:.3f}", str(temporaire)], COLLE_MAX_S)
        temporaire.replace(sortie)
    finally:
        temporaire.unlink(missing_ok=True)


def coller(debut: Path, suite: Path, sortie: Path) -> dict:
    """`debut` puis `suite`, sans réencoder. Rend { decalage, duree } en secondes ; `decalage` : où commence la suite."""
    a, b = decrire(debut), decrire(suite)
    if any(a[k] != b[k] for k in ("codec", "largeur", "hauteur")):
        raise MontageErreur("Les deux vidéos n'ont pas le même format.")
    if not b["son"]:
        raise MontageErreur("Le film de l'ouverture n'a pas de son.")
    jeton = secrets.token_hex(4)
    liste, temporaire = sortie.with_name(f".liste-{jeton}.txt"), sortie.with_name(f".colle-{jeton}.webm")
    try:
        liste.write_text("".join("file '%s'\n" % str(x.resolve()).replace("'", "'\\''") for x in (debut, suite)), encoding="utf-8")
        _lancer(["ffmpeg", "-nostdin", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(liste), "-map", "0:v:0", "-map", "0:a:0",
                 "-c", "copy", str(temporaire)], COLLE_MAX_S)
        d = decrire(temporaire)
        if abs(d["duree"] - a["duree"] - b["duree"]) > 1.0:
            raise MontageErreur("La durée du film collé ne correspond pas.")
        temporaire.replace(sortie)
    finally:
        liste.unlink(missing_ok=True)
        temporaire.unlink(missing_ok=True)
    return {"decalage": round(a["duree"], 3), "duree": round(d["duree"], 3)}
