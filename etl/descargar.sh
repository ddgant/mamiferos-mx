#!/usr/bin/env bash
# Descarga el corte oficial del SNIB y lo descomprime en data/raw/ (≈2 GB descomprimido).
set -euo pipefail
mkdir -p data/raw
curl -L -o data/raw/mamiferos.zip "http://www.snib.mx/ejemplares/mamiferos.20260301.sqlite.zip"
unzip -o data/raw/mamiferos.zip mamiferos.sqlite -d data/raw/
echo "Listo. Ahora corre: python etl/etl.py"
