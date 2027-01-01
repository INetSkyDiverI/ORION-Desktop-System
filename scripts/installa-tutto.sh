#!/bin/bash
# Installa ORION completo: HUD, sfondi che ciclano, icone 3D, menu e barre.
# Uso, come utente della sessione grafica:  bash scripts/installa-tutto.sh [--senza-cornice]
set -e
cd "$(dirname "$(readlink -f "$0")")/.."
[ "$(id -u)" != 0 ] || { echo "Eseguire come utente normale, non come root."; exit 1; }
/usr/bin/python3 -c 'import gi, cairo, PIL, psutil' 2>/dev/null || { echo "Prima installare le dipendenze: sudo sh scripts/dipendenze.sh"; exit 1; }
bash scripts/install.sh
/usr/bin/python3 scripts/tema.py installa "$@"
# mostra l'HUD, applica il primo sfondo, attiva la rotazione e l'avvio all'accesso
scripts/theme.sh on
/usr/bin/python3 - <<'PY'
import sys
sys.path.insert(0, 'src')
from settings import transaction, autostart
with transaction() as c:
    c['Autostart'] = autostart(True)
PY
echo "Fatto. Gli sfondi cambiano ogni 5 minuti. Per togliere tutto: bash scripts/rimuovi-tutto.sh"
