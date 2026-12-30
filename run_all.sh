#!/bin/sh
# Rebuilds the panel, the analysis, the tables and the figures. Run from the repository root.
set -e
mkdir -p data/derived output/tables output/figures
python3 -I scripts/build_panel.py > output/panel_summary.txt
python3 -I scripts/analysis.py > output/analysis.txt
python3 -I scripts/robustness_checks.py > output/robustness_checks.txt
python3 -I scripts/tables.py
python3 -I scripts/figures.py
