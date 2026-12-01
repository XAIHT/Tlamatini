# Tlamatini Author Banner — Angela López Mendoza · @angelahack1
"""Setup transcript storage without profile directories or removal interference."""
import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import setup_logging


class SetupLoggingTests(unittest.TestCase):
    def setUp(self):
        scratch = Path(__file__).resolve().parents[1] / "artifacts" / "setup-logging-tests"
        scratch.mkdir(parents=True, exist_ok=True)
        self.scratch = tempfile.TemporaryDirectory(dir=scratch)
        self.home = Path(self.scratch.name)
        self.saved_log_path = setup_logging.LOG_PATH

    def tearDown(self):
        setup_logging.LOG_PATH = self.saved_log_path
        self.scratch.cleanup()

    def test_prefers_application_owned_program_data(self):
        common = self.home / "common"
        with patch.dict(os.environ, {"PROGRAMDATA": str(common)}):
            path, stream = setup_logging._open_log("installation")
        self.assertIsNotNone(stream)
        with stream:
            stream.write("setup is running\n")
        self.assertEqual(path.parent, common / "XAIHT" / setup_logging.PRODUCT_NAME / "SetupLogs")
        self.assertEqual(path.read_text(encoding="utf-8"), "setup is running\n")

    def test_denied_common_directory_uses_owned_fallback(self):
        denied, fallback = self.home / "denied", self.home / "fallback"
        original_mkdir = Path.mkdir

        def mkdir(path, *args, **kwargs):
            if path == denied:
                raise PermissionError("fixture: common directory is protected")
            return original_mkdir(path, *args, **kwargs)

        with patch.object(setup_logging, "_log_directories", return_value=iter((denied, fallback))), \
                patch.object(Path, "mkdir", mkdir):
            path, stream = setup_logging._open_log("removal")
        with stream:
            stream.write("recovery remains available")
        self.assertEqual(path.parent, fallback)
        self.assertFalse(denied.exists())

    def test_profile_candidates_are_refused_without_creating_directories(self):
        profile = self.home / "profile"
        forbidden = (profile / "AppData" / "SetupLogs", profile / "Downloads" / "SetupLogs")
        with patch.dict(os.environ, {"USERPROFILE": str(profile)}), \
                patch.object(setup_logging, "_log_directories", return_value=iter(forbidden)):
            self.assertEqual(setup_logging._open_log("installation"), (None, None))
        self.assertFalse(profile.exists())

    def test_relative_storage_is_refused(self):
        self.assertFalse(setup_logging.outside_user_profiles(Path("relative-setup-logs")))

    def test_resolved_link_into_profile_is_refused(self):
        profile, alias = self.home / "profile", self.home / "alias"
        original_resolve = Path.resolve

        def resolve(path, *args, **kwargs):
            if path == alias:
                return profile / "AppData" / "SetupLogs"
            return original_resolve(path, *args, **kwargs)

        with patch.dict(os.environ, {"USERPROFILE": str(profile)}), patch.object(Path, "resolve", resolve):
            self.assertFalse(setup_logging.outside_user_profiles(alias))

    def test_frozen_removal_fallback_stays_outside_install_tree(self):
        install = self.home / "installed"
        with patch.object(setup_logging.sys, "frozen", True, create=True), \
                patch.object(setup_logging.sys, "executable", str(install / "Uninstaller.exe")):
            fallback = list(setup_logging._log_directories())[1]
        self.assertEqual(fallback, self.home / (setup_logging.PRODUCT_NAME + "-SetupLogs"))
        self.assertFalse(fallback.is_relative_to(install))

    def test_repeated_logs_keep_previous_output_and_safe_filename(self):
        folder = self.home / "logs"
        paths = []
        for content in ("first", "second"):
            with patch.object(setup_logging, "_log_directories", return_value=iter((folder,))):
                path, stream = setup_logging._open_log("../installation/bad")
            with stream:
                stream.write(content)
            paths.append(path)
        self.assertNotEqual(*paths)
        self.assertEqual([path.parent for path in paths], [folder, folder])
        self.assertEqual([path.read_text(encoding="utf-8") for path in paths], ["first", "second"])

    def test_unavailable_logging_never_prevents_recovery(self):
        output, error = io.StringIO(), io.StringIO()
        setup_logging.LOG_PATH = self.home / "old.log"
        with patch.object(setup_logging, "_open_log", return_value=(None, None)), \
                patch.object(setup_logging.sys, "stdout", output), \
                patch.object(setup_logging.sys, "stderr", error):
            setup_logging.configure("removal")
            self.assertIs(setup_logging.sys.stdout, output)
            self.assertIs(setup_logging.sys.stderr, error)
            self.assertEqual(setup_logging.result_detail("retry"), "retry")
        self.assertIsNone(setup_logging.LOG_PATH)


if __name__ == "__main__":
    unittest.main()

