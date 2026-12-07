#!/bin/sh
set -eu
station=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
if [ "$#" -gt 0 ] || [ ! -t 0 ]; then
    exec python3 "$station/spiloader.py" "$@"
fi

# Keep the result visible when launched from the station desktop.
status=0
python3 "$station/spiloader.py" || status=$?
printf 'Press Enter to close. '
read -r answer || :
exit "$status"
