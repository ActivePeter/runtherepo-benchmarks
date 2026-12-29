#!/bin/sh
set -eu
cd "$(dirname "$0")"
umask 022
python3 golden.py
git clone --no-checkout https://github.com/microsoft/markitdown.git source
(cd source && git checkout 3ad018d01cdd2227f8e0942c18b199df547503b5)
python3 -m pip download --only-binary=:all: --python-version 3.11 -d wheels beautifulsoup4 certifi charset-normalizer defusedxml hatchling magika markdownify pdfminer.six pdfplumber requests
python3 -m pip download --only-binary=:all: --python-version 3.11 -d wheels PyMuPDF==1.25.5
python3 reproduce.py
