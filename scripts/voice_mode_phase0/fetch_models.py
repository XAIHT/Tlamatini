# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Voice Mode Phase 0 - download the test models Angela approved on 2026-11-27.

Every file goes to <repo>/Temp/voice_mode_phase0/models/. Each file's size,
and its SHA-256 whenever the publisher states one, is checked before the file
is kept. A download is written to a .partial file first, so a failed or
interrupted download never replaces a good file. Deleting the models folder
undoes everything.

Usage:  python fetch_models.py
        python fetch_models.py --from-local <another Phase 0 models folder>
          (links or copies only files that match the publisher's size and
           SHA-256; with this option nothing is ever downloaded)
Log:    <repo>/Temp/voice_mode_phase0/fetch_models.log
"""

import argparse
import hashlib
import json
import os
import pathlib
import shutil
import sys
import time
import urllib.request

REPO = pathlib.Path(__file__).resolve().parents[2]
BASE = REPO / "Temp" / "voice_mode_phase0"
MODELS = BASE / "models"
LOG = BASE / "fetch_models.log"
HEADERS = {"User-Agent": "phase0-model-fetch/1.0"}

# Female voice styles only: Tlamatini never speaks with a male voice.
HF_FILES = {
    "smart-turn": ("pipecat-ai/smart-turn-v3", [
        "smart-turn-v3.2-cpu.onnx", "README.md"]),
    "supertonic-3": ("Supertone/supertonic-3", [
        "onnx/duration_predictor.onnx", "onnx/text_encoder.onnx", "onnx/vector_estimator.onnx",
        "onnx/vocoder.onnx", "onnx/tts.json", "onnx/unicode_indexer.json",
        "voice_styles/F1.json", "voice_styles/F2.json", "voice_styles/F3.json",
        "voice_styles/F4.json", "voice_styles/F5.json", "config.json", "LICENSE", "README.md"]),
    "faster-whisper-large-v3-turbo": ("mobiuslabsgmbh/faster-whisper-large-v3-turbo", [
        "config.json", "model.bin", "preprocessor_config.json", "tokenizer.json", "vocabulary.json"]),
}
GH_FILES = {
    "kokoro": ("thewh1teagle/kokoro-onnx", "model-files-v1.0", [
        "kokoro-v1.0.int8.onnx", "voices-v1.0.bin"]),
}


def log(message):
    line = f"{time.strftime('%H:%M:%S')} {message}"
    print(line, flush=True)
    with LOG.open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def get_json(url):
    req = urllib.request.Request(url, headers={**HEADERS, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def hf_meta(repo, path=""):
    url = f"https://huggingface.co/api/models/{repo}/tree/main" + (f"/{path}" if path else "")
    meta = {}
    for item in get_json(url):
        if item.get("type") == "directory":
            meta.update(hf_meta(repo, item["path"]))
        else:
            lfs = item.get("lfs") or {}
            meta[item["path"]] = (lfs.get("size") or item.get("size") or 0, lfs.get("oid"))
    return meta


def gh_meta(repo, tag):
    data = get_json(f"https://api.github.com/repos/{repo}/releases/tags/{tag}")
    meta = {}
    for asset in data.get("assets", []):
        digest = asset.get("digest") or ""
        sha = digest.split(":", 1)[1] if digest.startswith("sha256:") else None
        meta[asset["name"]] = (asset["size"], sha, asset["browser_download_url"])
    return meta


def sha256_of(path):
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verified(path, size, sha):
    return path.is_file() and path.stat().st_size == size and (sha is None or sha256_of(path) == sha)


def link_local(src, dest, size, sha):
    """Take a verified file from another local models folder. Never downloads."""
    if not verified(src, size, sha):
        log(f"missing or different in the local folder: {src}")
        return False
    dest.parent.mkdir(parents=True, exist_ok=True)
    partial = dest.with_name(dest.name + ".partial")
    if partial.exists():
        partial.unlink()
    try:
        os.link(src, partial)
        how = "hard link"
    except OSError:
        shutil.copy2(src, partial)
        how = "copy"
    if not verified(partial, size, sha):
        partial.unlink()
        log(f"the {how} of {src.name} did not verify")
        return False
    os.replace(partial, dest)
    check = "SHA-256 verified" if sha else "size verified"
    log(f"OK {dest.relative_to(BASE)} ({size / 1e6:.2f} MB, {how} from {src.parent}, {check})")
    return True


def fetch(url, dest, size, sha, local=None):
    if verified(dest, size, sha):
        log(f"already present and verified: {dest.relative_to(BASE)}")
        return True
    if local is not None:
        return link_local(local, dest, size, sha)
    dest.parent.mkdir(parents=True, exist_ok=True)
    partial = dest.with_name(dest.name + ".partial")
    for attempt in range(1, 4):
        try:
            h = hashlib.sha256()
            done = 0
            started = last = time.monotonic()
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=120) as resp, partial.open("wb") as out:
                while True:
                    chunk = resp.read(1 << 20)
                    if not chunk:
                        break
                    out.write(chunk)
                    h.update(chunk)
                    done += len(chunk)
                    now = time.monotonic()
                    if now - last >= 2.0:
                        rate = done / max(now - started, 1e-6) / 1e6
                        pct = 100.0 * done / size if size else 0.0
                        log(f"  {dest.name}: {done / 1e6:.1f}/{size / 1e6:.1f} MB ({pct:.0f}%) {rate:.1f} MB/s")
                        last = now
            if size and done != size:
                raise OSError(f"size mismatch: got {done} bytes, expected {size}")
            if sha and h.hexdigest() != sha:
                raise OSError("SHA-256 mismatch")
            os.replace(partial, dest)
            check = "SHA-256 verified" if sha else "size verified"
            log(f"OK {dest.relative_to(BASE)} ({done / 1e6:.2f} MB, {check})")
            return True
        except Exception as exc:
            log(f"attempt {attempt} failed for {dest.name}: {type(exc).__name__}: {exc}")
            time.sleep(3 * attempt)
    if partial.exists():
        partial.unlink()
    return False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--from-local", type=pathlib.Path,
                        help="another Phase 0 models folder to link or copy verified files from")
    args = parser.parse_args()
    local = args.from_local
    BASE.mkdir(parents=True, exist_ok=True)
    log("=== Phase 0 model download started" + (f" (from the local folder {local})" if local else ""))
    failures = []
    total = 0
    for folder, (repo, files) in HF_FILES.items():
        meta = hf_meta(repo)
        for path in files:
            size, sha = meta[path]
            total += size
            url = f"https://huggingface.co/{repo}/resolve/main/{path}"
            if not fetch(url, MODELS / folder / path, size, sha, local / folder / path if local else None):
                failures.append(f"{repo}/{path}")
    for folder, (repo, tag, files) in GH_FILES.items():
        meta = gh_meta(repo, tag)
        for name in files:
            size, sha, url = meta[name]
            total += size
            if not fetch(url, MODELS / folder / name, size, sha, local / folder / name if local else None):
                failures.append(f"{repo}@{tag}/{name}")
    log(f"=== finished: {total / 1e6:.1f} MB expected, {len(failures)} failure(s) {failures}")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
