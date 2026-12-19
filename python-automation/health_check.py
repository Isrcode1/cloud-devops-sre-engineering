import os
import platform
import shutil
import socket
import sys
import subprocess
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

WARN, CRIT = 80, 90          # percent used
LABELS = {0: "OK", 1: "WARNING", 2: "CRITICAL", 3: "UNKNOWN"}

def level(pct):
    if pct >= CRIT:
        return 2
    if pct >= WARN:
        return 1
    return 0

def system_info():
    load1, load5, load15 = os.getloadavg()
    cores = os.cpu_count()
    print(f"Host:    {socket.gethostname()}")
    print(f"OS:      {platform.platform()}")
    print(f"Time:    {datetime.now():%Y-%m-%d %H:%M:%S}")
    print(f"Cores:   {cores}")
    print(f"Load:    {load1:.2f} {load5:.2f} {load15:.2f}")

def check_memory():
    info = {}
    for line in Path("/proc/meminfo").read_text().splitlines():
        key, value = line.split(":")
        info[key] = int(value.split()[0])        # values are in kB
    total, avail = info["MemTotal"], info["MemAvailable"]
    pct = (total - avail) / total * 100
    gb = 1024 ** 2
    return level(pct), f"Memory: {pct:.0f}% used ({(total - avail) / gb:.1f} of {total / gb:.1f} GB)"

def check_disk(path):
    try:
        total, used, free = shutil.disk_usage(path)
    except FileNotFoundError:
        return 3, f"Disk {path}: not found"
    pct = used / total * 100
    gb = 1024 ** 3
    return level(pct), f"Disk {path}: {pct:.0f}% used ({free / gb:.1f} GB free)"

def top_processes(sort_key, n=5):
    r = subprocess.run(
        ["ps", "-eo", "pid,pcpu,pmem,comm", f"--sort=-{sort_key}"],
        capture_output=True, text=True, check=True,
    )
    return r.stdout.splitlines()[: n + 1]       # header + n rows

def check_connectivity(host="google.com"):
    try:
        socket.getaddrinfo(host, 443)
    except socket.gaierror:
        return 2, f"Connectivity: DNS lookup for {host} failed"
    try:
        with urllib.request.urlopen(f"https://{host}", timeout=5) as r:
            return 0, f"Connectivity: {host} answered HTTP {r.status}"
    except urllib.error.HTTPError as e:         # must come first
        return 0, f"Connectivity: {host} answered HTTP {e.code}"
    except (urllib.error.URLError, TimeoutError) as e:
        return 2, f"Connectivity: could not reach {host} ({e})"
def system_info():
    load1, load5, load15 = os.getloadavg()
    return [
        f"Host:    {socket.gethostname()}",
        f"OS:      {platform.platform()}",
        f"Time:    {datetime.now():%Y-%m-%d %H:%M:%S}",
        f"Cores:   {os.cpu_count()}",
        f"Load:    {load1:.2f} {load5:.2f} {load15:.2f}",
    ]

def save_report(lines):
    folder = Path(__file__).parent / "reports"
    folder.mkdir(exist_ok=True)
    path = folder / f"health-{datetime.now():%Y%m%d-%H%M%S}.txt"
    path.write_text("\n".join(lines) + "\n")
    print(f"Report saved: {path}")

def main():
    lines = []

    def emit(text=""):
        print(text)
        lines.append(text)

    for line in system_info():
        emit(line)
    emit()

    results = [
        check_memory(),
        check_disk("/"),
        check_disk("/mnt/c"),
        check_connectivity(),
    ]
    for code, message in results:
        emit(f"[{LABELS[code]:8}] {message}")

    emit("\nTop 5 by CPU:")
    for line in top_processes("pcpu"):
        emit(line)
    emit("\nTop 5 by memory:")
    for line in top_processes("pmem"):
        emit(line)

    worst = max(code for code, _ in results)
    emit(f"\nOverall: {LABELS[worst]}")
    save_report(lines)
    sys.exit(worst)

if __name__ == "__main__":
    main()
