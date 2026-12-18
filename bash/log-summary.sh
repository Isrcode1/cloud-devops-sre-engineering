#!/bin/bash
set -euo pipefail

LOG="${1:-}"

if [ -z "$LOG" ]; then
    echo "Usage: $0 <logfile>" >&2
    exit 2
fi
if [ ! -r "$LOG" ]; then
    echo "Error: cannot read $LOG" >&2
    exit 2
fi

TOTAL=$(wc -l < "$LOG")
INFOS=$(grep -c "INFO" "$LOG" || true)
WARNS=$(grep -c "WARN" "$LOG" || true)
ERRORS=$(grep -c "ERROR" "$LOG" || true)

echo "=== Log summary: $LOG ==="
echo "Total lines: $TOTAL"
echo "INFO: $INFOS   WARN: $WARNS   ERROR: $ERRORS"
echo
echo "Top error messages:"
if [ "$ERRORS" -gt 0 ]; then
    grep "ERROR" "$LOG" | cut -d' ' -f4- | sort | uniq -c | sort -nr | head -5
    exit 1
else
    echo "  none"
fi
