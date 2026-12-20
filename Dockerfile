# syntax=docker/dockerfile:1
# ---------- Étape 1 : interface Svelte compilée ----------
FROM node:22-bookworm-slim AS interface
WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN mkdir -p /app && npx vite build --outDir /app/static --emptyOutDir

# ---------- Étape 2 : dépendances Python en roues ----------
FROM python:3.12-slim-bookworm AS roues
WORKDIR /build
COPY requirements.txt .
RUN pip wheel --no-cache-dir --wheel-dir /wheels -r requirements.txt

# ---------- Étape 3 : image d'exécution ----------
FROM python:3.12-slim-bookworm
LABEL org.opencontainers.image.title="douze-points" \
      org.opencontainers.image.description="Soirées de concours de chansons à la maison : notes, classements, dévoilement" \
      org.opencontainers.image.source="https://github.com/baloodusudouest/douze-points"

# gosu : abandon des droits root ; tzdata : heure française ; ffmpeg (1.21) : sons de l'hôte mis au même niveau
RUN apt-get update && apt-get install -y --no-install-recommends gosu tzdata ffmpeg \
    && rm -rf /var/lib/apt/lists/*

COPY --from=roues /wheels /wheels
RUN pip install --no-cache-dir /wheels/* && rm -rf /wheels

WORKDIR /app
COPY app ./app
COPY --from=interface /app/static ./app/static
# 1.33 : le changelog est lu par GET /api/changelog (bas du rail)
COPY CHANGELOG.md ./CHANGELOG.md
COPY entrypoint.sh /entrypoint.sh
RUN chmod 755 /entrypoint.sh

ENV TZ=Europe/Paris \
    DOUZE_POINTS_DATA=/data \
    DOUZE_POINTS_PORT=8088 \
    PYTHONUNBUFFERED=1

EXPOSE 8088
HEALTHCHECK --interval=60s --timeout=5s --retries=3 \
  CMD python -c "import os,urllib.request;urllib.request.urlopen('http://127.0.0.1:'+os.environ.get('DOUZE_POINTS_PORT','8088')+'/health')" || exit 1
ENTRYPOINT ["/entrypoint.sh"]
