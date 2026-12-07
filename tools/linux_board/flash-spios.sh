#!/bin/sh
set -eu
station=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
exec python3 "$station/spios_flash.py" "$@"
