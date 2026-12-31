#!/bin/bash
cd "$(dirname "$(readlink -f "$0")")/.." || exit 1
exec /usr/bin/python3 src/launcher.py "$@"
