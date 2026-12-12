# Tlamatini Author Banner — Angela López Mendoza
r"""Run the Python and JavaScript quality suites in a visible foreground console.

From either source checkout on Windows:
    .\python\python.exe scripts\check_canvas_quality.py
"""
import os
from pathlib import Path
import shutil
import subprocess
import sys

from check_python_quality import ROOT, require_visible_console


def executable(name):
    path = shutil.which(name)
    if not path:
        raise SystemExit(f"Missing development tool: {name}")
    return Path(path).resolve()


def main():
    require_visible_console()
    env = os.environ.copy()
    scratch = ROOT / "Temp" / "canvas-quality"
    scratch.mkdir(parents=True, exist_ok=True)
    for key in ("TEMP", "TMP", "TLAMATINI_TEMP"):
        env[key] = str(scratch)
    env.update(PYTHONNOUSERSITE="1", npm_config_cache=str(scratch / "npm-cache"))
    npm = executable("npm.cmd" if os.name == "nt" else "npm")
    python = Path(sys.executable).parent
    if os.name == "nt":
        # cmd.exe drops long inherited PATH values. Resolve the tools first,
        # then give npm and its nested scripts only their own search path.
        windows = Path(os.environ["SystemRoot"])
        paths = (python, executable("node.exe").parent, npm.parent, executable("git.exe").parent,
                 windows / "System32", windows)
        env["PATH"] = os.pathsep.join(map(str, dict.fromkeys(paths)))
    else:
        env["PATH"] = str(python) + os.pathsep + env.get("PATH", "")
    return subprocess.run([str(npm), "run", "test:quality"], cwd=ROOT, env=env).returncode


if __name__ == "__main__":
    raise SystemExit(main())
