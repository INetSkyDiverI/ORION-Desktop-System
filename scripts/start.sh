#!/bin/bash
set -e
cd "$(dirname "$(readlink -f "$0")")/.."
mkdir -p logs backups assets/graphics
[[ -f config/config.json ]] || cp -n config/default.json config/config.json
if command -v systemd-run >/dev/null && systemctl --user show-environment >/dev/null 2>&1; then
    if systemctl --user is-active -q orion-hud; then exit 0; fi
    systemd-run --user --collect --unit=orion-hud --working-directory="$PWD" --setenv=DISPLAY="$DISPLAY" --setenv=XAUTHORITY="${XAUTHORITY:-$HOME/.Xauthority}" /usr/bin/python3 src/main.py && exit 0
fi
nohup /usr/bin/python3 src/main.py >>logs/run.log 2>&1 </dev/null &
