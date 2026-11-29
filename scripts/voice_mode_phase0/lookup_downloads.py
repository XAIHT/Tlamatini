# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Voice Mode Phase 0 - look up the exact downloads the spikes would need.

Reads public metadata only (Hugging Face, PyPI and GitHub APIs): file names,
versions, licences and sizes. It downloads no model and installs nothing.

Usage:  python lookup_downloads.py
Writes: <repo>/Temp/voice_mode_phase0/downloads_lookup.json
"""

import json
import pathlib
import urllib.request

REPO = pathlib.Path(__file__).resolve().parents[2]
OUT = REPO / "Temp" / "voice_mode_phase0" / "downloads_lookup.json"
HEADERS = {"User-Agent": "phase0-metadata-lookup/1.0", "Accept": "application/json"}

HF_REPOS = (
    "pipecat-ai/smart-turn-v3",
    "Supertone/supertonic-3",
    "Supertone/supertonic-2",
    "Supertone/supertonic",
    "onnx-community/Kokoro-82M-v1.0-ONNX",
    "hexgrad/Kokoro-82M",
    "mobiuslabsgmbh/faster-whisper-large-v3-turbo",
)
PYPI = ("kokoro-onnx", "espeakng-loader", "phonemizer-fork", "supertonic", "onnxruntime", "misaki")
GH_RELEASES = (("thewh1teagle/kokoro-onnx", "model-files-v1.0"),)


def get_json(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def hf_tree(repo, path=""):
    url = f"https://huggingface.co/api/models/{repo}/tree/main" + (f"/{path}" if path else "")
    files = []
    for item in get_json(url):
        if item.get("type") == "directory":
            files.extend(hf_tree(repo, item["path"]))
        else:
            lfs = item.get("lfs") or {}
            files.append({"path": item["path"], "mb": round((lfs.get("size") or item.get("size") or 0) / 1e6, 2)})
    return files


def hf_repo(repo):
    info = get_json(f"https://huggingface.co/api/models/{repo}")
    card = info.get("cardData") or {}
    files = hf_tree(repo)
    return {
        "license": card.get("license"),
        "last_modified": info.get("lastModified"),
        "total_mb": round(sum(f["mb"] for f in files), 1),
        "files": files,
    }


def pypi(name):
    data = get_json(f"https://pypi.org/pypi/{name}/json")
    info = data["info"]
    return {
        "version": info.get("version"),
        "summary": info.get("summary"),
        "license": info.get("license_expression") or (info.get("license") or "")[:60],
        "requires_python": info.get("requires_python"),
        "requires_dist": info.get("requires_dist"),
        "files": [{"filename": f["filename"], "mb": round(f["size"] / 1e6, 2)} for f in data.get("urls", [])],
    }


def gh_release(repo, tag):
    data = get_json(f"https://api.github.com/repos/{repo}/releases/tags/{tag}")
    return {
        "published_at": data.get("published_at"),
        "assets": [{"name": a["name"], "mb": round(a["size"] / 1e6, 2)} for a in data.get("assets", [])],
    }


def attempt(func, *args):
    try:
        return func(*args)
    except Exception as exc:
        return {"error": f"{type(exc).__name__}: {exc}"[:200]}


def main():
    report = {
        "huggingface": {repo: attempt(hf_repo, repo) for repo in HF_REPOS},
        "pypi": {name: attempt(pypi, name) for name in PYPI},
        "github_releases": {f"{r}@{t}": attempt(gh_release, r, t) for r, t in GH_RELEASES},
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=1), encoding="utf-8")
    for section, entries in report.items():
        print(f"== {section}")
        for key, value in entries.items():
            if "error" in value:
                print(f"  {key}: {value['error']}")
            elif section == "huggingface":
                print(f"  {key}: {value['total_mb']} MB, {len(value['files'])} files, licence {value['license']}")
            elif section == "pypi":
                sizes = ", ".join(f"{f['filename']} {f['mb']} MB" for f in value["files"][:3])
                print(f"  {key} {value['version']}: {sizes}")
            else:
                print(f"  {key}: " + ", ".join(f"{a['name']} {a['mb']} MB" for a in value["assets"]))
    print(f"\nWritten to {OUT}")


if __name__ == "__main__":
    main()
