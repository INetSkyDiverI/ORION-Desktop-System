#!/bin/bash
cd "$(dirname "$(readlink -f "$0")")/.." || exit 1
scripts/start.sh
exec /usr/bin/python3 src/main.py --control
