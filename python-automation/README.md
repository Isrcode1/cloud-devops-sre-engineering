# Server Health Check

A Python tool that checks a Linux server and reports its health.

## What it checks

- System info: host, OS, time, cores and load average
- Memory use (from /proc/meminfo)
- Disk use for `/` and `/mnt/c`
- Connectivity: DNS lookup and an HTTPS request
- Top 5 processes by CPU and by memory

## Usage

```bash
python3 -m venv .venv
source .venv/bin/activate
python health_check.py
echo $?
```

A timestamped report is saved in `reports/`.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | OK |
| 1 | WARNING (80% used or more) |
| 2 | CRITICAL (90% used or more, or connectivity failure) |
| 3 | UNKNOWN (a check could not run) |

## Sample output

Paste a short run here.

## Lessons learned

- WSL shows a 1 TB virtual disk, but the real limit is free space on Windows C:.
- ps reports lifetime CPU averages, so use top for current load.
