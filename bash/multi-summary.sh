#!/bin/bash
set -euo pipefail

# NEW 1: no arguments means bad usage
if [ "$#" -eq 0 ]; then
    echo "Usage: $0 <logfile> [logfile...]" >&2
    exit 2
fi

TOTAL_ERRORS=0     # NEW 2: running total, set before the loop

for f in "$@"; do
    # NEW 3: skip unreadable files, warn on stderr, carry on
    if [ ! -r "$f" ]; then
        echo "Warning: cannot read $f, skipping" >&2
        continue
    fi

    INFOS=$(grep -c "INFO" "$f" || true)
    WARNS=$(grep -c "WARN" "$f" || true)
    ERRORS=$(grep -c "ERROR" "$f" || true)
    echo "$f: INFO=$INFOS WARN=$WARNS ERROR=$ERRORS"

    # NEW 4: add this file's errors to the total
    TOTAL_ERRORS=$((TOTAL_ERRORS + ERRORS))
done

# NEW 5: report and set the exit code
echo "Total ERROR lines: $TOTAL_ERRORS"
if [ "$TOTAL_ERRORS" -gt 0 ]; then
    exit 1
fi
