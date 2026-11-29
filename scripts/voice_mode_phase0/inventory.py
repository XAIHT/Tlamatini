# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Voice Mode Phase 0 - inventory of what this machine already has.

Checks the Python packages, cached speech models, Ollama models, GPU, CPU,
memory, disk type, audio devices and Chrome that the Voice Mode spikes need.
It downloads nothing, installs nothing and changes nothing.

Usage:  python inventory.py
Writes: <repo>/Temp/voice_mode_phase0/inventory.json
"""

import importlib
import json
import os
import pathlib
import platform
import subprocess
import sys
import urllib.parse
import urllib.request

REPO = pathlib.Path(__file__).resolve().parents[2]
OUT_DIR = REPO / "Temp" / "voice_mode_phase0"
DEV_CONFIG = REPO / "Tlamatini" / "agent" / "config.json"
INSTALLED_CONFIG = pathlib.Path(r"C:\Tlamatini\config.json")
CARRIED_PYTHON = pathlib.Path(r"C:\Tlamatini\python\python.exe")

PACKAGES = (
    "faster_whisper", "ctranslate2", "onnxruntime", "numpy", "sounddevice",
    "soundfile", "av", "torch", "snac", "transformers", "kokoro_onnx",
    "supertonic", "psutil", "scipy", "websockets", "playwright", "aiortc",
    "espeakng_loader", "phonemizer",
)
MODEL_KEYS = (
    "chained-model", "unified_agent_model", "talker_model", "talker_voice",
    "whisperer_engine", "whisperer_model", "whisperer_cloud_model",
    "whisperer_cleanup_model", "video_transcription_model", "ollama_base_url",
)

CARRIED_PROBE = r'''
import importlib, json
out = {}
for name in ("faster_whisper", "ctranslate2", "onnxruntime", "numpy", "sounddevice",
             "soundfile", "av", "torch", "snac"):
    try:
        mod = importlib.import_module(name)
        out[name] = str(getattr(mod, "__version__", "?"))
    except Exception as exc:
        out[name] = "MISSING: " + type(exc).__name__
try:
    import onnxruntime
    out["onnxruntime_providers"] = onnxruntime.get_available_providers()
except Exception:
    pass
try:
    import ctranslate2
    out["ctranslate2_cuda_devices"] = ctranslate2.get_cuda_device_count()
except Exception:
    pass
print(json.dumps(out))
'''


def package_info(name):
    try:
        mod = importlib.import_module(name)
    except Exception as exc:
        return {"installed": False, "error": f"{type(exc).__name__}: {exc}"[:160]}
    info = {"installed": True, "version": str(getattr(mod, "__version__", "?"))}
    try:
        if name == "onnxruntime":
            info["providers"] = mod.get_available_providers()
        elif name == "ctranslate2":
            info["cuda_devices"] = mod.get_cuda_device_count()
        elif name == "torch":
            info["cuda"] = bool(mod.cuda.is_available())
            info["cuda_version"] = str(mod.version.cuda)
        elif name == "faster_whisper":
            assets = pathlib.Path(mod.__file__).parent / "assets"
            if assets.is_dir():
                info["assets"] = {p.name: p.stat().st_size for p in assets.iterdir()}
    except Exception as exc:
        info["detail_error"] = f"{type(exc).__name__}: {exc}"[:160]
    return info


def hf_cache():
    roots = []
    for env in ("HF_HUB_CACHE", "HUGGINGFACE_HUB_CACHE"):
        if os.environ.get(env):
            roots.append(pathlib.Path(os.environ[env]))
    if os.environ.get("HF_HOME"):
        roots.append(pathlib.Path(os.environ["HF_HOME"]) / "hub")
    roots.append(pathlib.Path.home() / ".cache" / "huggingface" / "hub")
    found = {}
    for root in roots:
        if not root.is_dir():
            continue
        for d in sorted(root.glob("models--*")):
            size = 0
            for f in d.rglob("*"):
                try:
                    if f.is_file() and not f.is_symlink():
                        size += f.stat().st_size
                except OSError:
                    pass
            found[d.name] = round(size / 1e6, 1)
    return {"roots": [str(r) for r in roots], "models_mb": found}


def strip_userinfo(url):
    try:
        parts = urllib.parse.urlsplit(url)
        host = parts.hostname or ""
        if parts.port:
            host = f"{host}:{parts.port}"
        return urllib.parse.urlunsplit((parts.scheme, host, parts.path, "", ""))
    except Exception:
        return "unparseable"


def model_settings(path):
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception as exc:
        return f"error: {type(exc).__name__}"
    picked = {k: data.get(k) for k in MODEL_KEYS if k in data}
    if isinstance(picked.get("ollama_base_url"), str):
        picked["ollama_base_url"] = strip_userinfo(picked["ollama_base_url"])
    return picked


def ollama(base):
    out = {"base": base}
    for path in ("/api/version", "/api/tags", "/api/ps"):
        try:
            with urllib.request.urlopen(base.rstrip("/") + path, timeout=8) as resp:
                out[path] = json.loads(resp.read().decode("utf-8"))
        except Exception as exc:
            out[path] = f"error: {type(exc).__name__}: {exc}"[:200]
    tags = out.pop("/api/tags", None)
    if isinstance(tags, dict):
        out["models"] = sorted(
            (m.get("name"), round((m.get("size") or 0) / 1e9, 2)) for m in tags.get("models", [])
        )
    else:
        out["models_error"] = tags
    ps = out.pop("/api/ps", None)
    if isinstance(ps, dict):
        out["loaded"] = [(m.get("name"), round((m.get("size_vram") or 0) / 1e9, 2)) for m in ps.get("models", [])]
    return out


def run(cmd, timeout=30):
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return (res.stdout or res.stderr).strip()
    except Exception as exc:
        return f"error: {type(exc).__name__}: {exc}"


def hardware():
    info = {"logical_cpus": os.cpu_count(), "platform": platform.platform(),
            "processor": platform.processor(), "python": sys.version.split()[0],
            "python_exe": sys.executable}
    try:
        import psutil
        vm = psutil.virtual_memory()
        info["physical_cpus"] = psutil.cpu_count(logical=False)
        info["ram_total_gb"] = round(vm.total / 1e9, 1)
        info["ram_available_gb"] = round(vm.available / 1e9, 1)
    except Exception as exc:
        info["psutil_error"] = str(exc)
    info["gpu"] = run(["nvidia-smi", "--query-gpu=name,memory.total,memory.used,memory.free,driver_version",
                       "--format=csv,noheader"])
    info["disks"] = run(["powershell", "-NoProfile", "-Command",
                         "Get-PhysicalDisk | Select-Object FriendlyName,MediaType,BusType | ConvertTo-Json -Compress"])
    return info


def audio_devices():
    try:
        import sounddevice as sd
        devs = sd.query_devices()
        default_in, default_out = sd.default.device
        return {
            "default_input": devs[default_in]["name"] if default_in is not None and default_in >= 0 else None,
            "default_output": devs[default_out]["name"] if default_out is not None and default_out >= 0 else None,
            "input_count": sum(1 for d in devs if d["max_input_channels"] > 0),
            "output_count": sum(1 for d in devs if d["max_output_channels"] > 0),
        }
    except Exception as exc:
        return f"error: {type(exc).__name__}: {exc}"


def chrome():
    bases = [
        pathlib.Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Google" / "Chrome" / "Application",
        pathlib.Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Google" / "Chrome" / "Application",
        pathlib.Path(os.environ.get("LOCALAPPDATA", "")) / "Google" / "Chrome" / "Application",
    ]
    for base in bases:
        exe = base / "chrome.exe"
        if exe.is_file():
            versions = sorted(p.name for p in base.iterdir() if p.is_dir() and p.name[:1].isdigit())
            return {"path": str(exe), "versions": versions}
    return None


def carried_python():
    if not CARRIED_PYTHON.is_file():
        return {"present": False}
    raw = run([str(CARRIED_PYTHON), "-I", "-c", CARRIED_PROBE], timeout=180)
    try:
        return {"present": True, "path": str(CARRIED_PYTHON), "packages": json.loads(raw.splitlines()[-1])}
    except Exception:
        return {"present": True, "path": str(CARRIED_PYTHON), "raw": raw[-600:]}


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    dev_models = model_settings(DEV_CONFIG) or {}
    base = dev_models.get("ollama_base_url") if isinstance(dev_models, dict) else None
    report = {
        "hardware": hardware(),
        "audio": audio_devices(),
        "chrome": chrome(),
        "packages_dev_python": {name: package_info(name) for name in PACKAGES},
        "carried_python": carried_python(),
        "hf_cache": hf_cache(),
        "models_dev_config": dev_models,
        "models_installed_config": model_settings(INSTALLED_CONFIG),
        "ollama_local": ollama("http://127.0.0.1:11434"),
        "ollama_configured_base": base,
    }
    path = OUT_DIR / "inventory.json"
    path.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    print(json.dumps(report, indent=2, default=str))
    print(f"\nInventory written to {path}")


if __name__ == "__main__":
    main()
