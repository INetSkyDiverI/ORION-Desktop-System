#!/bin/bash
set -eu
cd "$(dirname "$(readlink -f "$0")")/.."
mkdir -p logs backups assets/graphics ~/.local/share/applications
[[ -f config/config.json ]] || cp -n config/default.json config/config.json
/usr/bin/python3 scripts/install.py
