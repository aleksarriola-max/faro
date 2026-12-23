#!/bin/sh
# Makes faro/static/art/film.mp4 from code: models (Blender), scene (three.js) and one frame at a time in Chrome. About 40 minutes on two cores.
# PY: a Python with bpy, numpy and embreex. Also: npm install --no-save three@0.188.0 esbuild puppeteer-core (inside art/lights/), ffmpeg, Chrome.
set -e
cd "$(dirname "$0")"; T=${T:-/tmp/film}; mkdir -p "$T"
${PY:-python3} export.py "$T/village.glb"
npx esbuild film.ts --bundle --format=esm --outfile="$T/film.js" --log-level=warning; cp film.html "$T/"
node shoot.mjs "$T" film "$T/film.mp4" 1280 720
ffmpeg -y -loglevel error -i "$T/film.mp4" -c:v libx264 -preset veryslow -b:v 860k -maxrate 2200k -bufsize 4000k -pix_fmt yuv420p -movflags +faststart ../../faro/static/art/film.mp4
