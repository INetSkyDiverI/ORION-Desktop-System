#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
export ORION_TEST=isolated
/usr/bin/python3 tests/layouts.py
/usr/bin/python3 tests/check.py
xvfb-run -a /usr/bin/python3 tests/gui.py
xvfb-run -a /usr/bin/python3 tests/scheduler.py
