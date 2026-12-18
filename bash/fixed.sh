#!/bin/bash
set -euo pipefail            # the safety line from today

SRC="/nonexistent/file.txt"
DEST="/tmp/backup.txt"

if cp "$SRC" "$DEST"; then
    echo "Backup completed successfully."
else
    echo "Backup FAILED: ______" >&2
    exit __
fi
