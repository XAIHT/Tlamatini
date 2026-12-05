# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Voice Mode day 5: her voice files (voice_packs.py, voice_packs_views.py), 2026-12-04.

Angela's decision: installed Tlamatini ships without her voice files; the first Talk on a
computer with an NVIDIA card asks once, Config -> Voice Mode always offers them, the processor
voice is asked only when chosen, and Smart Turn goes inside the installer.

Nothing here touches the network or the real %LOCALAPPDATA%: downloads go to a temporary
TLAMATINI_VOICE_PACK_ROOT through a fake opener that serves small made-up files whose pins
are swapped in for the test. The same file runs in both editions. Run in a verified visible
foreground console.
"""
import ctypes
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zipfile

from asgiref.testing import ApplicationCommunicator
from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from agent import voice_brain
from agent import voice_mode_consumer as consumer
from agent import voice_mode_runtime as runtime
from agent import voice_packs
from agent.test_voice_brain import FakeMouth, load_mouth
from agent.test_voice_mode import FakeEar, load_ear

AGENT = Path(__file__).resolve().parent
REPO = AGENT.parents[1]


def read(path):
    return Path(path).read_text(encoding="utf-8")


def wheel(files):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, content in files.items():
            archive.writestr(name, content)
    return buffer.getvalue()


def pin(name, content):
    return voice_packs.Item(name, "https://example.test/" + Path(name).name, len(content),
                            hashlib.sha256(content).hexdigest())


class FakeResponse(io.BytesIO):
    def __init__(self, data, status=200, broken_after=None):
        super().__init__(data)
        self.status = status
        self.broken_after = broken_after

    def read(self, size=-1):
        if self.broken_after is not None:
            if self.tell() >= self.broken_after:
                raise OSError("the connection was reset")
            size = min(size if size and size > 0 else self.broken_after, self.broken_after - self.tell())
        return super().read(size)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


class FakeOpener:
    """Serves fixed bytes by URL. ``broken``: {url: n} - that URL's first answer breaks after
    n bytes; ``gate``: every request waits for it (a download that can be cancelled)."""

    def __init__(self, files, broken=None, gate=None):
        self.files, self.broken, self.gate, self.calls = files, dict(broken or {}), gate, []

    def __call__(self, url, headers):
        self.calls.append((url, dict(headers)))
        if self.gate is not None:
            self.gate.wait(10)
        body = self.files[url]
        start = int(headers["Range"].split("=")[1].rstrip("-")) if "Range" in headers else 0
        return FakeResponse(body[start:], 206 if start else 200, self.broken.pop(url, None))


LIBRARY = wheel({"fakevoice/__init__.py": b"VALUE = 1\n", "fakevoice-1.0.dist-info/METADATA": b"Name: fakevoice\n"})
NVIDIA = wheel({"fakenv-1.0.data/purelib/nvidia/cu13/bin/x86_64/fake64_13.dll": b"MZ" + b"0" * 4000,
                "fakenv-1.0.dist-info/RECORD": b""})
MODEL = b"onnx" * 5000
FILES = {"https://example.test/fakevoice-1.0-py3-none-any.whl": LIBRARY,
         "https://example.test/fakenv-1.0-py3-none-win_amd64.whl": NVIDIA,
         "https://example.test/fake.onnx": MODEL}
TEST_PINS = {"wheels": [pin("fakevoice-1.0-py3-none-any.whl", LIBRARY), pin("fakenv-1.0-py3-none-win_amd64.whl", NVIDIA)],
             "files": [pin("kokoro_gpu/fake.onnx", MODEL)]}
# Version 2 (2026-12-05): her voice files also bring the Ear's cuBLAS 12, unpacked beside the pack.
EAR = wheel({"nvidia/cublas/bin/cublasLt64_12.dll": b"MZ" + b"1" * 3000,
             "nvidia/cublas/bin/cublas64_12.dll": b"MZ" + b"2" * 3000,
             "fakecublas-1.0.dist-info/RECORD": b""})
EAR_PINS = dict(TEST_PINS, ear=[pin("fakecublas-1.0-py3-none-win_amd64.whl", EAR)])
EAR_FILES = dict(FILES, **{"https://example.test/fakecublas-1.0-py3-none-win_amd64.whl": EAR})


class PackTestBase(unittest.TestCase):
    """A temporary pack root, fresh states, an NVIDIA card (the profile says so)."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="tlm_packs_"))
        self.addCleanup(shutil.rmtree, self.root, True)
        env = patch.dict(os.environ, {"TLAMATINI_VOICE_PACK_ROOT": str(self.root), "TLAMATINI_VOICE_PACK_CACHE": "",
                                      "TLAMATINI_VOICE_PROFILE": json.dumps({"gpu": True})})
        env.start()
        self.addCleanup(env.stop)
        for pack in voice_packs.PINS:
            voice_packs._STATE[pack] = {"state": "idle", "done": 0, "total": 0, "file": "", "error": ""}
            voice_packs._CANCEL[pack].clear()

    def use_test_pins(self):
        pins = patch.dict(voice_packs.PINS, {"her_voice": TEST_PINS})
        pins.start()
        self.addCleanup(pins.stop)

    def wait(self, pack, states, timeout=15):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            state = voice_packs.status()["packs"][pack]["state"]
            if state in states:
                return state
            time.sleep(0.02)
        self.fail("%s never reached %s (now %s)" % (pack, states, voice_packs.status()["packs"][pack]))


# ------------------------------------------------------------------ the pins
class MessageTests(unittest.TestCase):
    def test_every_code_has_its_text_in_this_editions_language(self):
        for code in ("profile_no_gpu", "no_driver", "driver_silent", "old_driver", "driver_unasked", "old_card",
                     "unknown_pack", "no_card", "no_root", "disk_space", "incomplete", "checksum", "unsafe", "failed"):
            self.assertIn(code, voice_packs.MESSAGES)
        self.assertIn("2.5", voice_packs.message("disk_space", need=2.5, free=1.0))
        self.assertEqual(voice_packs.message("not_a_code"), "not_a_code")


class PinTests(unittest.TestCase):
    HOSTS = ("https://files.pythonhosted.org/", "https://github.com/thewh1teagle/kokoro-onnx/",
             "https://huggingface.co/Supertone/supertonic-3/", "https://huggingface.co/pipecat-ai/smart-turn-v3/")

    def test_every_file_is_pinned_to_a_known_place_a_size_and_a_sha256(self):
        items = [item for pins in voice_packs.PINS.values() for kind in ("wheels", "ear", "files")
                 for item in pins.get(kind, [])]
        items.append(voice_packs.SMART_TURN)
        for item in items:
            with self.subTest(item=item.name):
                self.assertTrue(item.url.startswith(self.HOSTS), item.url)
                self.assertGreater(item.size, 0)
                self.assertRegex(item.sha256, r"^[0-9a-f]{64}$")
        names = [item.name for item in items]
        self.assertEqual(len(names), len(set(names)))

    def test_her_voice_brings_the_gpu_runtime_and_nvidias_libraries(self):
        names = " ".join(item.name for item in voice_packs.PINS["her_voice"]["wheels"])
        for library in ("onnxruntime_gpu", "nvidia_cudnn_cu13", "nvidia_cublas", "nvidia_cufft", "nvidia_curand",
                        "nvidia_cuda_nvrtc", "nvidia_cuda_runtime", "kokoro_onnx"):
            self.assertIn(library, names)
        self.assertEqual({item.name for item in voice_packs.PINS["her_voice"]["files"]},
                         {"kokoro_gpu/kokoro-v1.0.fp16-gpu.onnx", "kokoro/voices-v1.0.bin"})
        # The Ear's library: ctranslate2 4.8 is built for CUDA 12 (2026-12-05).
        self.assertEqual([item.name for item in voice_packs.PINS["her_voice"]["ear"]],
                         ["nvidia_cublas_cu12-12.9.2.10-py3-none-win_amd64.whl"])

    def test_the_sizes_angela_was_told(self):
        self.assertTrue(2.0e9 < voice_packs.download_bytes("her_voice") < 2.1e9)   # with the Ear's cuBLAS 12
        self.assertTrue(0.35e9 < voice_packs.download_bytes("processor_voice") < 0.45e9)
        self.assertEqual(voice_packs.SMART_TURN.size, 8679182)

    def test_the_processor_voice_has_female_voices_only(self):
        styles = [item.name for item in voice_packs.PINS["processor_voice"]["files"] if "voice_styles" in item.name]
        self.assertEqual(sorted(Path(name).stem for name in styles), ["F1", "F2", "F3", "F4", "F5"])


# --------------------------------------------------------------- downloading
class DownloadTests(PackTestBase):
    def test_a_pack_downloads_is_checked_and_installed_marker_last(self):
        self.use_test_pins()
        opener = FakeOpener(FILES)
        started = voice_packs.start("her_voice", opener)
        self.assertTrue(started["ok"], started)
        self.assertEqual(self.wait("her_voice", ("installed", "failed")), "installed")
        folder = self.root / "voice_packages" / "her_voice"
        self.assertTrue((folder / "fakevoice" / "__init__.py").is_file())
        self.assertTrue((folder / "nvidia" / "cu13" / "bin" / "x86_64" / "fake64_13.dll").is_file())   # .data/purelib
        self.assertEqual((self.root / "voice_models" / "kokoro_gpu" / "fake.onnx").read_bytes(), MODEL)
        marker = json.loads((folder / voice_packs.MARKER).read_text(encoding="utf-8"))
        self.assertEqual((marker["pack"], marker["version"]), ("her_voice", voice_packs.PACK_VERSION))
        self.assertTrue(voice_packs.installed("her_voice"))
        self.assertEqual(voice_packs.package_dirs(), [str(folder)])
        self.assertEqual([p.name for p in (self.root / "voice_packages").iterdir()], ["her_voice"])  # no .partial-*

    def test_a_file_that_does_not_match_its_pin_installs_nothing(self):
        self.use_test_pins()
        bad = dict(FILES, **{"https://example.test/fake.onnx": b"x" * len(MODEL)})
        voice_packs.start("her_voice", FakeOpener(bad))
        self.assertEqual(self.wait("her_voice", ("installed", "failed")), "failed")
        self.assertEqual(voice_packs.status()["packs"]["her_voice"]["code"], "checksum")
        self.assertFalse(voice_packs.installed("her_voice"))
        self.assertFalse((self.root / "voice_packages" / "her_voice").exists())
        self.assertFalse((self.root / "voice_models" / "kokoro_gpu" / "fake.onnx").exists())

    def test_a_broken_connection_resumes_where_it_stopped(self):
        self.use_test_pins()
        opener = FakeOpener(FILES, broken={"https://example.test/fake.onnx": 1000})
        voice_packs.start("her_voice", opener)
        self.assertEqual(self.wait("her_voice", ("installed", "failed")), "installed")
        ranges = [headers.get("Range") for url, headers in opener.calls if url.endswith("fake.onnx")]
        self.assertEqual(ranges, [None, "bytes=1000-"])

    def test_cancel_stops_it_and_keeps_nothing(self):
        self.use_test_pins()
        gate = threading.Event()
        voice_packs.start("her_voice", FakeOpener(FILES, gate=gate))
        self.assertEqual(self.wait("her_voice", ("downloading",)), "downloading")
        voice_packs.cancel("her_voice")
        gate.set()
        self.assertEqual(self.wait("her_voice", ("cancelled", "installed", "failed")), "cancelled")
        self.assertFalse(voice_packs.installed("her_voice"))
        self.assertEqual(list((self.root / "voice_packages").glob(".partial-*")), [])

    def test_files_already_on_this_computer_are_used_without_the_network(self):
        self.use_test_pins()
        cache = self.root / "cache"
        cache.mkdir()
        for url, data in FILES.items():
            (cache / url.rsplit("/", 1)[1]).write_bytes(data)
        opener = FakeOpener({})
        with patch.dict(os.environ, {"TLAMATINI_VOICE_PACK_CACHE": str(cache)}):
            voice_packs.start("her_voice", opener)
            self.assertEqual(self.wait("her_voice", ("installed", "failed")), "installed")
        self.assertEqual(opener.calls, [])

    def test_a_new_file_windows_still_holds_is_waited_for_not_thrown_away(self):
        self.use_test_pins()
        real, refused = os.replace, []

        def held(source, target):  # Windows' antivirus still reading a library just unpacked
            if Path(source).name == "packages" and len(refused) < 2:
                refused.append(source)
                raise PermissionError(13, "Access is denied")
            return real(source, target)

        with patch.object(voice_packs.os, "replace", held):
            voice_packs.start("her_voice", FakeOpener(FILES))
            self.assertEqual(self.wait("her_voice", ("installed", "failed")), "installed")
        self.assertEqual(len(refused), 2)
        self.assertTrue(voice_packs.installed("her_voice"))

    def test_a_file_windows_never_lets_go_still_fails_after_the_wait(self):
        self.use_test_pins()
        real = os.replace

        def held(source, target):
            if Path(source).name == "packages":
                raise PermissionError(13, "Access is denied")
            return real(source, target)

        with patch.object(voice_packs.os, "replace", held), patch.object(voice_packs, "HELD_WAIT_S", 0.3):
            voice_packs.start("her_voice", FakeOpener(FILES))
            self.assertEqual(self.wait("her_voice", ("installed", "failed")), "failed")
        self.assertFalse(voice_packs.installed("her_voice"))

    def test_a_wheel_with_an_unsafe_path_is_refused(self):
        evil = wheel({"../escaped.py": b"print('no')\n"})
        pins = {"wheels": [pin("evil-1.0-py3-none-any.whl", evil)], "files": []}
        with patch.dict(voice_packs.PINS, {"her_voice": pins}):
            voice_packs.start("her_voice", FakeOpener({"https://example.test/evil-1.0-py3-none-any.whl": evil}))
            self.assertEqual(self.wait("her_voice", ("installed", "failed")), "failed")
            self.assertEqual(voice_packs.status()["packs"]["her_voice"]["code"], "unsafe")
        self.assertFalse((self.root / "voice_packages" / "escaped.py").exists())

    def test_not_enough_disk_space_is_said_before_anything_downloads(self):
        self.use_test_pins()
        opener = FakeOpener(FILES)
        with patch.object(voice_packs.shutil, "disk_usage", return_value=SimpleNamespace(total=1, used=0, free=1)):
            result = voice_packs.start("her_voice", opener)
        self.assertEqual((result["ok"], result["code"]), (False, "disk_space"))
        self.assertTrue(result["error"])
        self.assertEqual((opener.calls, voice_packs.status()["packs"]["her_voice"]["state"]), ([], "idle"))

    def test_her_voice_is_refused_without_a_card_that_can_run_it(self):
        with patch.dict(os.environ, {"TLAMATINI_VOICE_PROFILE": json.dumps({"gpu": False})}):
            result = voice_packs.start("her_voice", FakeOpener({}))
        self.assertEqual((result["ok"], result["code"]), (False, "no_card"))

    def test_an_unknown_pack_and_a_second_start_while_downloading(self):
        self.assertEqual(voice_packs.start("not_a_pack")["code"], "unknown_pack")
        self.use_test_pins()
        gate = threading.Event()
        voice_packs.start("her_voice", FakeOpener(FILES, gate=gate))
        self.assertTrue(voice_packs.start("her_voice", FakeOpener(FILES))["already"])
        gate.set()
        self.assertEqual(self.wait("her_voice", ("installed", "failed")), "installed")


class EarPackTests(PackTestBase):
    """Her voice files also bring the Ear's cuBLAS 12 (2026-12-05): beside the pack, never inside it,
    and an install of version 1 downloads only that."""

    def use_ear_pins(self):
        pins = patch.dict(voice_packs.PINS, {"her_voice": EAR_PINS})
        pins.start()
        self.addCleanup(pins.stop)

    def test_the_ears_library_goes_beside_the_pack_and_is_found(self):
        self.use_ear_pins()
        voice_packs.start("her_voice", FakeOpener(EAR_FILES))
        self.assertEqual(self.wait("her_voice", ("installed", "failed")), "installed")
        ear = self.root / "voice_packages" / "her_voice_ear" / "nvidia" / "cublas" / "bin"
        self.assertTrue((ear / "cublas64_12.dll").is_file())
        self.assertFalse((self.root / "voice_packages" / "her_voice" / "nvidia" / "cublas").exists())
        self.assertEqual(voice_packs.ear_dll_dirs(), [str(ear)])
        marker = json.loads((self.root / "voice_packages" / "her_voice" / voice_packs.MARKER).read_text(encoding="utf-8"))
        self.assertEqual(marker["ear"], ["fakecublas-1.0-py3-none-win_amd64.whl"])
        self.assertEqual(voice_packs.needed_bytes("her_voice"), 0)

    def test_an_earlier_version_downloads_only_what_it_lacks(self):
        self.use_test_pins()                                   # version 1: no Ear's library
        with patch.object(voice_packs, "PACK_VERSION", 1):
            voice_packs.start("her_voice", FakeOpener(FILES))
            self.assertEqual(self.wait("her_voice", ("installed", "failed")), "installed")
        self.use_ear_pins()                                    # version 2 adds it
        self.assertFalse(voice_packs.installed("her_voice"))
        self.assertEqual(voice_packs.needed_bytes("her_voice"), len(EAR))
        self.assertEqual(voice_packs.offer("auto", False)["download_bytes"], len(EAR))
        opener = FakeOpener(EAR_FILES)
        voice_packs.start("her_voice", opener)
        self.assertEqual(self.wait("her_voice", ("installed", "failed")), "installed")
        self.assertEqual([url for url, _headers in opener.calls],
                         ["https://example.test/fakecublas-1.0-py3-none-win_amd64.whl"])
        self.assertTrue((self.root / "voice_packages" / "her_voice" / "fakevoice" / "__init__.py").is_file())
        self.assertTrue(voice_packs.installed("her_voice"))

    def test_her_voice_without_the_ears_library_is_not_installed(self):
        self.use_ear_pins()
        voice_packs.start("her_voice", FakeOpener(EAR_FILES))
        self.assertEqual(self.wait("her_voice", ("installed", "failed")), "installed")
        shutil.rmtree(self.root / "voice_packages" / "her_voice_ear")
        self.assertFalse(voice_packs.installed("her_voice"))
        self.assertEqual(voice_packs.ear_dll_dirs(), [])
        self.assertEqual(voice_packs.needed_bytes("her_voice"), len(EAR))

    def test_without_her_voice_files_the_ear_gets_nothing(self):
        self.use_ear_pins()
        self.assertEqual(voice_packs.ear_dll_dirs(), [])


# -------------------------------------------------------------- what is offered
class OfferTests(PackTestBase):
    def test_her_voice_is_offered_once_her_own_voice_could_not_start_on_an_nvidia_card(self):
        offer = voice_packs.offer("auto", False)
        self.assertEqual((offer["pack"], offer["download_bytes"]), ("her_voice", voice_packs.download_bytes("her_voice")))
        self.assertIsNone(voice_packs.offer("auto", True))                 # she already speaks
        with patch.dict(os.environ, {"TLAMATINI_VOICE_PROFILE": json.dumps({"gpu": False})}):
            self.assertIsNone(voice_packs.offer("auto", False))             # V1: the browser voice, nothing asked

    def test_the_processor_voice_is_offered_only_when_chosen(self):
        with patch.dict(os.environ, {"TLAMATINI_VOICE_PROFILE": json.dumps({"gpu": False})}):
            self.assertEqual(voice_packs.offer("processor", False)["pack"], "processor_voice")
        for choice in ("orpheus", "browser", "something"):
            self.assertIsNone(voice_packs.offer(choice, False))

    def test_an_installed_pack_is_not_offered(self):
        with patch.object(voice_packs, "installed", return_value=True):
            self.assertIsNone(voice_packs.offer("auto", False))


class GpuCheckTests(unittest.TestCase):
    """The NVIDIA driver is asked without starting CUDA: its CUDA version, then NVML's compute."""

    def setUp(self):
        voice_packs._GPU.clear()
        self.addCleanup(voice_packs._GPU.clear)
        self.folder = Path(tempfile.mkdtemp(prefix="tlm_sys32_"))
        self.addCleanup(shutil.rmtree, self.folder, True)
        env = patch.dict(os.environ, {"TLAMATINI_VOICE_PROFILE": ""})
        env.start()
        self.addCleanup(env.stop)
        system32 = patch.object(voice_packs, "_system32", return_value=str(self.folder))
        system32.start()
        self.addCleanup(system32.stop)

    def driver(self, version, compute):
        (self.folder / "nvcuda.dll").write_bytes(b"MZ")

        def get_version(ref):
            ref._obj.value = version
            return 0

        def capability(handle, major, minor):
            if compute is None:
                return 999
            major._obj.value, minor._obj.value = compute
            return 0

        cuda = SimpleNamespace(cuDriverGetVersion=get_version)
        nvml = SimpleNamespace(nvmlInit_v2=lambda: 0, nvmlDeviceGetHandleByIndex_v2=lambda index, ref: 0,
                               nvmlDeviceGetCudaComputeCapability=capability, nvmlShutdown=lambda: 0)
        return patch.object(ctypes, "WinDLL", lambda path: cuda if path.endswith("nvcuda.dll") else nvml, create=True)

    def test_no_nvidia_driver(self):
        result = voice_packs.gpu_check()
        self.assertEqual((result["ok"], result["code"]), (False, "no_driver"))
        self.assertTrue(result["reason"])

    def test_a_driver_too_old_for_cuda_13_says_update_it(self):
        with self.driver(12080, (8, 9)):
            result = voice_packs.gpu_check()
        self.assertEqual((result["ok"], result["code"], result["driver_cuda"]), (False, "old_driver", "12.8"))
        self.assertIn("12.8", result["reason"])

    def test_a_card_older_than_turing_is_not_offered_her_voice(self):
        with self.driver(13000, (6, 1)):
            result = voice_packs.gpu_check()
        self.assertEqual((result["ok"], result["code"], result["compute"]), (False, "old_card", "6.1"))

    def test_a_new_card_and_an_unknown_compute_both_count_as_able(self):
        with self.driver(13010, (8, 9)):
            self.assertTrue(voice_packs.gpu_check()["ok"])
        voice_packs._GPU.clear()
        with self.driver(13000, None):
            self.assertTrue(voice_packs.gpu_check()["ok"])

    def test_the_voice_profile_wins(self):
        with patch.dict(os.environ, {"TLAMATINI_VOICE_PROFILE": json.dumps({"gpu": True})}):
            self.assertTrue(voice_packs.nvidia_present())
        with patch.dict(os.environ, {"TLAMATINI_VOICE_PROFILE": json.dumps({"gpu": False})}):
            self.assertFalse(voice_packs.nvidia_present())


# --------------------------------------------------------- the speaking worker
class RuntimeTests(unittest.TestCase):
    def test_the_speaking_worker_gets_the_installed_packs_first_on_its_path(self):
        with patch.object(voice_packs, "package_dirs", return_value=["C:/packs/her_voice"]):
            self.assertEqual(runtime.mouth_launch("kokoro")[2]["TLAMATINI_VOICE_PACKAGES"], "C:/packs/her_voice")
        with patch.object(voice_packs, "package_dirs", return_value=[]):
            self.assertNotIn("TLAMATINI_VOICE_PACKAGES", runtime.mouth_launch("kokoro")[2])

    def test_a_pack_installed_while_the_worker_runs_restarts_it_once(self):
        mouth = runtime.MouthRuntime()
        restarts, installed = [], []
        with patch.dict(os.environ, {"TLAMATINI_NO_AUDIO": "0"}), \
                patch.object(voice_packs, "package_dirs", lambda: list(installed)), \
                patch.object(mouth, "ensure_ready", lambda: setattr(mouth, "packs", tuple(installed))), \
                patch.object(mouth, "_keep_warm", lambda: None), \
                patch.object(mouth, "_restart", lambda: restarts.append("restart")):
            mouth.connection = object()
            try:
                mouth.begin("s1", print, print, "kokoro")
                self.assertEqual(restarts, [])
                installed.append("C:/packs/her_voice")
                mouth.begin("s2", print, print, "kokoro")
                mouth.begin("s3", print, print, "kokoro")
                self.assertEqual(restarts, ["restart"])
            finally:
                mouth.connection = None

    def test_the_listening_worker_gets_the_ears_library_first_on_its_dll_path(self):
        folder = "C:/packs/her_voice_ear/nvidia/cublas/bin"
        with patch.object(voice_packs, "ear_dll_dirs", return_value=[folder]), \
                patch.object(runtime, "smart_turn_model", return_value=None):
            env = runtime.EarRuntime()._launch()[2]
        self.assertEqual(env["TLAMATINI_EAR_DLL_DIRS"], folder)
        self.assertTrue(env["PATH"].startswith(folder + os.pathsep))
        with patch.object(voice_packs, "ear_dll_dirs", return_value=[]), \
                patch.object(runtime, "smart_turn_model", return_value=None):
            env = runtime.EarRuntime()._launch()[2]
        self.assertNotIn("TLAMATINI_EAR_DLL_DIRS", env)            # no card or no voice files: as before
        self.assertNotIn("PATH", env)

    def test_the_ears_library_installed_while_the_worker_runs_restarts_it_once(self):
        ear = runtime.EarRuntime()
        restarts, installed = [], []
        with patch.object(voice_packs, "ear_dll_dirs", lambda: list(installed)), \
                patch.object(ear, "ensure_ready", lambda: setattr(ear, "ear_dirs", tuple(installed))), \
                patch.object(ear, "_keep_warm", lambda: None), \
                patch.object(ear, "_send", lambda kind, payload: None), \
                patch.object(ear, "_restart", lambda: restarts.append("restart")):
            ear.connection = object()
            try:
                ear.begin("s1", {}, "", print)
                self.assertEqual(restarts, [])
                installed.append("C:/packs/her_voice_ear/nvidia/cublas/bin")
                ear.begin("s2", {}, "", print)
                ear.begin("s3", {}, "", print)
                self.assertEqual(restarts, ["restart"])
            finally:
                ear.connection = None

    def test_an_installation_finds_smart_turn_beside_tlamatini_exe(self):
        folder = Path(tempfile.mkdtemp(prefix="tlm_install_"))
        self.addCleanup(shutil.rmtree, folder, True)
        model = folder / "voice_models" / voice_packs.SMART_TURN.name
        model.parent.mkdir(parents=True)
        model.write_bytes(b"onnx")
        with patch.dict(os.environ, {"TLAMATINI_SMART_TURN": "", "TLAMATINI_VOICE_MODELS": "",
                                     "TLAMATINI_VOICE_PACK_ROOT": str(folder / "empty")}), \
                patch.object(sys, "frozen", True, create=True), \
                patch.object(sys, "executable", str(folder / "Tlamatini.exe")):
            self.assertEqual(runtime.smart_turn_model(), model.resolve())

    def test_a_developer_voice_environment_needs_no_pack(self):
        with patch.object(runtime, "voice_python", return_value=("python.exe", "the Phase 0 voice environment (venv_gpu)")):
            self.assertTrue(runtime.developer_voice())
        with patch.object(runtime, "voice_python", return_value=("python.exe", runtime.CARRIED_PYTHON)):
            self.assertFalse(runtime.developer_voice())
        with patch.object(runtime, "voice_python", return_value=("python.exe", "TLAMATINI_VOICE_PYTHON")):
            self.assertFalse(runtime.developer_voice())

    def test_the_worker_finds_every_nvidia_library_folder_in_the_pack(self):
        root = Path(tempfile.mkdtemp(prefix="tlm_pack_"))
        self.addCleanup(shutil.rmtree, root, True)
        for folder in ("nvidia/cu13/bin/x86_64", "nvidia/cudnn/bin"):
            (root / folder).mkdir(parents=True)
            (root / folder / "lib.dll").write_bytes(b"MZ")
        mouth_worker = load_mouth()
        with patch.dict(os.environ, {"TLAMATINI_VOICE_PACKAGES": str(root)}):
            found = mouth_worker.pack_cuda_folders()
        self.assertEqual(found, sorted([root / "nvidia/cu13/bin/x86_64", root / "nvidia/cudnn/bin"]))


class EarLibraryTests(unittest.TestCase):
    """The listening worker loads her voice files' cuBLAS 12 by full path, cuBLASLt first, and
    never raises: without them speech is recognized on the processor, as before (2026-12-05)."""

    def folder(self):
        folder = Path(tempfile.mkdtemp(prefix="tlm_ear_"))
        self.addCleanup(shutil.rmtree, folder, True)
        return folder

    def test_both_libraries_load_by_full_path_cublaslt_first(self):
        folder = self.folder()
        for name in ("cublasLt64_12.dll", "cublas64_12.dll"):
            (folder / name).write_bytes(b"MZ")
        ear_worker, paths = load_ear(), []
        with patch.dict(os.environ, {"TLAMATINI_EAR_DLL_DIRS": str(folder)}), \
                patch.object(ctypes, "WinDLL", lambda path: paths.append(path), create=True), \
                patch.object(os, "add_dll_directory", lambda path: None, create=True):
            self.assertEqual(ear_worker.load_ear_libraries(), ["cublasLt64_12.dll", "cublas64_12.dll"])
        self.assertEqual(paths, [os.path.join(str(folder), "cublasLt64_12.dll"),
                                 os.path.join(str(folder), "cublas64_12.dll")])

    def test_a_file_that_cannot_load_is_said_and_skipped(self):
        folder = self.folder()
        for name in ("cublasLt64_12.dll", "cublas64_12.dll"):
            (folder / name).write_bytes(b"not a library")
        ear_worker = load_ear()

        def refuse(path):  # a stand-in: Windows' real loader would show its "Bad Image" box
            if path.endswith("cublas64_12.dll"):
                raise OSError(193, "%1 is not a valid Win32 application")

        with patch.dict(os.environ, {"TLAMATINI_EAR_DLL_DIRS": str(folder)}), \
                patch.object(ctypes, "WinDLL", refuse, create=True), \
                patch.object(os, "add_dll_directory", lambda path: None, create=True), \
                patch("sys.stdout", new_callable=io.StringIO) as out:
            self.assertEqual(ear_worker.load_ear_libraries(), ["cublasLt64_12.dll"])
        self.assertIn("could not load cublas64_12.dll", out.getvalue())

    @unittest.skipUnless(sys.platform == "win32", "the box and its flags are Windows'")
    def test_windows_reports_a_library_it_cannot_load_instead_of_showing_a_box(self):
        ear_worker, kernel32 = load_ear(), ctypes.windll.kernel32
        before = kernel32.GetErrorMode()
        self.addCleanup(kernel32.SetErrorMode, before)
        self.assertTrue(ear_worker.quiet_loader_errors())
        wanted = before | ear_worker.SEM_FAILCRITICALERRORS | ear_worker.SEM_NOOPENFILEERRORBOX
        self.assertEqual(kernel32.GetErrorMode() & wanted, wanted)       # and what was set stays set
        main = Path(ear_worker.__file__).read_text(encoding="utf-8").split("def main():", 1)[1]
        self.assertLess(main.index("quiet_loader_errors()"), main.index("load_ear_libraries()"))

    def test_without_her_voice_files_nothing_is_loaded(self):
        ear_worker = load_ear()
        with patch.dict(os.environ, {"TLAMATINI_EAR_DLL_DIRS": ""}):
            self.assertEqual(ear_worker.load_ear_libraries(), [])


# ------------------------------------------------------------------ the session
class SilentMouth(FakeMouth):
    """A speaking worker without her voice files: it starts, with no neural voice."""

    def begin(self, session_id, emit, emit_audio, engine="kokoro"):
        super().begin(session_id, emit, emit_audio, engine)
        return {"engine": "none", "problems": ["kokoro_onnx is not installed"]}


class OfferSocketTests(unittest.IsolatedAsyncioTestCase):
    async def connect(self, mouth, offer):
        patchers = [patch.object(consumer, "ear", FakeEar()), patch.object(consumer, "mouth", mouth),
                    patch.object(voice_brain, "prewarm", return_value=False)]
        for patcher in patchers:
            patcher.start()
            self.addCleanup(patcher.stop)
        offered = patch.object(voice_packs, "offer", return_value=offer)
        self.calls = offered.start()
        self.addCleanup(offered.stop)
        consumer._LIVE["consumer"] = None
        self.addCleanup(consumer._LIVE.__setitem__, "consumer", None)
        socket = ApplicationCommunicator(consumer.VoiceModeConsumer.as_asgi(), {
            "type": "websocket", "path": "/ws/voice-mode/",
            "user": SimpleNamespace(is_authenticated=True, pk=1, first_name="Angela", username="angela"),
            "headers": [(b"origin", b"http://localhost:8000"), (b"host", b"localhost:8000")]})
        await socket.send_input({"type": "websocket.connect"})
        self.assertEqual((await socket.receive_output(timeout=2))["type"], "websocket.accept")
        await socket.send_input({"type": "websocket.receive", "text": json.dumps({"action": "hello"})})
        while True:
            output = await socket.receive_output(timeout=5)
            event = json.loads(output["text"]) if output.get("text") else {}
            if event.get("event") == "ready":
                break
        try:
            await socket.send_input({"type": "websocket.disconnect", "code": 1000})
            await socket.wait(timeout=2)
        except Exception:  # noqa: BLE001 - the verdict is the ready event
            pass
        return event

    async def test_without_her_voice_files_the_ready_event_offers_them(self):
        offer = {"pack": "her_voice", "download_bytes": 1501227000, "state": "idle", "done": 0, "total": 0}
        ready = await self.connect(SilentMouth(), offer)
        self.assertEqual((ready["voice"]["engine"], ready["voice"]["offer"]), ("browser", offer))
        self.calls.assert_called_once_with("auto", False)

    async def test_with_her_voice_nothing_is_offered(self):
        ready = await self.connect(FakeMouth(), None)
        self.assertEqual((ready["voice"]["engine"], ready["voice"]["offer"]), ("kokoro", None))
        self.calls.assert_called_once_with("auto", True)


# --------------------------------------------------------------- the addresses
class VoicePackViewTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("voice-packs", password="voice-packs-pw")
        self.client = Client()
        self.client.force_login(self.user)
        root = tempfile.mkdtemp(prefix="tlm_packs_views_")
        self.addCleanup(shutil.rmtree, root, True)
        env = patch.dict(os.environ, {"TLAMATINI_VOICE_PACK_ROOT": root,
                                      "TLAMATINI_VOICE_PROFILE": json.dumps({"gpu": True})})
        env.start()
        self.addCleanup(env.stop)

    def test_the_addresses(self):
        self.assertEqual(reverse("voice_packs"), "/agent/voice_packs/")
        self.assertEqual(reverse("voice_packs_start"), "/agent/voice_packs/start/")
        self.assertEqual(reverse("voice_packs_cancel"), "/agent/voice_packs/cancel/")

    def test_only_a_signed_in_person_sees_them(self):
        self.assertEqual(Client().get(reverse("voice_packs")).status_code, 302)

    def test_the_status_says_every_pack_and_whether_a_developer_voice_speaks(self):
        data = self.client.get(reverse("voice_packs")).json()
        self.assertEqual(set(data["packs"]), {"her_voice", "processor_voice"})
        self.assertIn("developer_voice", data)
        self.assertIn("ok", data["gpu"])

    def test_start_and_cancel_need_the_csrf_token_and_a_known_pack(self):
        strict = Client(enforce_csrf_checks=True)
        strict.force_login(self.user)
        body = json.dumps({"pack": "her_voice"})
        self.assertEqual(strict.post(reverse("voice_packs_start"), body, content_type="application/json").status_code, 403)
        self.assertEqual(self.client.get(reverse("voice_packs_start")).status_code, 405)
        unknown = self.client.post(reverse("voice_packs_start"), json.dumps({"pack": "x"}), content_type="application/json")
        self.assertEqual(unknown.status_code, 400)
        with patch.object(voice_packs, "start", return_value={"ok": True, "started": True}) as start, \
                patch.object(voice_packs, "cancel", return_value={"ok": True}) as cancel:
            self.assertTrue(self.client.post(reverse("voice_packs_start"), body,
                                             content_type="application/json").json()["started"])
            self.client.post(reverse("voice_packs_cancel"), body, content_type="application/json")
        start.assert_called_once_with("her_voice")
        cancel.assert_called_once_with("her_voice")


# ------------------------------------------------------------ page and release
class VoicePackWiringTests(unittest.TestCase):
    def test_the_first_talk_asks_once_and_follows_the_download(self):
        js = read(AGENT / "static/agent/js/voice_mode.js")
        self.assertEqual(js.count("offerVoicePack((data.voice || {}).offer);"), 2)      # ready and the late voice
        for piece in ("packs.asked(offer.pack)", "packs.markAsked(offer.pack)", "followVoicePack(offer.pack)",
                      "window.tlmConfirm("):
            self.assertIn(piece, js)

    def test_config_voice_mode_shows_the_files_and_downloads_on_request(self):
        js = read(AGENT / "static/agent/js/voice_mode_config.js")
        for piece in ("window.TlmVoicePacks = packs;", "'/agent/voice_packs/'", "'X-CSRFToken': csrf()",
                      "askProcessorVoice", "packs.asked('processor_voice')"):
            self.assertIn(piece, js)
        page = read(AGENT / "templates/agent/agent_page.html")
        for piece in ('id="tlm-voice-packs"', 'data-pack="her_voice"', 'data-pack="processor_voice"'):
            self.assertIn(piece, page)

    def test_the_build_carries_smart_turn_and_the_new_modules(self):
        build = read(REPO / "build.py")
        self.assertIn("def bundle_smart_turn(dist_manage):", build)
        self.assertLess(build.index("copy_root_sources(repo_root, dist_manage)"), build.index("bundle_smart_turn(dist_manage)\n"))
        for module in ("agent.voice_packs", "agent.voice_packs_views"):
            self.assertIn('"%s",' % module, build)
            self.assertIn("'--hidden-import=%s'," % module, build)
        snapshot = read(REPO / "copy_source_assets.py")
        for name in ("voice_packs.py", "voice_packs_views.py", "test_voice_packs.py"):
            self.assertIn('"Tlamatini/agent/%s",' % name, snapshot)
        gate = read(AGENT / "management/commands/check_voice_mode.py")
        self.assertIn("VOICE_PACK_ROUTES", gate)
        self.assertIn("runtime.smart_turn_model()", gate)

    def test_the_voice_pack_lines_reach_tlamatini_log(self):
        # Without its own LOGGING entry an agent.<module> logger inherits the ROOT level
        # (WARNING): every [VOICE-PACK] INFO line (downloaded, copied, installed) vanished.
        from django.conf import settings
        self.assertEqual(voice_packs.log.name, "agent.voice_packs")
        entry = settings.LOGGING["loggers"].get("agent.voice_packs") or {}
        self.assertEqual(entry.get("level"), "INFO")
        self.assertIn("taken from this computer", read(AGENT / "voice_packs.py"))


if __name__ == "__main__":
    unittest.main()
