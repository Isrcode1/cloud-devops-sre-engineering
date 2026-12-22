#!/usr/bin/env python3
"""devops_check.py: the checks a DevOps/SRE engineer runs most often.

Usage:  python devops_check.py [hostname]     (default host: google.com)
Exit codes: 0 OK, 1 WARNING, 2 CRITICAL, 3 UNKNOWN (a check could not run).
"""
import os
import shutil
import socket
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

WARN, CRIT = 80, 90                       # percent used
LABELS = {0: "OK", 1: "WARNING", 2: "CRITICAL", 3: "UNKNOWN"}
HOST = sys.argv[1] if len(sys.argv) > 1 else "google.com"


def level(pct):
    """Turn a percentage into a status code."""
    return 2 if pct >= CRIT else 1 if pct >= WARN else 0


def run(cmd, timeout=15):
    """Run a command. Returns (return code, output); (None, '') if it could not run."""
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.returncode, r.stdout.strip()
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return None, ""


# 1. Is the machine overloaded?  (Day 1: compare load average with core count)
def check_load():
    load1, _, _ = os.getloadavg()
    cores = os.cpu_count() or 1
    days = float(Path("/proc/uptime").read_text().split()[0]) / 86400
    ratio = load1 / cores
    code = 2 if ratio >= 1.5 else 1 if ratio >= 1.0 else 0
    return code, f"load {load1:.2f} on {cores} cores, up {days:.1f} days"


# 2. Is it running out of memory?  (MemAvailable counts reclaimable cache)
def check_memory():
    info = {}
    for line in Path("/proc/meminfo").read_text().splitlines():
        key, value = line.split(":")
        info[key] = int(value.split()[0])               # kB
    total, avail = info["MemTotal"], info["MemAvailable"]
    pct = (total - avail) / total * 100
    swap = info["SwapTotal"] - info["SwapFree"]
    return level(pct), f"{pct:.0f}% used ({avail / 1024 ** 2:.1f} GB available), swap used {swap // 1024} MB"


# 3. Is a disk full, or out of inodes?  (df -h and df -i)
def check_disk(path):
    def check():
        if not os.path.exists(path):
            return 0, "not present on this machine (skipped)"
        total, used, free = shutil.disk_usage(path)
        pct = used / total * 100
        code, text = level(pct), f"{pct:.0f}% used ({free / 1024 ** 3:.1f} GB free)"
        st = os.statvfs(path)
        if st.f_files and st.f_ffree <= st.f_files:
            ipct = (st.f_files - st.f_ffree) / st.f_files * 100
            code = max(code, level(ipct))
            text += f", inodes {ipct:.0f}% used"
        return code, text
    return check


# 4. Did any service crash?  (systemctl --failed)
def check_failed_services():
    rc, out = run(["systemctl", "--failed", "--no-legend", "--plain"])
    if rc is None:
        return 3, "systemctl not available"
    names = [line.split()[0] for line in out.splitlines() if line.strip()]
    if names:
        return 2, f"{len(names)} failed: {', '.join(names[:5])}"
    return 0, "no failed services"


# 5. What is listening, and is anything unexpected exposed?  (ss -tuln)
def check_ports():
    rc, out = run(["ss", "-tuln"])
    if rc is None:
        return 3, "ss not available"
    ports = set()
    for line in out.splitlines()[1:]:
        parts = line.split()
        if len(parts) > 4:
            ports.add(int(parts[4].rsplit(":", 1)[1]))
    return 0, f"{len(ports)} listening: {', '.join(map(str, sorted(ports))) or 'none'}"


# 6. Are there zombie processes?  (state Z from Day 1)
def check_zombies():
    rc, out = run(["ps", "-eo", "stat"])
    if rc is None:
        return 3, "ps not available"
    count = sum(1 for line in out.splitlines()[1:] if line.startswith("Z"))
    return (1 if count else 0), f"{count} zombie processes"


# 7. Is something logging errors?  (journalctl -p err)
def check_journal_errors():
    rc, out = run(["journalctl", "-p", "err", "--since", "1 hour ago", "--no-pager", "-q"])
    if rc != 0:
        return 3, "journal not readable (try sudo, or no journal here)"
    count = len([line for line in out.splitlines() if line.strip()])
    return (1 if count else 0), f"{count} error-level log lines in the last hour"


# 8. Can we reach the outside world?  (layers: DNS, then HTTP; Day 2)
def check_connectivity():
    try:
        socket.getaddrinfo(HOST, 443)
    except socket.gaierror:
        return 2, f"DNS lookup for {HOST} failed"
    try:
        with urllib.request.urlopen(f"https://{HOST}", timeout=5) as r:
            return 0, f"{HOST} answered HTTP {r.status}"
    except urllib.error.HTTPError as e:                 # any HTTP answer means the network works
        return 0, f"{HOST} answered HTTP {e.code}"
    except (urllib.error.URLError, TimeoutError) as e:
        return 2, f"could not reach {HOST} ({e})"


# 9. Is the TLS certificate about to expire?  (the classic production outage)
def check_tls():
    try:
        ctx = ssl.create_default_context()
        with socket.create_connection((HOST, 443), timeout=5) as sock:
            with ctx.wrap_socket(sock, server_hostname=HOST) as tls:
                cert = tls.getpeercert()
    except (ssl.SSLError, OSError) as e:
        return 2, f"TLS check for {HOST} failed ({e})"
    days = (ssl.cert_time_to_seconds(cert["notAfter"]) - time.time()) / 86400
    code = 2 if days < 7 else 1 if days < 21 else 0
    return code, f"certificate for {HOST} expires in {days:.0f} days"


# 10. Are containers running?  (docker ps)
def check_docker():
    rc, out = run(["docker", "ps", "-q"])
    if rc is None:
        return 0, "docker not installed (skipped)"
    if rc != 0:
        return 1, "docker installed but the daemon is not reachable"
    count = len(out.splitlines())
    return 0, f"{count} containers running"


# 11. Are updates or a reboot pending?  (apt list --upgradable)
def check_updates():
    rc, out = run(["apt", "list", "--upgradable"], timeout=30)
    count = len([line for line in out.splitlines() if "/" in line]) if rc == 0 else None
    reboot = Path("/var/run/reboot-required").exists()
    if count is None:
        return 3, "could not list updates"
    code = 1 if (count > 20 or reboot) else 0
    return code, f"{count} upgradable packages, reboot required: {'yes' if reboot else 'no'}"


CHECKS = [
    ("Load and uptime", check_load),
    ("Memory", check_memory),
    ("Disk /", check_disk("/")),
    ("Disk /mnt/c", check_disk("/mnt/c")),
    ("Failed services", check_failed_services),
    ("Listening ports", check_ports),
    ("Zombie processes", check_zombies),
    ("Journal errors", check_journal_errors),
    ("Connectivity", check_connectivity),
    ("TLS certificate", check_tls),
    ("Docker", check_docker),
    ("Updates", check_updates),
]


def main():
    print(f"DevOps check on {socket.gethostname()} at {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
    results = []
    for name, fn in CHECKS:
        try:
            code, message = fn()
        except Exception as e:                          # one broken check must not stop the rest
            code, message = 3, f"check crashed: {e}"
        results.append(code)
        print(f"[{LABELS[code]:8}] {name:17} {message}")
    rank = {0: 0, 1: 1, 3: 2, 2: 3}                     # CRITICAL beats UNKNOWN beats WARNING
    worst = max(results, key=lambda c: rank[c])
    print(f"\nOverall: {LABELS[worst]}  "
          f"({results.count(0)} ok, {results.count(1)} warning, "
          f"{results.count(2)} critical, {results.count(3)} unknown)")
    sys.exit(worst)


if __name__ == "__main__":
    main()
