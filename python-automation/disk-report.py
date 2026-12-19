import shutil
import sys

WARN = 80      # percent used
CRIT = 90

path = sys.argv[1] if len(sys.argv) > 1 else "/"

try:
    total, used, free = shutil.disk_usage(path)
except FileNotFoundError:
    print(f"Error: {path} not found", file=sys.stderr)
    sys.exit(3)

pct = used / total * 100
gb = 1024 ** 3

if pct >= CRIT:
    status, code = "CRITICAL", 2
elif pct >= WARN:
    status, code = "WARNING", 1
else:
    status, code = "OK", 0

print(f"{status}: {path} is {pct:.0f}% used "
      f"({used / gb:.1f} of {total / gb:.1f} GB, {free / gb:.1f} GB free)")
sys.exit(code)
