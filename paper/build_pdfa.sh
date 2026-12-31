#!/usr/bin/env bash
# Build the EDAS-ready PDF/A-1b for the SusTech manuscript.
# Requires: pdflatex + bibtex (TeX Live with the pdfx package), python3 + pikepdf,
# and opaque (no-alpha) figure PNGs (PDF/A-1b forbids transparency).
set -e
BASE=greb_sustech2027
pdflatex -interaction=nonstopmode "$BASE.tex"
bibtex   "$BASE"
pdflatex -interaction=nonstopmode "$BASE.tex"
pdflatex -interaction=nonstopmode "$BASE.tex"
python3 postprocess_pdfa.py "$BASE.pdf"
echo "Built $BASE.pdf (PDF/A-1b, fonts embedded, no links/bookmarks)."
