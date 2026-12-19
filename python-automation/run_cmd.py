import subprocess
import sys

def run(cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, check=True)
        return r.stdout.strip()
    except FileNotFoundError:
        print(f"Command not found: {cmd[0]}", file=sys.stderr)
        sys.exit(127)
    except subprocess.CalledProcessError as e:
        print(f"Command failed ({e.returncode}): {' '.join(cmd)}", file=sys.stderr)
        print(e.stderr.strip(), file=sys.stderr)
        sys.exit(1)

print(run(["uptime"]))
print(run(["nosuchcommand"]))
print("never reached")
