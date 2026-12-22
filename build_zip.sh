#!/bin/sh
# Builds the zip that people upload to Claude or ChatGPT.
set -eu
cd "$(dirname "$0")/skills"
rm -f ../europe-road-trip-tolls.zip
find . -name __pycache__ -prune -exec rm -rf {} +
cp ../LICENSE europe-road-trip-tolls/LICENSE.txt
cp ../NOTICE.md europe-road-trip-tolls/NOTICE.md
chmod -R u=rwX,go=rX europe-road-trip-tolls
TZ=UTC zip -X -r -q ../europe-road-trip-tolls.zip europe-road-trip-tolls
rm europe-road-trip-tolls/LICENSE.txt europe-road-trip-tolls/NOTICE.md
