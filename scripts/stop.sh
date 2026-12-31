#!/bin/bash
cd "$(dirname "$(readlink -f "$0")")/.." || exit 1
if [[ -f logs/hud.pid ]]; then
    pid=$(cat logs/hud.pid)
    if [[ $(readlink "/proc/$pid/cwd") == "$PWD" ]] && grep -aq 'src/main.py' "/proc/$pid/cmdline"; then
        kill "$pid"
        for attempt in {1..50}; do
            flock -n logs/hud.pid true && break
            sleep .1
        done
    fi
fi
/usr/bin/python3 - <<'PY'
import sys
sys.path.insert(0,'src')
from settings import transaction
from wallpaper_manager import restore
with transaction() as c:
    restore()
PY
