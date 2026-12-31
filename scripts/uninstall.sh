#!/bin/bash
set -e
cd "$(dirname "$(readlink -f "$0")")/.." || exit 1
scripts/stop.sh
if [[ -f logs/control.pid ]]; then
    pid=$(cat logs/control.pid)
    if [[ $(readlink "/proc/$pid/cwd") == "$PWD" ]] && grep -aq -- '--control' "/proc/$pid/cmdline"; then
        kill "$pid"
    fi
fi
for link in ~/.local/share/applications/orion-center.desktop ~/.config/autostart/orion-preview.desktop; do
    case "$(readlink "$link")" in "$PWD/scripts/control.desktop"|"$PWD/scripts/orion.desktop") unlink "$link";; esac
done
/usr/bin/python3 - <<'PY'
from pathlib import Path
import json
record=Path('backups/launcher.json')
if record.exists():
    data=json.loads(record.read_text())
    path=Path(data['path'])
    if path.is_file() and not path.is_symlink() and path.read_text()==data['content']:
        path.unlink()
    record.unlink()
PY
