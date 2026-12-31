#!/bin/bash
cd "$(dirname "$(readlink -f "$0")")/.." || exit 1
scripts/stop.sh || exit 1
scripts/start.sh
