# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""The speech model is loaded from the disk first. Run in a verified visible foreground console.

faster-whisper asks Hugging Face for the newest copy every time it loads a model
by name, even when the model is already on the disk. On 2026-12-03 a broken IPv6
path kept Voice Mode deaf for 170 s at the first words of a live conversation.
The four loaders (Voice Mode's Ear, the Mic button and the Whisperer agent through
whisperer.py, and Video-Analyzer) now use the copy on the disk first.

No network, model download or microphone: faster-whisper is a stand-in here.
"""
import contextlib
import importlib.util
import io
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from agent.test_whisperer_agent import _load_whisperer_module

AGENT = Path(__file__).resolve().parent


def _load(name, relative):
    spec = importlib.util.spec_from_file_location(name, AGENT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class _Disk:
    """A model folder on the disk, as the Hugging Face cache keeps it."""

    def __init__(self, with_weights=True):
        self._tmp = tempfile.TemporaryDirectory()
        self.folder = self._tmp.name
        if with_weights:
            Path(self.folder, "model.bin").write_bytes(b"weights")

    def close(self):
        self._tmp.cleanup()


def fake_faster_whisper(download=None):
    """faster-whisper without the network; ``download`` stands in for download_model."""
    built = []

    def constructor(source, **options):
        built.append((source, options))
        return SimpleNamespace(source=source)

    module = SimpleNamespace(WhisperModel=constructor)
    if download is not None:
        module.download_model = download
    return module, built


class WhispererLoadsFromTheDiskTests(unittest.TestCase):
    """whisperer.py: the Mic button beside Send and the Whisperer agent."""

    def setUp(self):
        self.w = _load_whisperer_module()
        self.disk = _Disk()
        self.addCleanup(self.disk.close)

    def test_a_model_on_the_disk_is_loaded_from_its_folder_without_the_network(self):
        download = Mock(return_value=self.disk.folder)
        fake, built = fake_faster_whisper(download)
        with patch.dict(sys.modules, faster_whisper=fake):
            self.assertEqual(self.w.local_model_source("base"), self.disk.folder)
            self.w.load_recognition_model("base", "cpu", "int8")
        download.assert_called_with("base", local_files_only=True)
        self.assertEqual(built[0], (self.disk.folder, {"device": "cpu", "compute_type": "int8"}))

    def test_a_model_not_on_the_disk_is_loaded_by_name_so_it_can_download(self):
        fake, built = fake_faster_whisper(Mock(side_effect=FileNotFoundError("not in the cache")))
        with patch.dict(sys.modules, faster_whisper=fake):
            self.w.load_recognition_model("small", "cpu", "int8", cache={})
        self.assertEqual(built[0][0], "small")

    def test_a_half_downloaded_folder_is_not_used(self):
        unfinished = _Disk(with_weights=False)
        self.addCleanup(unfinished.close)
        fake, _ = fake_faster_whisper(Mock(return_value=unfinished.folder))
        with patch.dict(sys.modules, faster_whisper=fake):
            self.assertEqual(self.w.local_model_source("base"), "base")

    def test_a_folder_given_as_the_model_is_used_as_it_is(self):
        download = Mock()
        fake, _ = fake_faster_whisper(download)
        with patch.dict(sys.modules, faster_whisper=fake):
            self.assertEqual(self.w.local_model_source(self.disk.folder), self.disk.folder)
        download.assert_not_called()

    def test_an_older_faster_whisper_without_the_helper_loads_by_name(self):
        fake, built = fake_faster_whisper()               # no download_model at all
        with patch.dict(sys.modules, faster_whisper=fake):
            self.w.load_recognition_model("base", "cpu", "int8")
        self.assertEqual(built[0][0], "base")

    def test_the_resident_cache_still_uses_the_model_name_as_its_key(self):
        fake, built = fake_faster_whisper(Mock(return_value=self.disk.folder))
        cache = {}
        with patch.dict(sys.modules, faster_whisper=fake):
            first = self.w.load_recognition_model("base", "cpu", "int8", cache)
            self.assertIs(first, self.w.load_recognition_model("base", "cpu", "int8", cache))
        self.assertEqual(list(cache), [("base", "cpu", "int8")])
        self.assertEqual(len(built), 1)


class EarLoadsFromTheDiskTests(unittest.TestCase):
    """Voice Mode's Ear: the place that went deaf for 170 s."""

    def test_the_ear_loads_the_copy_on_the_disk_and_says_so(self):
        ear = _load("voice_ear_worker_offline_test", "agents/whisperer/voice_ear_worker.py")
        disk = _Disk()
        self.addCleanup(disk.close)
        whisperer = SimpleNamespace(__file__=str(AGENT / "agents/whisperer/whisperer.py"),
                                    load_config=lambda path: {"model": "base"},
                                    resolve_local_device=lambda config: ("cpu", "int8"),
                                    local_model_source=Mock(return_value=disk.folder))
        recognizer = ear.Recognizer(whisperer, {"threads": 2}, notify=lambda code: None)
        fake, built = fake_faster_whisper()
        printed = io.StringIO()
        with patch.dict(sys.modules, faster_whisper=fake), contextlib.redirect_stdout(printed):
            _, name, device = recognizer._load()
        whisperer.local_model_source.assert_called_once_with("base")
        self.assertEqual(built[0][0], disk.folder)
        self.assertEqual((name, device), ("base", "cpu"))
        self.assertIn("from this computer", printed.getvalue())


class VideoAnalyzerLoadsFromTheDiskTests(unittest.TestCase):
    """Video-Analyzer keeps its own copy of the rule: it runs on its own."""

    def test_the_transcriber_loads_the_copy_on_the_disk(self):
        content = _load("video_content_offline_test", "agents/video_analyzer/video_content.py")
        disk = _Disk()
        self.addCleanup(disk.close)
        built = []

        class Model:
            def __init__(self, source, device, compute_type, cpu_threads=0):
                built.append(source)

            def transcribe(self, audio, **kwargs):
                return iter(()), SimpleNamespace(language="en")

        download = Mock(return_value=disk.folder)
        fake = SimpleNamespace(WhisperModel=Model, download_model=download)
        with patch.dict(sys.modules, faster_whisper=fake):
            content.Transcriber({"device": "cpu", "model": "base"}).transcribe([0.0])
        download.assert_called_with("base", local_files_only=True)
        self.assertEqual(built, [disk.folder])


if __name__ == "__main__":
    unittest.main()
