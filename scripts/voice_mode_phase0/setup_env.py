# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Voice Mode Phase 0 - create the isolated test environment (approved 2026-11-27).

Creates <repo>/Temp/voice_mode_phase0/venv and installs only the two approved
packages, kokoro-onnx and supertonic, plus whatever they need that is not
already installed. A .pth file lets the venv reuse the packages already in
the user's site-packages (numpy, onnxruntime, faster-whisper, ...), so they are
neither downloaded again nor modified. Deleting the venv folder undoes it.

Usage:  python setup_env.py
Log:    <repo>/Temp/voice_mode_phase0/setup_env.log
"""

import pathlib
import site
import subprocess
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
BASE = REPO / "Temp" / "voice_mode_phase0"
VENV = BASE / "venv"
LOG = BASE / "setup_env.log"
PACKAGES = ["kokoro-onnx==0.6.1", "supertonic==1.3.1"]


def run(cmd):
    with LOG.open("a", encoding="utf-8") as log:
        log.write("$ " + " ".join(cmd) + "\n")
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, encoding="utf-8", errors="replace")
        for line in proc.stdout:
            print(line, end="", flush=True)
            log.write(line)
            log.flush()
        return proc.wait()


def folder_mb(path):
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file()) / 1e6


def main():
    BASE.mkdir(parents=True, exist_ok=True)
    python = VENV / "Scripts" / "python.exe"
    if not python.is_file():
        rc = run([sys.executable, "-m", "venv", "--system-site-packages", str(VENV)])
        if rc:
            sys.exit(rc)
    site_packages = VENV / "Lib" / "site-packages"
    before = folder_mb(site_packages)
    (site_packages / "zz_user_site.pth").write_text(site.getusersitepackages() + "\n", encoding="utf-8")
    rc = run([str(python), "-m", "pip", "install", "--disable-pip-version-check",
              "--report", str(BASE / "pip_report.json"), *PACKAGES])
    after = folder_mb(site_packages)
    msg = f"pip exit code {rc}; venv site-packages grew by {after - before:.1f} MB (now {after:.1f} MB)"
    print(msg, flush=True)
    with LOG.open("a", encoding="utf-8") as log:
        log.write(msg + "\n")
    sys.exit(rc)


if __name__ == "__main__":
    main()
