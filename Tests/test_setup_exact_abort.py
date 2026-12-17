# Tlamatini Author Banner — Angela López Mendoza · @angelahack1
"""Exact folder, Abort with a full undo, plain-language causes, and the safe restart.

Real files, real zip archives, real Recovery journals and real Tk windows.
Windows registrations are isolated (windows=False), so these tests never touch
the person's registry. Every text is compared through the edition's own text
tables, so the same file runs unchanged in the English and Spanish editions.

Run in a visible console:  python -m unittest Tests.test_setup_exact_abort -v
"""
from contextlib import nullcontext
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import threading
import tkinter as tk
import unittest
from unittest.mock import Mock, patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import install  # noqa: E402
import setup_wizard  # noqa: E402
import uninstall  # noqa: E402
from setup_logging import EXPLAIN_TEXT, explain, human_size  # noqa: E402
from setup_recovery import FOLDER_TEXT, Recovery, SetupCancelled, parse_folder  # noqa: E402
from setup_wizard import WizardView  # noqa: E402

PRODUCT, NAME = install.PRODUCT, install.DEFAULT_FOLDER_NAME
EXAMPLE = (os.environ.get("SystemDrive") or "C:").rstrip("\\/") + "\\" + NAME
FORBIDDEN = ("WinError", "Errno", "errno", "Traceback")


def assert_human(test, text):
    test.assertTrue(text and text.strip(), "an explanation must never be empty")
    for word in FORBIDDEN:
        test.assertNotIn(word, text)


def snapshot(folder):
    folder = Path(folder)
    return {path.relative_to(folder).as_posix(): (path.read_bytes() if path.is_file() else None)
            for path in sorted(folder.rglob("*"))}


def temporary(test, prefix):
    folder = Path(tempfile.mkdtemp(prefix=prefix))
    test.addCleanup(shutil.rmtree, folder, True)
    return folder


class ParseFolderTests(unittest.TestCase):
    def parse(self, raw):
        return parse_folder(raw, product=PRODUCT, name=NAME)

    def test_drive_letter_without_backslash_is_refused_never_resolved(self):
        for raw in ("c:", "C:", "c:" + NAME, "C:folder\\sub"):
            self.assertEqual(self.parse(raw), (None, FOLDER_TEXT["drive_only"].format(
                text=raw, suggestion=raw[0].upper() + ":\\" + NAME)), raw)

    def test_relative_paths_are_refused(self):
        for raw in (NAME, "folder\\sub", "\\" + NAME, ".\\x", "..\\x"):
            folder, problem = self.parse(raw)
            self.assertIsNone(folder, raw)
            assert_human(self, problem)

    def test_drive_and_share_roots_are_refused(self):
        for raw in ("C:\\", "c:/", "D:\\\\", "\\\\server\\share", "\\\\server\\share\\"):
            folder = os.path.normpath(raw.replace("/", "\\"))
            drive = os.path.splitdrive(folder)[0]
            self.assertEqual(self.parse(raw), (None, FOLDER_TEXT["root"].format(
                folder=folder, product=PRODUCT, suggestion=os.path.join(drive + "\\", NAME))), raw)

    def test_exact_folder_is_kept_only_normalised(self):
        cases = {
            "C:\\" + NAME: "C:\\" + NAME,
            '  "D:/Apps//AI/' + NAME + '/"  ': "D:\\Apps\\AI\\" + NAME,
            "\\\\server\\share\\Tools\\" + NAME: "\\\\server\\share\\Tools\\" + NAME,
            "E:\\Tools": "E:\\Tools",  # nothing is ever appended
        }
        for raw, expected in cases.items():
            self.assertEqual(self.parse(raw), (expected, None), raw)

    def test_invalid_names_are_explained(self):
        cases = {
            "C:\\a\\b?c": FOLDER_TEXT["bad_character"].format(characters="“?”", part="b?c"),
            "C:\\a\\con": FOLDER_TEXT["reserved"].format(part="con"),
            "C:\\a\\NUL.txt": FOLDER_TEXT["reserved"].format(part="NUL.txt"),
            "C:\\a\\b.\\c": FOLDER_TEXT["trailing"].format(part="b."),
            "C:\\a\\b \\c": FOLDER_TEXT["trailing"].format(part="b "),
            "C:\\a\\b:c": FOLDER_TEXT["bad_character"].format(characters="“:”", part="b:c"),
        }
        for raw, expected in cases.items():
            self.assertEqual(self.parse(raw), (None, expected), raw)

    def test_device_paths_are_refused(self):
        folder, problem = self.parse("\\\\?\\C:\\" + NAME)
        self.assertIsNone(folder)
        assert_human(self, problem)


class InstallerFolderTests(unittest.TestCase):
    def setUp(self):
        self.base = temporary(self, "tlm-exact-")
        self.app = install.FancyInstaller.__new__(install.FancyInstaller)
        self.app._package = {"bytes": 1024, "longest": 40, "files": 3}
        self.app.unattended = False
        self.app.root = Mock()
        for active in (patch.object(install, "outside_user_profiles", return_value=True),
                       patch.object(install.FancyInstaller, "_setup_dir",
                                    staticmethod(lambda: "Q:\\release-folder-not-here"))):
            active.start()
            self.addCleanup(active.stop)

    def inspect(self, folder, probe=True):
        return self.app._inspect_folder(str(folder), probe=probe)

    def test_new_folder_is_used_exactly_and_the_checks_leave_nothing(self):
        target = self.base / "Exact" / "Place"
        before = sorted(os.listdir(self.base))
        folder, problem, info = self.inspect(target)
        self.assertIsNone(problem)
        self.assertEqual(folder, str(target))
        self.assertFalse(info["update"])
        self.assertEqual(sorted(os.listdir(self.base)), before)

    def test_foreign_folder_is_refused_and_untouched(self):
        (self.base / "notes.txt").write_text("mine", encoding="utf-8")
        folder, problem, _ = self.inspect(self.base)
        self.assertIsNone(folder)
        self.assertEqual(problem, install.INSTALL_TEXT["foreign"].format(
            folder=str(self.base), sample="notes.txt", suggestion=os.path.join(str(self.base), NAME)))
        self.assertEqual(os.listdir(self.base), ["notes.txt"])

    def test_existing_installation_is_an_update(self):
        (self.base / install.APP_EXE).write_bytes(b"x")
        folder, problem, info = self.inspect(self.base)
        self.assertIsNone(problem)
        self.assertEqual(folder, str(self.base))
        self.assertTrue(info["update"])

    def test_interrupted_setup_is_recognised(self):
        target = self.base / "Interrupted"
        Recovery(target).prepare(["file.txt"], windows=False)
        (target / "file.txt").write_text("partial", encoding="utf-8")
        folder, problem, info = self.inspect(target)
        self.assertIsNone(problem)
        self.assertTrue(info["pending"])

    def test_not_enough_space_is_explained_in_sizes(self):
        free = 10 * 1024 ** 2
        with patch.object(install.shutil, "disk_usage", return_value=Mock(free=free)):
            folder, problem, _ = self.inspect(self.base / "Fresh")
        needed = 1024 + install.SPACE_MARGIN
        self.assertIsNone(folder)
        self.assertEqual(problem, install.INSTALL_TEXT["no_space"].format(
            drive=os.path.splitdrive(str(self.base))[0], needed=human_size(needed),
            free=human_size(free), missing=human_size(needed - free)))
        assert_human(self, problem)

    def test_long_path_is_refused_only_when_windows_limits_paths(self):
        self.app._package = {"bytes": 1024, "longest": 240, "files": 1}
        with patch.object(install, "long_paths_enabled", return_value=False):
            folder, problem, _ = self.inspect(self.base / "Fresh")
        self.assertIsNone(folder)
        self.assertIn(str(install.MAX_PATH_SHORT + 1), problem)
        with patch.object(install, "long_paths_enabled", return_value=True):
            folder, problem, _ = self.inspect(self.base / "Fresh")
        self.assertIsNone(problem)

    def test_release_folder_and_its_parents_are_refused(self):
        release = self.base / "Release"
        release.mkdir()
        with patch.object(install.FancyInstaller, "_setup_dir", staticmethod(lambda: str(release))):
            _, inside, _ = self.inspect(release / NAME)
            _, parent, _ = self.inspect(self.base)
        self.assertEqual(inside, install.INSTALL_TEXT["setup_folder"].format(
            folder=str(release / NAME), example=EXAMPLE))
        self.assertEqual(parent, install.INSTALL_TEXT["contains_setup"].format(
            folder=str(self.base), example=EXAMPLE))

    def test_validate_path_returns_exactly_the_typed_folder(self):
        target = self.base / "Exactly" / "Here"
        self.app.install_path = Mock(get=lambda: str(target))
        self.app.unattended = True
        self.assertEqual(self.app._validate_path(), str(target))

    def test_drive_letter_alone_is_refused_in_unattended_mode(self):
        self.app.install_path = Mock(get=lambda: "c:")
        self.app.unattended = True
        self.app._show_error = Mock()
        self.assertIsNone(self.app._validate_path())
        self.app._show_error.assert_called_once_with(
            FOLDER_TEXT["drive_only"].format(text="c:", suggestion="C:\\" + NAME))
        self.assertEqual(self.app.exit_code, install.EXIT_NOT_STARTED)


class FileOnlyRecovery(Recovery):
    def prepare(self, names, **kwargs):
        super().prepare(names, windows=False, **kwargs)


class TransactionTests(unittest.TestCase):
    """Real extraction and real undo; only the Windows helpers are stubbed."""

    def setUp(self):
        self.base = temporary(self, "tlm-undo-")
        self.payload = {f"agents/a{i:02}/data{i:02}.txt": (f"new {i}\n" * 50).encode() for i in range(40)}
        self.payload[install.APP_EXE] = b"new executable"
        self.payload["python/Lib/site.py"] = b"print('new')\n"
        self.package = self.base / "pkg.zip"
        with zipfile.ZipFile(self.package, "w") as archive:
            for name, content in self.payload.items():
                archive.writestr(name, content)
        app = install.FancyInstaller.__new__(install.FancyInstaller)
        app.zip_path = str(self.package)
        app.root = Mock()
        app.root.after.side_effect = lambda delay, callback, *args: callback(*args)
        for method in ("_mark_step", "_copy_uninstaller", "_register_programs_entry",
                       "_register_companion_discovery", "_create_shortcuts", "_run_ps1",
                       "_restart_explorer", "_show_success", "_show_error"):
            setattr(app, method, Mock())
        app._set_progress = Mock()
        app._activate_step = lambda idx: app._check_abort()
        app._abort, app._abort_lock, app._abort_locked = threading.Event(), threading.Lock(), False
        app._installing = True
        self.app = app

    def run_install(self, target):
        document = {"files": {name: {"bytes": len(content)} for name, content in self.payload.items()}}
        with patch.object(install, "verify_package", return_value=document), \
                patch.object(install, "setup_lock", side_effect=nullcontext), \
                patch.object(install, "owned_processes", return_value=[]), \
                patch.object(install, "Recovery", FileOnlyRecovery):
            self.app._run_install(str(target))
        return self.app.exit_code

    def abort_at_file(self, number):
        def progress(value, status=None):
            if status and f"({number}/" in status:
                self.app._abort.set()
        self.app._set_progress = Mock(side_effect=progress)

    def result(self):
        self.app._show_success.assert_not_called()
        return self.app._show_error.call_args.args

    def test_abort_during_extraction_leaves_nothing_not_even_new_parents(self):
        target = self.base / "new1" / "new2" / NAME
        self.abort_at_file(5)
        self.assertEqual(self.run_install(target), install.EXIT_ABORTED)
        self.assertFalse((self.base / "new1").exists())
        detail, aborted = self.result()
        self.assertTrue(aborted)
        self.assertEqual(detail, install.INSTALL_TEXT["result_aborted_removed"].format(folder=str(target)))

    def test_abort_during_update_puts_every_byte_back(self):
        target = self.base / "Installed"
        (target / "agents" / "a00").mkdir(parents=True)
        (target / install.APP_EXE).write_bytes(b"old executable")
        (target / "agents" / "a00" / "data00.txt").write_bytes(b"old data")
        (target / "agents" / "mine.txt").write_bytes(b"my own agent")
        before = snapshot(target)
        self.abort_at_file(7)
        self.assertEqual(self.run_install(target), install.EXIT_ABORTED)
        self.assertEqual(snapshot(target), before)
        detail, aborted = self.result()
        self.assertTrue(aborted)
        self.assertEqual(detail, install.INSTALL_TEXT["result_aborted_restored"].format(folder=str(target)))

    def test_abort_while_preparing_changes_nothing(self):
        target = self.base / "Fresh"

        def progress(value, status=None):
            if status and " / " in status:
                self.app._abort.set()
        self.app._set_progress = Mock(side_effect=progress)
        self.assertEqual(self.run_install(target), install.EXIT_ABORTED)
        self.assertFalse(target.exists())
        detail, aborted = self.result()
        self.assertEqual(detail, install.INSTALL_TEXT["result_aborted_nothing"])

    def test_failure_late_in_setup_undoes_everything_and_explains(self):
        target = self.base / "Fresh"
        script = str(target / "CreateShortcut.ps1")
        self.app._run_ps1 = Mock(side_effect=OSError(None, "Access is denied", script, 5))
        self.assertEqual(self.run_install(target), install.EXIT_FAILED)
        self.assertFalse(target.exists())
        detail, aborted = self.result()
        self.assertFalse(aborted)
        cause = EXPLAIN_TEXT["denied"].format(path="“" + script + "”")
        self.assertEqual(detail, install.INSTALL_TEXT["result_failed_removed"].format(folder=str(target), cause=cause))
        assert_human(self, detail)

    def test_failure_during_update_restores_the_previous_installation(self):
        target = self.base / "Installed"
        target.mkdir()
        (target / install.APP_EXE).write_bytes(b"old executable")
        before = snapshot(target)
        self.app._run_ps1 = Mock(side_effect=RuntimeError("A helper failed on purpose for this test."))
        self.assertEqual(self.run_install(target), install.EXIT_FAILED)
        self.assertEqual(snapshot(target), before)
        detail, _ = self.result()
        self.assertEqual(detail, install.INSTALL_TEXT["result_failed_restored"].format(
            folder=str(target), cause="A helper failed on purpose for this test."))

    def test_disk_filling_up_during_extraction_is_undone_and_explained(self):
        target = self.base / "Fresh"
        real = shutil.disk_usage
        calls = {"n": 0}

        def usage(path):
            calls["n"] += 1
            result = real(path)
            if calls["n"] >= 2:  # the first call is the recovery copy's own space check
                return Mock(free=1024, total=result.total, used=result.used)
            return result
        with patch.object(install.shutil, "disk_usage", side_effect=usage):
            self.assertEqual(self.run_install(target), install.EXIT_FAILED)
        self.assertFalse(target.exists())
        detail, _ = self.result()
        self.assertIn(human_size(1024), detail)
        assert_human(self, detail)


class AbortRequestTests(unittest.TestCase):
    def make(self, locked=False):
        app = install.FancyInstaller.__new__(install.FancyInstaller)
        app.root, app.ui = Mock(), Mock()
        app._installing = True
        app._abort, app._abort_lock, app._abort_locked = threading.Event(), threading.Lock(), locked
        return app

    def test_confirmed_abort_stops_the_installation(self):
        app = self.make()
        with patch.object(install.messagebox, "askyesno", return_value=True) as ask:
            app._request_abort()
        ask.assert_called_once()
        self.assertEqual(ask.call_args.kwargs.get("default"), "no")
        self.assertTrue(app._abort.is_set())
        app.ui.aborting.assert_called_once()

    def test_declined_abort_keeps_installing(self):
        app = self.make()
        with patch.object(install.messagebox, "askyesno", return_value=False):
            app._request_abort()
        self.assertFalse(app._abort.is_set())
        app.ui.aborting.assert_not_called()

    def test_abort_is_refused_once_setup_is_committing(self):
        app = self.make(locked=True)
        with patch.object(install.messagebox, "askyesno") as ask:
            app._request_abort()
        ask.assert_not_called()
        self.assertFalse(app._abort.is_set())
        app.ui.note.assert_called_once_with(install.INSTALL_TEXT["abort_too_late"])


class RecoveryParentsTests(unittest.TestCase):
    def test_parents_created_for_an_exact_path_are_removed_on_undo(self):
        base = temporary(self, "tlm-parents-")
        target = base / "a" / "b" / NAME
        recovery = Recovery(target)
        recovery.prepare(["x.txt"], windows=False)
        (target / "x.txt").write_text("new", encoding="utf-8")
        recovery.rollback()
        self.assertEqual(os.listdir(base), [])

    def test_parents_holding_other_files_are_kept(self):
        base = temporary(self, "tlm-parents-")
        target = base / "a" / "b" / NAME
        recovery = Recovery(target)
        recovery.prepare(["x.txt"], windows=False)
        (base / "a" / "someone-else.txt").write_text("keep", encoding="utf-8")
        recovery.rollback()
        self.assertEqual(sorted(os.listdir(base / "a")), ["someone-else.txt"])

    def test_abort_while_copying_backups_removes_the_new_folder(self):
        base = temporary(self, "tlm-parents-")
        target = base / "n" / NAME
        names = [f"f{i}.txt" for i in range(10)]
        calls = {"n": 0}

        def cancelled():
            calls["n"] += 1
            return calls["n"] > len(names)  # passes the inventory, stops while copying
        with self.assertRaises(SetupCancelled):
            Recovery(target).prepare(names, windows=False, cancelled=cancelled)
        self.assertEqual(os.listdir(base), [])

    def test_a_journal_naming_a_foreign_parent_is_refused(self):
        base = temporary(self, "tlm-parents-")
        target = base / "t" / NAME
        recovery = Recovery(target)
        recovery.prepare(["x.txt"], windows=False)
        data = json.loads(recovery.journal.read_text(encoding="utf-8"))
        data["created_parents"] = [str(base / "elsewhere")]
        recovery.journal.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaises(RuntimeError):
            Recovery(target).load()


class ExplainTests(unittest.TestCase):
    def test_windows_errors_become_sentences(self):
        path = "C:\\nowhere\\file.txt"
        shown = "“" + path + "”"
        for code, key in ((2, "missing"), (3, "missing_folder"), (5, "denied"), (19, "write_protected"),
                          (21, "not_ready"), (23, "disk_error"), (123, "invalid_name"), (145, "not_empty"),
                          (225, "threat")):
            text = explain(OSError(None, "raw", path, code))
            self.assertEqual(text, EXPLAIN_TEXT[key].format(path=shown), code)
            assert_human(self, text)
            self.assertNotIn(str(code), text.replace(path, ""))

    def test_disk_full_names_the_drive_and_the_free_space(self):
        path = str(Path(tempfile.gettempdir()) / "x.bin")
        text = explain(OSError(None, "raw", path, 112))
        self.assertTrue(text.startswith(EXPLAIN_TEXT["full"].split("{drive}")[0]))
        self.assertIn(os.path.splitdrive(path)[0], text)
        assert_human(self, text)

    def test_path_too_long_gives_the_length(self):
        path = "C:\\" + "x" * 300
        text = explain(OSError(None, "raw", path, 206))
        self.assertEqual(text, EXPLAIN_TEXT["too_long"].format(length=len(path), path="“" + path + "”"))

    def test_a_locked_file_is_called_busy(self):
        folder = temporary(self, "tlm-lock-")
        held = folder / "held.bin"
        held.write_bytes(b"x")
        with open(held, "rb"):
            text = explain(OSError(None, "raw", str(held), 32))
        prefix = EXPLAIN_TEXT["busy"].split("{owners}")[0].format(path="“" + str(held) + "”")
        self.assertTrue(text.startswith(prefix), text)
        assert_human(self, text)

    def hold_in_another_program(self, path):
        """A second, real program holds the file open, like an editor or a running app.

        Returns that program's process id, as the program itself reports it.
        """
        code = ("import ctypes, os, sys\n"
                "from ctypes import wintypes\n"
                "k = ctypes.WinDLL('kernel32', use_last_error=True)\n"
                "k.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,"
                " wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]\n"
                "k.CreateFileW.restype = wintypes.HANDLE\n"
                "h = k.CreateFileW(sys.argv[1], 0x80000000, 0x1, None, 3, 0, None)\n"
                "ok = h not in (None, wintypes.HANDLE(-1).value)\n"
                "print(('held %d' % os.getpid()) if ok else 'failed', flush=True)\n"
                "sys.stdin.read()\n")
        holder = subprocess.Popen([sys.executable, "-c", code, str(path)], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, text=True)

        def release():
            holder.stdin.close()
            try:
                holder.wait(timeout=10)
            except subprocess.TimeoutExpired:
                holder.kill()
                holder.wait(timeout=10)
            holder.stdout.close()
        self.addCleanup(release)
        words = holder.stdout.readline().split()
        self.assertEqual(words[:1], ["held"], "the helper program could not hold the file")
        return int(words[1])

    @unittest.skipUnless(sys.platform == "win32", "Windows file sharing")
    def test_a_file_held_by_another_program_names_that_program(self):
        folder = temporary(self, "tlm-held-")
        held = folder / (NAME + ".exe")
        held.write_bytes(b"MZ" + bytes(64))
        pid = self.hold_in_another_program(held)
        with self.assertRaises(PermissionError) as caught:
            open(held, "wb")  # what extraction does; Python says only "Permission denied"
        text = explain(caught.exception)
        shown = "\u201c" + str(held) + "\u201d"
        prefix = EXPLAIN_TEXT["busy"].split("{owners}")[0].format(path=shown)
        self.assertTrue(text.startswith(prefix), text)
        self.assertIn(f"(PID {pid})", text)
        self.assertNotEqual(text, EXPLAIN_TEXT["denied"].format(path=shown))
        assert_human(self, text)

    @unittest.skipUnless(sys.platform == "win32", "Windows file attributes")
    def test_a_read_only_file_is_called_read_only(self):
        folder = temporary(self, "tlm-readonly-")
        target = folder / "config.json"
        target.write_text("{}", encoding="utf-8")
        os.chmod(target, stat.S_IREAD)
        self.addCleanup(os.chmod, target, stat.S_IREAD | stat.S_IWRITE)
        with self.assertRaises(PermissionError) as caught:
            open(target, "wb")
        self.assertEqual(explain(caught.exception),
                         EXPLAIN_TEXT["read_only"].format(path="\u201c" + str(target) + "\u201d"))

    @unittest.skipUnless(sys.platform == "win32", "Windows file sharing")
    def test_a_refusal_that_is_already_over_is_not_blamed_on_permissions(self):
        folder = temporary(self, "tlm-free-")
        target = folder / "free.bin"
        target.write_bytes(b"x")
        text = explain(PermissionError(13, "Permission denied", str(target)))
        self.assertEqual(text, EXPLAIN_TEXT["denied_passed"].format(path="\u201c" + str(target) + "\u201d"))
        assert_human(self, text)

    def test_a_refused_folder_keeps_the_permission_sentence(self):
        folder = temporary(self, "tlm-folder-")
        text = explain(PermissionError(13, "Permission denied", str(folder)))
        self.assertEqual(text, EXPLAIN_TEXT["denied"].format(path="\u201c" + str(folder) + "\u201d"))

    def test_package_internal_and_own_sentences(self):
        self.assertEqual(explain(zipfile.BadZipFile("bad")), EXPLAIN_TEXT["package"])
        self.assertEqual(explain(KeyError("x")), EXPLAIN_TEXT["internal"])
        self.assertEqual(explain(MemoryError()), EXPLAIN_TEXT["memory"])
        self.assertEqual(explain(subprocess.TimeoutExpired("helper", 5)), EXPLAIN_TEXT["timeout"])
        self.assertEqual(explain(RuntimeError("A sentence written for people.")), "A sentence written for people.")
        self.assertEqual(explain(None), EXPLAIN_TEXT["nothing"])

    def test_unknown_windows_codes_never_show_a_number(self):
        text = explain(OSError(None, "raw", "C:\\x.txt", 987654))
        assert_human(self, text)
        self.assertNotIn("987654", text)

    def test_powershell_helper_failure_has_no_exit_number(self):
        source = (ROOT / "setup_windows.py").read_text(encoding="utf-8")
        self.assertNotIn("returncode}):", source)


class UninstallerRestartTests(unittest.TestCase):
    WINDOWS_TEMP = os.path.join(os.environ.get("SystemRoot", "C:\\Windows"), "Temp")

    def test_user_temp_is_never_windows_temp(self):
        with patch.dict(os.environ, {"TEMP": self.WINDOWS_TEMP, "TMP": self.WINDOWS_TEMP}):
            folder = uninstall.user_temp_directory()
        self.assertTrue(folder)
        self.assertNotEqual(os.path.normcase(folder), os.path.normcase(self.WINDOWS_TEMP))

    def test_user_temp_survives_a_stripped_environment(self):
        environment = dict(os.environ)
        environment.pop("LOCALAPPDATA", None)
        environment.update(TEMP=self.WINDOWS_TEMP, TMP=self.WINDOWS_TEMP)
        with patch.dict(os.environ, environment, clear=True):
            folder = uninstall.user_temp_directory()
        self.assertTrue(folder)
        self.assertNotEqual(os.path.normcase(folder), os.path.normcase(self.WINDOWS_TEMP))

    def test_worker_environment_is_clean(self):
        noise = {"_PYI_APPLICATION_HOME_DIR": "x", "_MEIPASS2": "y", "TCL_LIBRARY": "z", "TK_LIBRARY": "w"}
        with patch.dict(os.environ, noise):
            env = uninstall.worker_environment("C:\\Users\\me\\AppData\\Local\\Temp", "C:\\stage\\ready")
        for name in noise:
            self.assertNotIn(name, env)
        self.assertEqual(env["PYINSTALLER_RESET_ENVIRONMENT"], "1")
        self.assertEqual(env["TEMP"], "C:\\Users\\me\\AppData\\Local\\Temp")
        self.assertEqual(env["TMP"], env["TEMP"])
        self.assertEqual(env[uninstall.READY_ENV], "C:\\stage\\ready")

    def relocation(self, behaviour):
        installed = temporary(self, "tlm-installed-")
        (installed / uninstall.APP_EXE).write_bytes(b"x")
        exe = installed / "Uninstaller.exe"
        exe.write_bytes(b"fake uninstaller")
        stage_root = temporary(self, "tlm-stage-root-")
        launched = {}

        class FakeProcess:
            def __init__(self, command, cwd=None, env=None):
                launched.update(command=command, cwd=cwd, env=env)
                if behaviour == "ready":
                    Path(env[uninstall.READY_ENV]).write_text("1", encoding="utf-8")

            def poll(self):
                return uninstall.EXIT_WINDOW_FAILED if behaviour == "dies" else None

        with patch.object(sys, "frozen", True, create=True), \
                patch.object(sys, "executable", str(exe)), \
                patch.object(uninstall, "user_temp_directory", return_value=str(stage_root)), \
                patch.object(uninstall.subprocess, "Popen", FakeProcess), \
                patch.object(uninstall, "HANDOFF_SECONDS", 3):
            result = uninstall.relocate_installed_uninstaller()
        return result, launched, stage_root

    def test_relocation_hands_off_once_the_copy_shows_its_window(self):
        result, launched, stage_root = self.relocation("ready")
        self.assertTrue(result)
        self.assertEqual(launched["env"]["TEMP"], str(stage_root))
        self.assertTrue(launched["cwd"].startswith(str(stage_root)))

    def test_relocation_runs_in_place_when_the_copy_cannot_start(self):
        result, _, stage_root = self.relocation("dies")
        self.assertFalse(result)
        self.assertEqual(os.listdir(stage_root), [])

    def test_uninstaller_box_refuses_a_drive_letter_alone(self):
        app = uninstall.FancyUninstaller.__new__(uninstall.FancyUninstaller)
        app.install_path = Mock(get=lambda: "c:")
        with patch.object(uninstall.messagebox, "showerror") as shown:
            self.assertIsNone(app._validate_path())
        self.assertEqual(shown.call_args.args[1], FOLDER_TEXT["drive_only"].format(
            text="c:", suggestion="C:\\" + uninstall.DEFAULT_FOLDER_NAME))

    def test_command_line(self):
        for module in (install, uninstall):
            self.assertEqual(module.parse_arguments(["x.exe", "--install-dir", "D:\\T", "--unattended"]),
                             {"install_dir": "D:\\T", "unattended": True})
            self.assertEqual(module.parse_arguments(["x.exe", "/DIR=E:\\U", "/SILENT"]),
                             {"install_dir": "E:\\U", "unattended": True})
            self.assertEqual(module.parse_arguments(["x.exe"]), {"install_dir": None, "unattended": False})


class WizardAbortButtonTests(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.addCleanup(self.root.destroy)
        self.abort = Mock()
        self.view = WizardView(self.root, removal=False, version="1.0",
                               path=tk.StringVar(self.root, value="C:\\" + NAME),
                               steps=[("One…", 1.0)], start=lambda: None, browse=lambda: None,
                               abort=self.abort, describe=lambda raw: ("exactly " + raw, True))
        self.root.update()

    def test_preview_shows_exactly_what_describe_says(self):
        self.assertEqual(self.view.target_label.cget("text"), "exactly C:\\" + NAME)

    def test_abort_button_only_while_working_and_close_asks_to_abort(self):
        self.assertEqual(self.view.abort_btn.winfo_manager(), "")
        self.view.begin("C:\\" + NAME)
        self.root.update()
        self.assertEqual(self.view.abort_btn.winfo_manager(), "grid")
        self.view.close()  # Escape, Cancel or the title-bar X
        self.abort.assert_called_once()
        self.assertTrue(self.root.winfo_exists())
        self.view.aborting()
        self.assertEqual(str(self.view.abort_btn.cget("state")), "disabled")
        self.view.finish(success=False, detail="stopped", aborted=True)
        self.root.update()
        self.assertEqual(self.view.abort_btn.winfo_manager(), "")
        self.assertEqual(self.view.eyebrow.cget("text"), setup_wizard.WIZARD_TEXT["aborted_eyebrow"])

    def test_a_broken_preview_never_breaks_typing(self):
        self.view.describe = lambda raw: 1 / 0
        self.view.path.set("C:\\x")
        self.assertTrue(self.view.target_label.cget("text"))


class InterruptedJournalStaysResponsiveTests(unittest.TestCase):
    """After a crash the journal lists every file (about 64,000). The window must not freeze on it.

    pending() used to prove every path, ancestor by ancestor, on the window's own thread:
    about 1.8 million disk checks, and Windows marked the installer "Not Responding".
    """

    def big_journal(self, count=20000, state="active"):
        target = temporary(self, "tlm_journal_") / "app"
        recovery = Recovery(target)
        recovery.folder.mkdir(parents=True)
        names = [f"_internal/pkg{i % 40}/sub{i % 7}/file{i}.pyd" for i in range(count)]
        data = {"schema": 1, "target": str(recovery.target), "state": state,
                "files": {name: {"existed": False} for name in names},
                "directories": sorted({name.rsplit("/", 1)[0] for name in names}),
                "restore_directories": [], "target_existed": False, "temp_existed": False,
                "created_parents": []}
        recovery.journal.write_text(json.dumps(data), encoding="utf-8")
        return target, names

    def rewrite(self, folder, **changes):
        recovery = Recovery(folder)
        data = json.loads(recovery.journal.read_text(encoding="utf-8"))
        data.update(changes)
        recovery.journal.write_text(json.dumps(data, indent=1), encoding="utf-8")

    def test_pending_reads_only_the_header(self):
        import setup_recovery
        target, _names = self.big_journal()
        with patch.object(setup_recovery, "checked_path", wraps=setup_recovery.checked_path) as spy:
            self.assertTrue(Recovery.pending(target))
            self.assertFalse(Recovery.removal_cleanup_pending(target))
        self.assertLessEqual(spy.call_count, 2, "the window thread must never prove every journal path")

    def test_pending_follows_the_journal_when_it_changes(self):
        target, _names = self.big_journal(count=50)
        self.assertTrue(Recovery.pending(target))
        self.rewrite(target, state="committed")
        self.assertFalse(Recovery.pending(target))
        self.rewrite(target, state="restoring")
        self.assertTrue(Recovery.pending(target))

    def test_a_journal_for_another_folder_is_never_pending(self):
        target, _names = self.big_journal(count=10)
        self.rewrite(target, target=str(target.parent / "someone-else"))
        self.assertFalse(Recovery.pending(target))
        self.rewrite(target, target=str(target), schema=99)
        self.assertFalse(Recovery.pending(target))

    def test_load_proves_each_folder_once(self):
        target, names = self.big_journal()
        recovery = Recovery(target)
        calls = []
        real = Path.is_symlink

        def counting(path):
            calls.append(path)
            return real(path)

        with patch.object(Path, "is_symlink", counting):
            recovery.load()
        self.assertEqual(recovery.data["state"], "active")
        # About one check per file and per folder in each tree; never one per
        # ancestor per file (that way made more than 200,000 for these 20,000 files).
        self.assertLess(len(calls), 3 * len(names))

    def test_prepare_and_rollback_prove_each_folder_once(self):
        target = temporary(self, "tlm_prepare_") / "app"
        names = [f"_internal/pkg{i % 40}/sub{i % 7}/file{i}.pyd" for i in range(6000)]
        recovery = Recovery(target)
        calls = []
        real = Path.is_symlink

        def counting(path):
            calls.append(path)
            return real(path)

        with patch.object(Path, "is_symlink", counting):
            recovery.prepare(names, windows=False)
            prepared = len(calls)
            recovery.rollback()
        # One check per file and per folder; the old way re-proved every
        # ancestor folder for every file (more than five checks per file here).
        self.assertLess(prepared, 3 * len(names))
        self.assertLess(len(calls) - prepared, 3 * len(names))
        self.assertFalse(Recovery.pending(target))

    def test_load_still_refuses_a_redirected_folder(self):
        target, _names = self.big_journal(count=400)
        outside = temporary(self, "tlm_outside_")
        link = target / "_internal" / "pkg3"
        link.parent.mkdir(parents=True, exist_ok=True)
        made = subprocess.run(["cmd", "/d", "/c", "mklink", "/J", str(link), str(outside)],
                              capture_output=True, text=True)
        if made.returncode != 0:
            self.skipTest("a junction could not be created on this computer")
        self.addCleanup(lambda: os.rmdir(link) if os.path.lexists(link) else None)
        with self.assertRaises(RuntimeError):
            Recovery(target).load()


if __name__ == "__main__":
    unittest.main(verbosity=2)
