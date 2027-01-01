#!/bin/bash
# Toglie tema, icone e HUD e ripristina lo sfondo di prima.
cd "$(dirname "$(readlink -f "$0")")/.." || exit 1
scripts/theme.sh old
/usr/bin/python3 scripts/tema.py rimuovi
bash scripts/uninstall.sh
