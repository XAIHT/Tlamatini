# ═══════════════════════════════════════════════════════════════════
#   ✦  T L A M A T I N I  ✦   —   "one who knows"
#
#   Created by  Angela López Mendoza   ·   @angelahack1
#   Developer · Architect · Creator of Tlamatini
#
#   Every line of this file was written by Angela López Mendoza.
# ═══════════════════════════════════════════════════════════════════
#   Tlamatini Author Banner — do not remove (releases scrub the name automatically)
"""Hard regression tests for the bounded ``execute_command`` (2026-06-06).

Incident replayed here: a Multi-Turn run issued

    cd "...\\util" && copy con InputValidator.java < NUL

through ``execute_command``. ``copy con`` reads the CON device (not stdin), so
``< NUL`` never delivered EOF; with no console attached the child blocked
forever, and because ``execute_command`` used a bare
``subprocess.run(command, shell=True)`` with **no timeout and inherited stdin**,
the call waited indefinitely and froze the Multi-Turn worker thread for ~45 min.
Killing the child by hand did NOT release it (a grandchild had leaked the stdout
pipe write-handle, so ``communicate()`` never reached EOF).

These tests drive the REAL code (``_run_command_bounded`` and the ``@tool``
``execute_command``) against REAL subprocesses — nothing about the unit under
test is mocked. They assert the three guarantees the fix must hold for every
future execution:

1. a command that would run longer than the timeout is forcibly bounded and
   reports ``timed_out`` (it never hangs forever);
2. the ENTIRE process tree is killed — not just the direct shell child — so a
   grandchild can't leak a pipe handle and re-deadlock the drain, and no orphan
   process survives;
3. stdin is starved to DEVNULL, so an interactive read (``copy con`` /
   ``set /p`` / ``read``) gets immediate EOF instead of blocking.

Plus the ordinary clean / non-zero-exit paths, and the tool-level timeout
message that steers the LLM toward ``file_creator``.
"""
from __future__ import annotations

import os
import sys
import tempfile
import time
import unittest

import psutil

from agent import tools as tools_mod
from agent.tools import _run_command_bounded, execute_command

_IS_WIN = sys.platform.startswith("win")


def _stuck_tree_command() -> str:
    """A shell command whose shell starts a program that does nothing for 60 s.

    Under ``shell=True`` the runner launches ``cmd /c <cmd>`` (Windows) or
    ``/bin/sh -c <cmd>`` (POSIX); Python is the grandchild that inherits the
    shell's output pipe. Killing only the direct child would leave that
    grandchild alive holding the pipe open: the exact deadlock the whole-tree
    kill exists to prevent.
    """
    return f'"{sys.executable}" -c "import time; time.sleep(60)"'


def _working_command(seconds: int) -> str:
    """A command that prints nothing while it works for ``seconds`` seconds."""
    return (f'"{sys.executable}" -c "import time, hashlib; end = time.time() + {seconds}; '
            "all(hashlib.sha256(b'x' * 4096) and time.time() < end for _ in iter(int, 1)); "
            "print('finished')\"")


class RunCommandBoundedTests(unittest.TestCase):
    """Exercise the real ``_run_command_bounded`` engine against real processes."""

    def _descendant_pids(self) -> set:
        try:
            return {p.pid for p in psutil.Process(os.getpid()).children(recursive=True)}
        except Exception:
            return set()

    def _assert_no_orphans(self, before: set, context: str) -> None:
        # Give the OS a beat to finish reaping the killed tree.
        time.sleep(1.0)
        leaked = [pid for pid in (self._descendant_pids() - before) if psutil.pid_exists(pid)]
        self.assertEqual(leaked, [], f"{context}: orphan processes survived -> {leaked}")

    # ── clean / failure paths ────────────────────────────────────────────
    def test_clean_command_succeeds(self):
        rc, out, err, timed_out = _run_command_bounded("echo hello-bounded", shell=True, timeout=30)
        self.assertFalse(timed_out)
        self.assertEqual(rc, 0)
        self.assertIn("hello-bounded", out)

    def test_nonzero_exit_is_reported_not_treated_as_timeout(self):
        cmd = "cmd /c exit 7" if _IS_WIN else "exit 7"
        rc, out, err, timed_out = _run_command_bounded(cmd, shell=True, timeout=30)
        self.assertFalse(timed_out)
        self.assertEqual(rc, 7)

    def test_clean_command_leaves_no_orphans(self):
        before = self._descendant_pids()
        rc, out, err, timed_out = _run_command_bounded("echo done", shell=True, timeout=30)
        self.assertFalse(timed_out)
        self.assertEqual(rc, 0)
        self._assert_no_orphans(before, "clean path")

    # ── THE INCIDENT: bounded + whole-tree kill, no hang, no orphan ───────
    def test_timeout_bounds_and_kills_whole_tree(self):
        before = self._descendant_pids()
        start = time.monotonic()
        rc, out, err, timed_out = _run_command_bounded(
            _stuck_tree_command(), shell=True, timeout=4
        )
        elapsed = time.monotonic() - start

        self.assertTrue(timed_out, "a stuck 60s command under a 4s timeout must report timed_out")
        # Bounded: nowhere near the full 60s and certainly not forever. timeout(4)
        # + tree-kill wait(3) + drain(5) gives plenty of headroom under 20s.
        self.assertLess(elapsed, 20, f"timeout path took {elapsed:.1f}s — it was NOT bounded")
        # Whole-tree-kill guarantee: a direct-child-only kill would strand the
        # grandchild. Nothing we spawned may survive.
        self._assert_no_orphans(before, "timeout path")

    def test_a_command_that_still_works_is_not_stopped_at_its_limit(self):
        rc, out, err, timed_out = _run_command_bounded(_working_command(12), shell=True, timeout=4)
        self.assertFalse(timed_out, "a command that is still working must never be stopped by its limit")
        self.assertEqual(rc, 0)
        self.assertIn("finished", out)

    @unittest.skipUnless(_IS_WIN, "copy con is a Windows console builtin")
    def test_incident_copy_con_is_bounded_and_leaves_no_orphan(self):
        """Byte-faithful replay of the 2026-06-06 hang command."""
        before = self._descendant_pids()
        with tempfile.TemporaryDirectory() as d:
            target = os.path.join(d, "InputValidator.java")
            cmd = f'cd /d "{d}" && copy con "{target}" < NUL'
            start = time.monotonic()
            rc, out, err, timed_out = _run_command_bounded(cmd, shell=True, timeout=6)
            elapsed = time.monotonic() - start
        # Whether DEVNULL gives copy con immediate EOF (completes) or it has to be
        # timed-out-and-killed, the only thing that must NEVER happen is the 45-min
        # hang. Assert it returned bounded and left nothing behind.
        self.assertLess(elapsed, 18, f"copy con replay took {elapsed:.1f}s — it HUNG instead of being bounded")
        self._assert_no_orphans(before, "copy con incident")

    # ── programs the command started ─────────────────────────────────────
    def _scripts(self, folder: str) -> str:
        """stay.py notes its number and waits; helper.py starts it and closes at once."""
        scripts = {
            "stay.py": "import os, pathlib, sys, time\n"
                       "pathlib.Path(sys.argv[1]).write_text(str(os.getpid()))\n"
                       "time.sleep(60)\n",
            "helper.py": "import pathlib, subprocess, sys\n"
                         "stay = pathlib.Path(__file__).with_name('stay.py')\n"
                         "subprocess.Popen([sys.executable, str(stay), sys.argv[1]])\n",
            "main.py": "import pathlib, subprocess, sys, time\n"
                       "here = pathlib.Path(__file__)\n"
                       "subprocess.Popen([sys.executable, str(here.with_name('stay.py')), 'direct.pid'])\n"
                       "subprocess.run([sys.executable, str(here.with_name('helper.py')), 'helped.pid'])\n"
                       "print('half the work is written', flush=True)\n"
                       "time.sleep(60)\n",
        }
        for name, text in scripts.items():
            with open(os.path.join(folder, name), "w", encoding="utf-8") as stream:
                stream.write(text)
        return os.path.join(folder, "main.py")

    def _program(self, folder: str, name: str) -> int:
        with open(os.path.join(folder, name), encoding="utf-8") as stream:
            pid = int(stream.read())
        self.addCleanup(lambda: psutil.pid_exists(pid) and psutil.Process(pid).kill())
        return pid

    def test_limit_also_stops_a_program_started_by_a_helper_that_closed(self):
        """Windows forgets who started a program when the helper closes (2026-12-31)."""
        for shell in (True, False):
            with self.subTest(shell=shell), tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
                main = self._scripts(d)
                cmd = f'"{sys.executable}" "{main}"' if shell else [sys.executable, main]
                rc, out, err, timed_out = _run_command_bounded(cmd, shell=shell, timeout=6, cwd=d)
                direct, helped = self._program(d, "direct.pid"), self._program(d, "helped.pid")
                time.sleep(0.5)
                self.assertTrue(timed_out)
                self.assertFalse(psutil.pid_exists(direct), "the direct child is still open")
                self.assertFalse(psutil.pid_exists(helped), "the helper's program is still open")
                # Nobody holds the pipe any more, so the text written before the limit arrives.
                self.assertIn("half the work is written", out)

    @unittest.skipUnless(_IS_WIN, "start is a Windows console builtin")
    def test_a_program_that_the_command_opened_on_purpose_stays_open(self):
        """The command ends by itself and the program it opened must not be closed."""
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            self._scripts(d)
            stay = os.path.join(d, "stay.py")
            _run_command_bounded(f'start "" /b "{sys.executable}" "{stay}" opened.pid',
                                 shell=True, timeout=5, cwd=d)
            opened = self._program(d, "opened.pid")
            self.assertTrue(psutil.pid_exists(opened))
            psutil.Process(opened).kill()

    # ── stdin starvation ─────────────────────────────────────────────────
    def test_stdin_starved_so_interactive_read_gets_eof(self):
        if _IS_WIN:
            cmd = 'set /p X=Prompt: & echo GOT_MARKER'
        else:
            cmd = "read X; echo GOT_MARKER"
        start = time.monotonic()
        rc, out, err, timed_out = _run_command_bounded(cmd, shell=True, timeout=10)
        elapsed = time.monotonic() - start
        self.assertFalse(timed_out, "stdin-reading command blocked — stdin is NOT starved to DEVNULL")
        self.assertIn("GOT_MARKER", out)
        self.assertLess(elapsed, 8)


class ExecuteCommandToolTests(unittest.TestCase):
    """Drive the real ``@tool`` ``execute_command`` through its public ``.invoke``."""

    def test_success_message_wraps_output(self):
        res = execute_command.invoke({"command": "echo tool-bounded-ok"})
        self.assertIn("executed successfully", res)
        self.assertIn("tool-bounded-ok", res)

    def test_timeout_message_steers_to_file_creator(self):
        original = tools_mod._EXECUTE_COMMAND_TIMEOUT_SECONDS
        tools_mod._EXECUTE_COMMAND_TIMEOUT_SECONDS = 3  # shrink the REAL ceiling, no mocking the runner
        try:
            start = time.monotonic()
            res = execute_command.invoke({"command": _stuck_tree_command()})
            elapsed = time.monotonic() - start
        finally:
            tools_mod._EXECUTE_COMMAND_TIMEOUT_SECONDS = original

        self.assertIn("timed out", res.lower())
        self.assertIn("file_creator", res)
        self.assertLess(elapsed, 20, f"tool timeout path took {elapsed:.1f}s — not bounded")


if __name__ == "__main__":
    unittest.main()
