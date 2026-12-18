#!/bin/bash
set -u

HOST="${1:-google.com}"

echo "=== Connectivity check for $HOST ==="

if getent hosts "$HOST" > /dev/null; then
    echo "DNS:  OK"
else
    echo "DNS:  FAILED"
    exit 2
fi

if ping -c 2 -W 2 "$HOST" > /dev/null 2>&1; then
    echo "PING: OK"
else
    echo "PING: FAILED (may be blocked, not always an error)"
fi

CODE=$(curl -sL -o /dev/null -w "%{http_code}" --max-time 5 "https://$HOST")
if [ "$CODE" = "000" ]; then
    echo "HTTP: no response (connection or TLS failure)"
    exit 1
fi
echo "HTTP: status $CODE"

