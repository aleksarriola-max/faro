#!/bin/sh
# Builds faro/static/town.js from web/town.src.js. Needs: npm install --no-save three@0.188.0 esbuild@0.28.2 (inside web/)
cd "$(dirname "$0")" && npx esbuild town.src.js --bundle --minify --format=esm --target=es2020 --legal-comments=none --outfile=../faro/static/town.js
