from pathlib import Path

log = Path.home() / "cloud-devops-sre" / "bash" / "app.log"

try:
    lines = log.read_text().splitlines()
except FileNotFoundError:
    print(f"Error: {log} not found")
    raise SystemExit(2)

counts = {"INFO": 0, "WARN": 0, "ERROR": 0}
for line in lines:
    for level in counts:
        if level in line:
            counts[level] += 1

print(f"{log.name}: {len(lines)} lines")
for level, n in counts.items():
    print(f"  {level}: {n}")
