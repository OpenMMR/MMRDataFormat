#!/usr/bin/env bash
# Copies the specification chapters, their figures and the schema tables into the site (docs/spec, docs/schema);
# spec/ and schema/ stay the only source.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
rm -rf spec schema
mkdir -p spec/figures schema
cp ../spec/*.md spec/
cp ../spec/figures/*.svg spec/figures/
cp ../schema/*.md schema/
