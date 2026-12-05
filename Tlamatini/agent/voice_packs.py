# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Voice Mode voice packs: her voice files, asked for first, then downloaded (day 5, 2026-12-04).

Angela's decision (2026-12-04): installed Tlamatini ships without voice files (the release must
stay under 2 GB) and speaks with the browser voice until a person asks for her own:

  her_voice        her own voice on an NVIDIA graphics card: Kokoro (Bella in English, Dora in
                   Spanish) with onnxruntime-gpu and NVIDIA's CUDA 13 libraries, plus NVIDIA's cuBLAS 12 for the Ear, about 2.1 GB.
                   Offered once on the first Talk of a computer with an NVIDIA card, and always in
                   Config -> Voice Mode.
  processor_voice  her processor voice: Supertonic 3, about 400 MB. Asked only when it is chosen
                   in Config -> Voice Mode.

DirectML (230 MB, any graphics card) was measured first and refused: Kokoro's ConvTranspose
layers do not run on DirectML (day 5, Temp/voice_mode_phase0/dml_probe.log).

Every file is pinned here: the PyPI wheels to PyPI's own SHA-256; Kokoro's model files (a
GitHub release, which publishes no checksum) to the SHA-256 of the copy Phase 0 downloaded on
2026-11-28; Supertonic's files to Hugging Face's own SHA-256 at the revision supertonic 1.3.1
pins. A file that does not match is deleted and the pack is not installed.

Where: the model files go to %LOCALAPPDATA%\\Tlamatini\\voice_models (the folder the speaking
worker already reads) and the wheels are unpacked into
%LOCALAPPDATA%\\Tlamatini\\voice_packages\\<pack>, which only the speaking worker puts first on
its own sys.path (never the web process). Both editions and every installation on this
computer share them, so a pack downloads once. Her voice's cuBLAS 12 (for the Ear) is unpacked
beside its pack, in voice_packages/her_voice_ear, and only the listening worker loads it.

Contracts (do not weaken):
  * Nothing downloads unless a person asked: ``start()`` is called only by the POST endpoint.
  * Atomic or absent: everything is downloaded and checked in a ``.partial-*`` folder first;
    the pack's marker is written last, and a pack without its marker is not installed.
  * Standard library only, nothing from ``agent.*``: the web process imports no speech library.
  * ``status()``, ``start()``, ``cancel()`` and ``offer()`` never raise into a caller.
"""
import hashlib
import json
import logging
import os
import shutil
import threading
import time
import urllib.request
import zipfile
from collections import namedtuple
from pathlib import Path

log = logging.getLogger(__name__)

Item = namedtuple("Item", "name url size sha256")

# 2 (2026-12-05): her voice also brings the Ear's cuBLAS 12 ("ear" below). A version-1 install
# downloads only what it lacks: its unpacked wheels and its model files stay.
PACK_VERSION = 2
MARKER = ".tlamatini-pack.json"
USER_AGENT = "Tlamatini-voice-packs/1.0"
CHUNK = 1 << 20
TIMEOUT_S = 60
ATTEMPTS = 3
FREE_SPACE_FACTOR = 3.5     # downloads + unpacked wheels + models, at the worst moment

# The engine each pack gives the speaking worker (vms.VOICE_ENGINES values).
ENGINES = {"her_voice": "kokoro", "processor_voice": "supertonic"}
# What the listening worker loads from a pack's "ear" wheels, in this order (cuBLAS needs cuBLASLt).
EAR_LIBRARIES = ("cublasLt64_12.dll", "cublas64_12.dll")

PINS = {
    "her_voice": {
        "wheels": [
            Item("onnxruntime_gpu-1.32.0-cp312-cp312-win_amd64.whl",
                 "https://files.pythonhosted.org/packages/ee/3b/6ce3c2548db5f8f3e639373640fa7f7fcdbcbce7b754971c0b293ab105b5/onnxruntime_gpu-1.32.0-cp312-cp312-win_amd64.whl",
                 157765830, "d8bc5d7668872889d605c1e7253581e021db7dea41a142ad2ab78d6d96f3f289"),
            Item("nvidia_cudnn_cu13-9.28.1.4-py3-none-win_amd64.whl",
                 "https://files.pythonhosted.org/packages/48/9c/26e6bdd31c97c389aa565b49c916be0dec17dd61dad6cd33fee286d1b946/nvidia_cudnn_cu13-9.28.1.4-py3-none-win_amd64.whl",
                 407065099, "73d874c6bd8a1c75ca040228f77c4e163efe9bab3b65bd85914e2b7334ac68ee"),
            Item("nvidia_cublas-13.10.0.20-py3-none-win_amd64.whl",
                 "https://files.pythonhosted.org/packages/12/39/e1b1b4adb8b171894d9a89035df0596d448cf73dc403802d24dbe30cc0be/nvidia_cublas-13.10.0.20-py3-none-win_amd64.whl",
                 427284863, "c310b749eea855b88fafb906de08d6819b87216c6711640771764fea5dcd8546"),
            Item("nvidia_cufft-12.5.0.14-py3-none-win_amd64.whl",
                 "https://files.pythonhosted.org/packages/94/79/8f2a7125f560b86571c0be3dbf10e33041187bc4a8cf66107541fe8e5cce/nvidia_cufft-12.5.0.14-py3-none-win_amd64.whl",
                 164476208, "78e7585159ecf37d73af1ce43a5dea7fd3360e1af71cde08f070c07966a336bc"),
            Item("nvidia_curand-10.4.5.25-py3-none-win_amd64.whl",
                 "https://files.pythonhosted.org/packages/ee/b6/5b38490991b6875ae60c4f41e190ac91cadd1e6a1324b152999cc4a3f580/nvidia_curand-10.4.5.25-py3-none-win_amd64.whl",
                 77330709, "f6a02a70f5b9715235df31a164a4bf3237a45be1600a5f435f5e4a0d8682eb22"),
            Item("nvidia_cuda_nvrtc-13.5.37-py3-none-win_amd64.whl",
                 "https://files.pythonhosted.org/packages/9f/6c/241c5155199a6de55bad8862213ed64b487dc9526aae817e4af31afea1a4/nvidia_cuda_nvrtc-13.5.37-py3-none-win_amd64.whl",
                 49248991, "e8e6c10b251385707ae3abd7b4ee118de6736fd7678d0f0f4eab4d759f679c21"),
            Item("nvidia_cuda_runtime-13.5.37-py3-none-win_amd64.whl",
                 "https://files.pythonhosted.org/packages/35/99/e07dd9565d2e0317c1a62ff39ae9fc0542c048f74bcfc777c8be97710347/nvidia_cuda_runtime-13.5.37-py3-none-win_amd64.whl",
                 2780254, "f225d3fa5ea6bfbb58fc4979ef72375cbe661d9107f0d8a4ff22cc151525e4a9"),
            Item("kokoro_onnx-0.6.1-py3-none-any.whl",
                 "https://files.pythonhosted.org/packages/60/e1/a27e5a70a525a5ee1fd5357596f07b724d02ff317f134e86cb6e3d9db968/kokoro_onnx-0.6.1-py3-none-any.whl",
                 26084, "50c8de4950d601df41428ee5462a48c8a78bef441bf671f2492e070ef44d8a32"),
            Item("espeakng_loader-0.2.4-py3-none-win_amd64.whl",
                 "https://files.pythonhosted.org/packages/9d/ed/a3d872fbad4f3a3f3db0e8c31768ab14e77cd77306de16b8b20b1e1df7ea/espeakng_loader-0.2.4-py3-none-win_amd64.whl",
                 9437292, "41f1e08ac9deda2efd1ea9de0b81dab9f5ae3c4b24284f76533d0a7b1dd7abd7"),
            Item("phonemizer-3.6.0-py3-none-any.whl",
                 "https://files.pythonhosted.org/packages/9b/70/681cea1684270c8d70b4e0fd7f17aaeb4e97fa9fc17b7bc2a6dee6a74e96/phonemizer-3.6.0-py3-none-any.whl",
                 125087, "efb0703d3204f334756cafc9c97390c588446469c69214af4092836ca128cbab"),
            Item("dlinfo-2.0.0-py3-none-any.whl",
                 "https://files.pythonhosted.org/packages/da/90/022c79d6e5e6f843268c10b84d4a021ee3afba0621d3c176d3ff2024bfc8/dlinfo-2.0.0-py3-none-any.whl",
                 3654, "b32cc18e3ea67c0ca9ca409e5b41eed863bd1363dbc9dd3de90fedf11b61e7bc"),
        ],
        "files": [
            Item("kokoro_gpu/kokoro-v1.0.fp16-gpu.onnx",
                 "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.fp16-gpu.onnx",
                 177464787, "c1610a859f3bdea01107e73e50100685af38fff88f5cd8e5c56df109ec880204"),
            Item("kokoro/voices-v1.0.bin",
                 "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin",
                 28214398, "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d"),
        ],
        # The Ear's library (2026-12-05): ctranslate2 4.8 (faster-whisper) is built for CUDA 12 and
        # needs cublas64_12.dll; without it speech is recognized on the processor. 12.9.2.10 is the
        # newest cuBLAS 12 with a Windows wheel. Unpacked beside the pack (ear_dir), never inside it,
        # so the speaking worker never meets CUDA 12.
        "ear": [
            Item("nvidia_cublas_cu12-12.9.2.10-py3-none-win_amd64.whl",
                 "https://files.pythonhosted.org/packages/20/e2/fc9a0e985249d873150276d5afb02e39a66817fedbf1a385724393e505ed/nvidia_cublas_cu12-12.9.2.10-py3-none-win_amd64.whl",
                 553162896, "623f43027d40d44ceadf0043f002bd25cf353e8f13ce90b9a87057019f560661"),
        ],
    },
    "processor_voice": {
        "wheels": [
            Item("supertonic-1.3.1-py3-none-any.whl",
                 "https://files.pythonhosted.org/packages/8f/9f/d3c0367115b378d09a3866502609841c283fbd48c5b8f58902a03f81b752/supertonic-1.3.1-py3-none-any.whl",
                 51871, "0079c9d4166008b8a6eeae95f20c092148786b7232192dd3dd9f358960c6c077"),
        ],
        "files": [
            Item("supertonic-3/config.json",
                 "https://huggingface.co/Supertone/supertonic-3/resolve/724fb5abbf5502583fb520898d45929e62f02c0b/config.json",
                 174, "4099082b107a9d4029849ac76b89eca65e03732660969c2babe5bf308c7357f2"),
            Item("supertonic-3/LICENSE",
                 "https://huggingface.co/Supertone/supertonic-3/resolve/724fb5abbf5502583fb520898d45929e62f02c0b/LICENSE",
                 15007, "0d944a9110fed9a9602d60e0423a272903e7bd21ab060490774efc77c2275e9f"),
            Item("supertonic-3/onnx/duration_predictor.onnx",
                 "https://huggingface.co/Supertone/supertonic-3/resolve/724fb5abbf5502583fb520898d45929e62f02c0b/onnx/duration_predictor.onnx",
                 3700147, "c3eb91414d5ff8a7a239b7fe9e34e7e2bf8a8140d8375ffb14718b1c639325db"),
            Item("supertonic-3/onnx/text_encoder.onnx",
                 "https://huggingface.co/Supertone/supertonic-3/resolve/724fb5abbf5502583fb520898d45929e62f02c0b/onnx/text_encoder.onnx",
                 36416150, "c7befd5ea8c3119769e8a6c1486c4edc6a3bc8365c67621c881bbb774b9902ff"),
            Item("supertonic-3/onnx/vector_estimator.onnx",
                 "https://huggingface.co/Supertone/supertonic-3/resolve/724fb5abbf5502583fb520898d45929e62f02c0b/onnx/vector_estimator.onnx",
                 256534781, "883ac868ea0275ef0e991524dc64f16b3c0376efd7c320af6b53f5b780d7c61c"),
            Item("supertonic-3/onnx/vocoder.onnx",
                 "https://huggingface.co/Supertone/supertonic-3/resolve/724fb5abbf5502583fb520898d45929e62f02c0b/onnx/vocoder.onnx",
                 101424195, "085de76dd8e8d5836d6ca66826601f615939218f90e519f70ee8a36ed2a4c4ba"),
            Item("supertonic-3/onnx/tts.json",
                 "https://huggingface.co/Supertone/supertonic-3/resolve/724fb5abbf5502583fb520898d45929e62f02c0b/onnx/tts.json",
                 8253, "42078d3aef1cd43ab43021f3c54f47d2d75ceb4e75f627f118890128b06a0d09"),
            Item("supertonic-3/onnx/unicode_indexer.json",
                 "https://huggingface.co/Supertone/supertonic-3/resolve/724fb5abbf5502583fb520898d45929e62f02c0b/onnx/unicode_indexer.json",
                 277676, "9bf7346e43883a81f8645c81224f786d43c5b57f3641f6e7671a7d6c493cb24f"),
            Item("supertonic-3/voice_styles/F1.json",
                 "https://huggingface.co/Supertone/supertonic-3/resolve/724fb5abbf5502583fb520898d45929e62f02c0b/voice_styles/F1.json",
                 292046, "bbdec6ee00231c2c742ad05483df5334cab3b52fda3ba38e6a07059c4563dbc2"),
            Item("supertonic-3/voice_styles/F2.json",
                 "https://huggingface.co/Supertone/supertonic-3/resolve/724fb5abbf5502583fb520898d45929e62f02c0b/voice_styles/F2.json",
                 292423, "7c722c6a72707b1a77f035d67f0d1351ba187738e06f7683e8c72b1df3477fc6"),
            Item("supertonic-3/voice_styles/F3.json",
                 "https://huggingface.co/Supertone/supertonic-3/resolve/724fb5abbf5502583fb520898d45929e62f02c0b/voice_styles/F3.json",
                 290794, "12f6ef2573baa2defa1128069cb59f203e3ab67c92af77b42df8a0e3a2f7c6ab"),
            Item("supertonic-3/voice_styles/F4.json",
                 "https://huggingface.co/Supertone/supertonic-3/resolve/724fb5abbf5502583fb520898d45929e62f02c0b/voice_styles/F4.json",
                 291808, "c2fa764c1225a76dfc3e2c73e8aa4f70d9ee48793860eb34c295fff01c2e032b"),
            Item("supertonic-3/voice_styles/F5.json",
                 "https://huggingface.co/Supertone/supertonic-3/resolve/724fb5abbf5502583fb520898d45929e62f02c0b/voice_styles/F5.json",
                 291479, "45966e73316415626cf41a7d1c6f3b4c70dbc1ba2bee5c1978ef0ce33244fc8d"),
        ],
    },
}


# Smart Turn (8 MB) is not a pack: the installer carries it beside Tlamatini.exe in
# voice_models\smart-turn (Angela, 2026-12-04). build.py reads this pin, takes the file from the
# build machine (or downloads it), checks it, and refuses to package without it. Pipecat's model,
# BSD 2-Clause; its SHA-256 is Hugging Face's own LFS checksum.
SMART_TURN = Item("smart-turn/smart-turn-v3.2-cpu.onnx",
                  "https://huggingface.co/pipecat-ai/smart-turn-v3/resolve/main/smart-turn-v3.2-cpu.onnx",
                  8679182, "2bb026316b14a660486a75b1733cd3fbab8c2fd0314dc9af7be49f8cca967e4f")


# Everything the page may show, in this edition's language: the Spanish edition translates only
# these texts. Every answer also carries its code, so the page and the tests tell them apart.
MESSAGES = {
    "profile_no_gpu": "the voice profile says this computer has no graphics card",
    "no_driver": "this computer has no NVIDIA graphics card driver",
    "driver_silent": "the NVIDIA driver did not say which CUDA it supports",
    "old_driver": "the NVIDIA driver supports CUDA {cuda}; her voice needs 13.0 or newer. Update the graphics card driver.",
    "driver_unasked": "the NVIDIA driver could not be asked ({why})",
    "old_card": "this graphics card (compute {compute}) is older than her voice's libraries support: "
                "GeForce 16 or 20 series and newer.",
    "unknown_pack": "unknown voice pack",
    "no_card": "her own voice needs an NVIDIA graphics card that can run it: {why}",
    "no_root": "LOCALAPPDATA is not set: there is nowhere to put the voice files",
    "disk_space": "not enough free disk space: the download needs about {need:.1f} GB free, this disk has {free:.1f} GB",
    "incomplete": "{name}: only {got} of {size} bytes arrived ({why})",
    "checksum": "{name} does not match its pinned SHA-256: it was deleted and nothing was installed",
    "unsafe": "{name} holds an unsafe path: {path}",
    "failed": "{why}",
}


def message(code, **values):
    try:
        return MESSAGES[code].format(**values)
    except (KeyError, IndexError, ValueError):
        return code


class Cancelled(Exception):
    """The person cancelled the download."""


class PackError(RuntimeError):
    """A download that cannot be installed; ``code`` says why (MESSAGES)."""

    def __init__(self, code, **values):
        super().__init__(message(code, **values))
        self.code = code


_LOCK = threading.Lock()
_CANCEL = {pack: threading.Event() for pack in PINS}
_STATE = {pack: {"state": "idle", "done": 0, "total": 0, "file": "", "error": "", "code": ""} for pack in PINS}


# ------------------------------------------------------------------ where
def app_root():
    """%LOCALAPPDATA%\\Tlamatini, or TLAMATINI_VOICE_PACK_ROOT (tests); None when unknown."""
    explicit = os.environ.get("TLAMATINI_VOICE_PACK_ROOT", "").strip()
    if explicit:
        return Path(explicit)
    local = os.environ.get("LOCALAPPDATA", "").strip()
    return Path(local) / "Tlamatini" if local else None


def models_dir():
    root = app_root()
    return root / "voice_models" if root else None


def packages_dir(pack):
    root = app_root()
    return root / "voice_packages" / pack if root else None


def ear_dir(pack):
    """Where a pack's libraries for the listening worker go: beside the pack, never inside it, so
    the speaking worker's search for NVIDIA folders never finds CUDA 12."""
    root = app_root()
    return root / "voice_packages" / (pack + "_ear") if root else None


def download_bytes(pack):
    """Everything the pack holds."""
    pins = PINS[pack]
    return sum(item.size for kind in ("wheels", "ear", "files") for item in pins.get(kind, []))


def _in_place(path, item):
    try:
        return path.is_file() and path.stat().st_size == item.size
    except OSError:
        return False


def _unpacked(pack):
    """The wheels an earlier install of ``pack`` (any version) already unpacked, as its marker
    lists them; an empty set when there is none."""
    try:
        data = json.loads((packages_dir(pack) / MARKER).read_text(encoding="utf-8"))
        if data.get("pack") != pack:
            return set()
        names = set(data.get("wheels") or [])
        ear = ear_dir(pack)
        if ear is not None and ear.is_dir():
            names |= set(data.get("ear") or [])
        return names
    except (OSError, ValueError, TypeError, AttributeError):
        return set()


def _plan(pack):
    """The wheels a download fetches now, as (wheels, ear wheels): all of them the first time;
    after an earlier version only the kinds it lacks (a kind is unpacked whole or kept whole)."""
    pins, have = PINS[pack], _unpacked(pack)
    wheels = [] if all(item.name in have for item in pins["wheels"]) else list(pins["wheels"])
    ear = pins.get("ear", [])
    ear = [] if all(item.name in have for item in ear) else list(ear)
    return wheels, ear


def needed_bytes(pack):
    """What downloading ``pack`` fetches now: all of it the first time; after an earlier version
    only what that version lacks (2026-12-05). Never raises."""
    try:
        wheels, ear = _plan(pack)
        models = models_dir()
        files = [item for item in PINS[pack]["files"] if models is None or not _in_place(models / item.name, item)]
        return sum(item.size for item in wheels + ear + files)
    except Exception:  # noqa: BLE001 - the whole pack is the safe answer
        return download_bytes(pack)


MIN_CUDA_DRIVER = 13000     # her voice's NVIDIA libraries are CUDA 13: the driver must support 13.0
MIN_COMPUTE = (7, 5)        # CUDA 13 runs on Turing (GeForce 16 and 20 series) and newer cards
_GPU = {}


def _system32():
    return os.path.join(os.environ.get("SystemRoot") or os.environ.get("WINDIR") or r"C:\Windows", "System32")


def gpu_check():
    """Can this computer's NVIDIA card run her voice? ``{"ok", "reason", ...}``; cached, never raises.

    Asks the NVIDIA driver without starting CUDA in this process (a started CUDA would keep a
    laptop's graphics card awake): nvcuda.dll's CUDA version must be 13.0 or newer, and NVML's
    compute capability of the first card 7.5 or newer. What cannot be asked counts as able:
    unknown hardware is not the worst case. TLAMATINI_VOICE_PROFILE's "gpu" (tests, the
    modest-computer profile) wins."""
    raw = os.environ.get("TLAMATINI_VOICE_PROFILE", "").strip()
    if raw.startswith("{"):
        try:
            gpu = json.loads(raw).get("gpu")
        except ValueError:
            gpu = None
        if isinstance(gpu, bool):
            return _gpu(gpu, "" if gpu else "profile_no_gpu")
    if "result" not in _GPU:
        _GPU["result"] = _ask_driver()
    return dict(_GPU["result"])


def _gpu(ok, code, **values):
    return {"ok": ok, "code": code, "reason": message(code, **values) if code else ""}


def _ask_driver():
    path = os.path.join(_system32(), "nvcuda.dll")
    if not os.path.isfile(path):
        return _gpu(False, "no_driver")
    try:
        import ctypes
        cuda = ctypes.WinDLL(path)
        version = ctypes.c_int(0)
        if cuda.cuDriverGetVersion(ctypes.byref(version)) != 0:
            return _gpu(False, "driver_silent")
        cuda_version = "%d.%d" % (version.value // 1000, version.value % 1000 // 10)
        if version.value < MIN_CUDA_DRIVER:
            return dict(_gpu(False, "old_driver", cuda=cuda_version), driver_cuda=cuda_version)
    except Exception as exc:  # noqa: BLE001 - not Windows, or a driver that cannot be asked
        return _gpu(False, "driver_unasked", why=str(exc)[:120])
    result = dict(_gpu(True, ""), driver_cuda=cuda_version)
    compute = _compute_capability()
    if compute is not None:
        result["compute"] = "%d.%d" % compute
        if compute < MIN_COMPUTE:
            result.update(_gpu(False, "old_card", compute=result["compute"]))
    return result


def _compute_capability():
    """The first card's (major, minor) compute capability from NVML, or None when unknown."""
    try:
        import ctypes
        nvml = ctypes.WinDLL(os.path.join(_system32(), "nvml.dll"))
        if nvml.nvmlInit_v2() != 0:
            return None
        try:
            handle = ctypes.c_void_p()
            major, minor = ctypes.c_int(0), ctypes.c_int(0)
            if nvml.nvmlDeviceGetHandleByIndex_v2(0, ctypes.byref(handle)) != 0:
                return None
            if nvml.nvmlDeviceGetCudaComputeCapability(handle, ctypes.byref(major), ctypes.byref(minor)) != 0:
                return None
            return (major.value, minor.value)
        finally:
            nvml.nvmlShutdown()
    except Exception:  # noqa: BLE001 - unknown, so it counts as able
        return None


def nvidia_present():
    """An NVIDIA card whose driver and age can run her voice's CUDA 13 libraries."""
    return bool(gpu_check().get("ok"))


# ------------------------------------------------------------- installed
def installed(pack):
    """Its marker says this PACK_VERSION was installed, every model file is in place and the
    Ear's libraries are beside it."""
    try:
        folder, models = packages_dir(pack), models_dir()
        if folder is None or models is None:
            return False
        data = json.loads((folder / MARKER).read_text(encoding="utf-8"))
        if data.get("pack") != pack or data.get("version") != PACK_VERSION:
            return False
        if PINS[pack].get("ear"):
            ear = ear_dir(pack)
            if ear is None or not all(any(ear.rglob(name)) for name in EAR_LIBRARIES):
                return False
        return all((models / item.name).is_file() and (models / item.name).stat().st_size == item.size
                   for item in PINS[pack]["files"])
    except (OSError, ValueError, KeyError):
        return False


def package_dirs():
    """The unpacked wheels of every installed pack, her voice first: the speaking worker puts
    them first on its own sys.path (TLAMATINI_VOICE_PACKAGES)."""
    return [str(packages_dir(pack)) for pack in ("her_voice", "processor_voice") if installed(pack)]


def ear_dll_dirs():
    """The folders holding the Ear's cuBLAS 12 when her voice files are installed, else []
    (2026-12-05): the listening worker loads it from there (TLAMATINI_EAR_DLL_DIRS). Never raises."""
    try:
        folder = ear_dir("her_voice")
        if folder is None or not installed("her_voice"):
            return []
        return sorted({str(path.parent) for path in folder.rglob(EAR_LIBRARIES[-1])})
    except OSError:
        return []


# ---------------------------------------------------------------- status
def _public(pack):
    with _LOCK:
        state = dict(_STATE[pack])
    now = installed(pack)
    if now and state["state"] in ("idle", "failed", "cancelled"):
        state["state"] = "installed"
    state.update({"installed": now, "download_bytes": needed_bytes(pack) or download_bytes(pack),
                  "engine": ENGINES[pack]})
    return state


def status():
    """Every pack, whether this computer has an NVIDIA card, and where packs go. Never raises."""
    try:
        root = app_root()
        gpu = gpu_check()
        return {"ok": True, "nvidia": bool(gpu.get("ok")), "gpu": gpu, "root": str(root) if root else "",
                "packs": {pack: _public(pack) for pack in PINS}}
    except Exception as exc:  # noqa: BLE001 - a status that cannot be read says so
        return {"ok": False, "error": str(exc)[:300], "packs": {}}


def offer(choice, neural):
    """The pack to offer when her voice could not start, or None.

    ``choice`` is Config -> Voice Mode's voice; ``neural`` whether her own voice started. Her
    voice (auto) is offered only on a computer with an NVIDIA card; the processor voice only
    when it was chosen. Never raises."""
    try:
        if neural:
            return None
        pack = {"auto": "her_voice", "processor": "processor_voice"}.get(choice)
        if pack is None or (pack == "her_voice" and not nvidia_present()):
            return None
        state = _public(pack)
        if state["installed"]:
            return None
        return {"pack": pack, "download_bytes": state["download_bytes"], "state": state["state"],
                "done": state.get("done", 0), "total": state.get("total", 0)}
    except Exception:  # noqa: BLE001 - no offer is the safe answer
        return None


# ----------------------------------------------------------------- start
def start(pack, opener=None):
    """Start downloading ``pack`` in the background, once. Only a person's request calls this."""
    try:
        if pack not in PINS:
            return _refused("unknown_pack")
        if pack == "her_voice":
            gpu = gpu_check()
            if not gpu.get("ok"):
                return _refused("no_card", why=gpu.get("reason") or "")
        root = app_root()
        if root is None:
            return _refused("no_root")
        with _LOCK:
            if _STATE[pack]["state"] in ("downloading", "installing"):
                return {"ok": True, "already": True, "pack": _public_locked(pack)}
        if installed(pack):
            return {"ok": True, "installed": True, "pack": _public(pack)}
        fetch = needed_bytes(pack) or download_bytes(pack)    # an earlier version: only what it lacks
        need = int(fetch * FREE_SPACE_FACTOR)
        probe = root
        while not probe.exists() and probe.parent != probe:
            probe = probe.parent
        free = shutil.disk_usage(str(probe)).free
        if free < need:
            return _refused("disk_space", need=need / 1e9, free=free / 1e9)
        with _LOCK:
            if _STATE[pack]["state"] in ("downloading", "installing"):
                return {"ok": True, "already": True, "pack": _public_locked(pack)}
            _CANCEL[pack].clear()
            _STATE[pack] = {"state": "downloading", "done": 0, "total": fetch, "file": "",
                            "error": "", "code": "", "started": time.time()}
        threading.Thread(target=_run, args=(pack, opener), name="voice-pack-" + pack, daemon=True).start()
        log.info("[VOICE-PACK] Downloading %s (%.0f MB) into %s, as asked.", pack, fetch / 1e6, root)
        return {"ok": True, "started": True, "pack": _public(pack)}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "code": "failed", "error": message("failed", why=str(exc)[:300])}


def _refused(code, **values):
    return {"ok": False, "code": code, "error": message(code, **values)}


def _public_locked(pack):
    state = dict(_STATE[pack])
    state.update({"installed": False, "download_bytes": needed_bytes(pack) or download_bytes(pack),
                  "engine": ENGINES[pack]})
    return state


def cancel(pack):
    """Stop a download; what was downloaded is deleted."""
    if pack in _CANCEL:
        _CANCEL[pack].set()
    return status()


def _set(pack, **values):
    with _LOCK:
        _STATE[pack].update(values)


def _check(pack):
    if _CANCEL[pack].is_set():
        raise Cancelled()


# ------------------------------------------------------------- download
def _open(url, headers):
    return urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=TIMEOUT_S)


def _sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(CHUNK), b""):
            digest.update(block)
    return digest.hexdigest()


def _matches(path, item):
    try:
        return path.is_file() and path.stat().st_size == item.size and _sha256(path) == item.sha256
    except OSError:
        return False


def _from_cache(item, dest):
    """TLAMATINI_VOICE_PACK_CACHE: folders with files already downloaded (tests, a second
    edition). A file is taken only when its size and SHA-256 match the pin."""
    for folder in os.environ.get("TLAMATINI_VOICE_PACK_CACHE", "").split(os.pathsep):
        if not folder.strip():
            continue
        candidate = Path(folder.strip()) / Path(item.name).name
        if _matches(candidate, item):
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(candidate, dest)
            log.info("[VOICE-PACK] %s taken from this computer: %s", item.name, candidate)
            return True
    return False


def _download(pack, item, dest, base, opener=None):
    """``item`` into ``dest``: resumed with a Range request after a broken connection, then
    checked against its pinned size and SHA-256 (a file that does not match is deleted)."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    open_url = opener or _open
    problem = None
    for attempt in range(ATTEMPTS):
        _check(pack)
        have = dest.stat().st_size if dest.exists() else 0
        if have > item.size:
            dest.unlink()
            have = 0
        if have == item.size:
            break
        headers = {"User-Agent": USER_AGENT}
        if have:
            headers["Range"] = "bytes=%d-" % have
        try:
            with open_url(item.url, headers) as response:
                if have and getattr(response, "status", 200) != 206:
                    have = 0                       # the server sent the whole file again
                with open(dest, "ab" if have else "wb") as out:
                    written = have
                    while True:
                        _check(pack)
                        block = response.read(CHUNK)
                        if not block:
                            break
                        out.write(block)
                        written += len(block)
                        _set(pack, done=base + written, file=item.name)
        except Cancelled:
            raise
        except Exception as exc:  # noqa: BLE001 - try again, then say why
            problem = exc
            log.warning("[VOICE-PACK] %s: attempt %d failed (%s).", item.name, attempt + 1, exc)
            time.sleep(min(8, 2 ** attempt))
    size = dest.stat().st_size if dest.exists() else 0
    if size != item.size:
        raise PackError("incomplete", name=item.name, got=size, size=item.size, why=problem or "connection closed")
    if _sha256(dest) != item.sha256:
        dest.unlink()
        raise PackError("checksum", name=item.name)


def _unpack(wheel, target, pack):
    """A wheel is a zip file: its files go to ``target`` exactly as pip --target puts them."""
    with zipfile.ZipFile(wheel) as archive:
        for info in archive.infolist():
            _check(pack)
            if info.is_dir():
                continue
            parts = info.filename.replace("\\", "/").split("/")
            if parts[0].endswith(".data"):            # <name>.data/purelib|platlib/... -> root
                if len(parts) > 2 and parts[1] in ("purelib", "platlib"):
                    parts = parts[2:]
                else:
                    continue
            relative = Path(*parts)
            if relative.is_absolute() or ".." in relative.parts or relative.drive:
                raise PackError("unsafe", name=wheel.name, path=info.filename)
            out = target / relative
            out.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(info) as source, open(out, "wb") as sink:
                shutil.copyfileobj(source, sink, CHUNK)


# Windows' antivirus reads every new library for a moment, and while it does, a folder holding
# that library cannot be moved or deleted. A finished download must not be thrown away for
# that: the install waits, at most HELD_WAIT_S (2026-12-05).
HELD_WAIT_S = 60.0


def _patiently(action, *args):
    """action(*args), retried while Windows still holds one of the new files (PermissionError),
    for at most HELD_WAIT_S; after that the error is said as before."""
    deadline, said = time.monotonic() + HELD_WAIT_S, False
    while True:
        try:
            return action(*args)
        except PermissionError:
            if time.monotonic() >= deadline:
                raise
            if not said:
                log.info("[VOICE-PACK] Windows is still checking the new files (antivirus); "
                         "waiting up to %.0f s.", HELD_WAIT_S)
                said = True
            time.sleep(0.5)


def _run(pack, opener=None):
    root = app_root()
    partial = root / "voice_packages" / (".partial-%s-%d" % (pack, os.getpid()))
    started = time.monotonic()
    try:
        shutil.rmtree(partial, ignore_errors=True)
        models = models_dir()
        pins = PINS[pack]
        wheels, ear = _plan(pack)          # an earlier version's unpacked wheels stay (2026-12-05)
        base = 0
        items = [("wheels", item) for item in wheels] + [("ear", item) for item in ear] + \
                [("files", item) for item in pins["files"]]
        for kind, item in items:
            _check(pack)
            dest = partial / kind / item.name
            if kind == "files" and _matches(models / item.name, item):
                continue                       # already in place from an earlier install
            if not _from_cache(item, dest):
                _download(pack, item, dest, base, opener)
            base += item.size
            _set(pack, done=base, file=item.name)
        _set(pack, state="installing", file="")
        for kind, chosen, staging in (("wheels", wheels, partial / "packages"),
                                      ("ear", ear, partial / "ear_packages")):
            if chosen:
                staging.mkdir(parents=True, exist_ok=True)
                for item in chosen:
                    _unpack(partial / kind / item.name, staging, pack)
        _check(pack)
        for item in pins["files"]:
            source = partial / "files" / item.name
            if source.is_file():
                target = models / item.name
                target.parent.mkdir(parents=True, exist_ok=True)
                _patiently(os.replace, source, target)
        folder = packages_dir(pack)
        for staging, target in ((partial / "packages", folder), (partial / "ear_packages", ear_dir(pack))):
            if staging.is_dir():               # a kind that was kept is not touched
                if target.exists():
                    _patiently(shutil.rmtree, target)
                target.parent.mkdir(parents=True, exist_ok=True)
                _patiently(os.replace, staging, target)
        folder.mkdir(parents=True, exist_ok=True)
        marker = {"pack": pack, "version": PACK_VERSION, "installed_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                  "wheels": [item.name for item in pins["wheels"]],
                  "ear": [item.name for item in pins.get("ear", [])],
                  "files": [item.name for item in pins["files"]]}
        (folder / MARKER).write_text(json.dumps(marker, indent=1), encoding="utf-8")
        outcome = {"state": "installed", "done": base}
        log.info("[VOICE-PACK] %s installed in %.0f s (%s).", pack, time.monotonic() - started, folder)
    except Cancelled:
        outcome = {"state": "cancelled"}
        log.info("[VOICE-PACK] %s: download cancelled; the partial files were deleted.", pack)
    except Exception as exc:  # noqa: BLE001 - the page shows why
        code = getattr(exc, "code", "failed")
        outcome = {"state": "failed", "code": code,
                   "error": str(exc)[:300] if isinstance(exc, PackError) else message("failed", why=str(exc)[:300])}
        log.warning("[VOICE-PACK] %s could not be installed (%s): %s", pack, code, exc)
    finally:
        try:
            _patiently(shutil.rmtree, partial)
        except OSError:                    # already gone, or still held after the wait
            pass
    _set(pack, file="", **outcome)          # said only once the temporary files are gone
