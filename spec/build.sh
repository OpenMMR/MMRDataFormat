#!/usr/bin/env bash
# Builds the specification PDF from the chapters: build/mmr-data-format-spec.pdf (needs pandoc, lualatex and
# rsvg-convert for the figures). The figures are committed as SVG; spec/figures/build.sh redraws them.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
mkdir -p build
# Figures span the text width.
for f in spec/[0-9][0-9]-*.md; do cat "$f"; echo; done |
  sed -E 's#(\]\(figures/[a-z0-9-]+\.svg\))#\1{width=100%}#' |
pandoc -f markdown -o build/mmr-data-format-spec.pdf \
  --pdf-engine=lualatex --toc --resource-path=spec -V header-includes="\\usepackage{float}\\floatplacement{figure}{H}" \
  -M title="MMR Data Format" -M subtitle="Specification, format version 0.3 (draft)" -M date="$(date +%F)" \
  -V papersize=a4 -V fontsize=10pt -V geometry="margin=2.2cm" -V colorlinks=true -V lang=en-GB \
  -V mainfont="TeX Gyre Pagella" -V monofont="DejaVu Sans Mono" -V monofontoptions="Scale=0.85"
echo "build/mmr-data-format-spec.pdf"
