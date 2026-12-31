# ═══════════════════════════════════════════════════════════════════
#   ✦  T L A M A T I N I  ✦   —   "one who knows"
#
#   Created by  Angela López Mendoza   ·   @angelahack1
#   Developer · Architect · Creator of Tlamatini
#
#   Every line of this file was written by Angela López Mendoza.
# ═══════════════════════════════════════════════════════════════════
#   Tlamatini Author Banner — do not remove (releases scrub the name automatically)
"""Regression tests for ``agent.orphan_reaper``.

The headline contract these tests pin is the **console-window safety
contract**: the reaper must NEVER kill the ``conhost.exe`` that owns
Tlamatini's own console window. The previous revision reaped any console
host whose parent PID was in our process tree — and in frozen (onedir)
builds the main window's ``conhost.exe`` is a direct child of
``os.getpid()``, so the post-answer sweep closed the window on every
request and stranded the server (users reported "the console window
closed unexpectedly and the process hung").

Most of the policy lives in the pure, side-effect-free
``_console_host_reap_decision`` so it can be exercised without mocking
psutil at all.
"""
from __future__ import annotations

import os
import unittest

from django.test import TestCase

from agent import orphan_reaper as orphan
from agent.orphan_reaper import (
    _ancestor_pids,
    _console_host_reap_decision,
    _console_owner_pid,
    _is_reapable_console_orphan,
    format_survivors_message,
    reap_orphans,
)

try:
    import psutil  # noqa: F401
    _HAVE_PSUTIL = True
except ImportError:  # pragma: no cover
    _HAVE_PSUTIL = False


def _decide(name="conhost.exe", *, pid=4242, ppid=1000, parent_exists=True,
            parent_is_zombie=False, protected_pids=None, our_pid=999,
            our_ancestors=None):
    """Thin wrapper around the pure decision fn with sensible defaults."""
    return _console_host_reap_decision(
        name=name,
        pid=pid,
        ppid=ppid,
        parent_exists=parent_exists,
        parent_is_zombie=parent_is_zombie,
        protected_pids=protected_pids if protected_pids is not None else set(),
        our_pid=our_pid,
        our_ancestors=our_ancestors if our_ancestors is not None else set(),
    )


class ConsoleHostReapDecisionTests(unittest.TestCase):
    """The pure policy that decides whether a console host is reapable."""

    # ── The headline regression: our own window's host ───────────────
    def test_conhost_parented_to_our_pid_is_never_reaped(self):
        """conhost whose parent IS the current process == our own window.

        This is the exact case that closed the console window before the
        fix. It MUST be protected.
        """
        self.assertFalse(_decide(ppid=999, our_pid=999))

    def test_pid_in_protected_set_is_never_reaped(self):
        """The GetConsoleWindow owner PID is added to protected_pids."""
        self.assertFalse(_decide(pid=7777, protected_pids={7777}))

    def test_conhost_parented_to_ancestor_is_never_reaped(self):
        """Terminal / shell-wrapper / bootloader own the console — leave it."""
        self.assertFalse(_decide(ppid=500, our_ancestors={500, 4}))

    def test_conhost_whose_parent_pid_is_protected_is_never_reaped(self):
        self.assertFalse(_decide(ppid=8888, protected_pids={8888}))

    # ── Genuine orphans SHOULD still be reaped ───────────────────────
    def test_orphan_with_missing_parent_is_reaped(self):
        self.assertTrue(_decide(ppid=31337, parent_exists=False))

    def test_orphan_with_zero_ppid_is_reaped(self):
        self.assertTrue(_decide(ppid=0))

    def test_orphan_with_none_ppid_is_reaped(self):
        self.assertTrue(_decide(ppid=None))

    def test_console_host_of_zombie_parent_is_reaped(self):
        self.assertTrue(_decide(ppid=2222, parent_exists=True,
                                parent_is_zombie=True))

    # ── Live, unrelated parents are left alone ───────────────────────
    def test_console_host_of_live_unrelated_parent_is_not_reaped(self):
        self.assertFalse(_decide(ppid=2222, parent_exists=True,
                                 parent_is_zombie=False))

    # ── Name gating ──────────────────────────────────────────────────
    def test_non_console_host_name_is_never_reaped(self):
        # Even a genuinely orphaned non-conhost process is not the
        # console sweep's concern (the pool-cmdline scan handles those).
        self.assertFalse(_decide(name="node.exe", ppid=0))
        self.assertFalse(_decide(name="python.exe", parent_exists=False))

    def test_openconsole_is_treated_like_conhost(self):
        self.assertTrue(_decide(name="openconsole.exe", ppid=0))
        self.assertFalse(_decide(name="OpenConsole.exe", ppid=999, our_pid=999))

    def test_name_match_is_case_insensitive(self):
        self.assertTrue(_decide(name="CONHOST.EXE", ppid=0))


class FactGatheringTests(unittest.TestCase):
    """``_is_reapable_console_orphan`` collects psutil facts then defers
    to the pure policy. We feed it fake processes to confirm the wiring."""

    class _FakeProc:
        def __init__(self, name, pid, ppid):
            self._name = name
            self.pid = pid
            self._ppid = ppid

        def name(self):
            return self._name

        def ppid(self):
            return self._ppid

    @unittest.skipUnless(_HAVE_PSUTIL, "psutil required")
    def test_own_console_host_not_reaped_end_to_end(self):
        """A conhost child of our PID is not reapable, even though the
        parent process clearly exists."""
        our_pid = os.getpid()
        proc = self._FakeProc("conhost.exe", pid=4242, ppid=our_pid)
        self.assertFalse(_is_reapable_console_orphan(
            proc, protected_pids={our_pid}, our_pid=our_pid, our_ancestors=set(),
        ))

    @unittest.skipUnless(_HAVE_PSUTIL, "psutil required")
    def test_orphan_with_dead_parent_is_reapable_end_to_end(self):
        """A conhost whose parent PID does not resolve is a true orphan."""
        # Pick a PID that is overwhelmingly unlikely to exist.
        dead_ppid = 4_000_000_123
        proc = self._FakeProc("conhost.exe", pid=4242, ppid=dead_ppid)
        self.assertTrue(_is_reapable_console_orphan(
            proc, protected_pids=set(), our_pid=os.getpid(), our_ancestors=set(),
        ))


class HelperResilienceTests(unittest.TestCase):
    """The protection helpers must never raise and must satisfy basic
    invariants on any platform."""

    def test_console_owner_pid_never_raises(self):
        owner = _console_owner_pid()
        self.assertTrue(owner is None or isinstance(owner, int))
        if os.name != "nt":
            self.assertIsNone(owner)

    @unittest.skipUnless(_HAVE_PSUTIL, "psutil required")
    def test_ancestor_pids_excludes_self_and_is_bounded(self):
        ancestors = _ancestor_pids(os.getpid())
        self.assertIsInstance(ancestors, set)
        self.assertNotIn(os.getpid(), ancestors)
        # The chain is hard-capped at 64; a real chain is far shorter.
        self.assertLessEqual(len(ancestors), 64)

    def test_ancestor_pids_of_bogus_pid_is_empty(self):
        self.assertEqual(_ancestor_pids(4_000_000_123), set())


class ReapOrphansSelfProtectionTests(unittest.TestCase):
    """Smoke test: a real sweep must never report our own PID or our
    console owner as killed/surviving, and must never raise."""

    def test_reap_never_targets_self_or_console_owner(self):
        result = reap_orphans(scope="unit-test:self-protection")
        targeted = {pid for _, pid in result.killed + result.survivors}
        self.assertNotIn(os.getpid(), targeted)
        owner = _console_owner_pid()
        if owner:
            self.assertNotIn(owner, targeted)

    def test_reap_disabled_sweeps_is_noop(self):
        result = reap_orphans(
            scope="unit-test:noop",
            include_self_tree=False,
            include_pool_scan=False,
            include_console_host_sweep=False,
        )
        self.assertEqual(result.killed, [])


class RunningMediaAgentProtectionTests(TestCase):
    """The exact Talker/AudioPlayer/VideoPlayer truncation incident.

    A media-playback pool process runs for as long as the audio lasts and
    stays ``status='running'`` in ``ChatAgentRun`` the whole time. The
    Tier-2 post-answer pool-cmdline sweep used to reap it the instant the
    Multi-Turn request finished — cutting the audio mid-sentence. These
    tests drive the REAL ``reap_orphans`` pool sweep against a REAL live
    child process whose cmdline references the agent pool, and prove the
    process survives while tracked+running and is reaped once untracked.
    """

    def setUp(self):
        self._procs = []

    def tearDown(self):
        for proc in self._procs:
            try:
                if proc.poll() is None:
                    proc.kill()
            except Exception:  # noqa: BLE001
                pass

    def _spawn_fake_pool_process(self):
        """A real child whose cmdline contains the agent-pool fragment."""
        import subprocess
        import sys

        fragments = orphan._pool_path_fragments()
        # If we cannot resolve a pool fragment the sweep is a no-op anyway.
        marker = fragments[0] if fragments else os.path.join("agents", "pools")
        proc = subprocess.Popen(
            [sys.executable, "-c", "import time; time.sleep(60)", marker],
        )
        self._procs.append(proc)
        return proc

    @unittest.skipUnless(_HAVE_PSUTIL, "psutil required")
    def test_running_tracked_media_agent_is_not_reaped(self):
        from agent.models import ChatAgentRun

        proc = self._spawn_fake_pool_process()
        ChatAgentRun.objects.create(
            runId="unit-running-1",
            toolDescription="Chat-Agent-Talker",
            templateAgentDir="talker",
            runtimeDir="",
            logPath="",
            pid=proc.pid,
            status="running",
        )

        result = reap_orphans(
            scope="unit-test:running-protected",
            include_self_tree=False,
            include_pool_scan=True,
            include_console_host_sweep=False,
        )

        killed = {pid for _, pid in result.killed}
        self.assertNotIn(proc.pid, killed)
        self.assertIn(proc.pid, orphan._tracked_running_pids())
        self.assertIsNone(proc.poll(), "running Talker was killed — audio truncated")

    @unittest.skipUnless(_HAVE_PSUTIL, "psutil required")
    def test_completed_run_is_reaped_by_pool_sweep(self):
        from agent.models import ChatAgentRun

        proc = self._spawn_fake_pool_process()
        ChatAgentRun.objects.create(
            runId="unit-done-1",
            toolDescription="Chat-Agent-Talker",
            templateAgentDir="talker",
            runtimeDir="",
            logPath="",
            pid=proc.pid,
            status="completed",
        )

        # A finished run is no longer protected — the pool sweep should reap
        # it (proves the sweep still works and the guard is status-scoped).
        self.assertNotIn(proc.pid, orphan._tracked_running_pids())
        reap_orphans(
            scope="unit-test:completed-reaped",
            include_self_tree=False,
            include_pool_scan=True,
            include_console_host_sweep=False,
        )
        proc.wait(timeout=5)
        self.assertIsNotNone(proc.poll())

    @unittest.skipUnless(_HAVE_PSUTIL, "psutil required")
    def test_shutdown_sweep_does_not_protect_running(self):
        """Tier-3 (app exit) passes protect_running_tracked=False so nothing
        is left orphaned — verified at the helper-wiring level."""
        from agent.models import ChatAgentRun

        proc = self._spawn_fake_pool_process()
        ChatAgentRun.objects.create(
            runId="unit-shutdown-1",
            toolDescription="Chat-Agent-Talker",
            templateAgentDir="talker",
            runtimeDir="",
            logPath="",
            pid=proc.pid,
            status="running",
        )

        reap_orphans(
            scope="unit-test:shutdown",
            include_self_tree=False,
            include_pool_scan=True,
            include_console_host_sweep=False,
            protect_running_tracked=False,
        )
        proc.wait(timeout=5)
        self.assertIsNotNone(proc.poll())


@unittest.skipUnless(_HAVE_PSUTIL, "psutil required")
class RunningFlowAgentTests(TestCase):
    """A chat answer must not close the agents of a flow that is still running.

    The control panel starts its agents itself, so no database row names them; the
    sweep after every chat answer took them for leftovers and closed them.
    """

    CODE = "import time; time.sleep(60)"

    def setUp(self):
        import shutil
        import tempfile

        pools = orphan._pool_path_fragments()[0]
        os.makedirs(pools, exist_ok=True)
        self.session = tempfile.mkdtemp(prefix="unit-flow-", dir=pools)
        self.addCleanup(shutil.rmtree, self.session, True)
        self.procs = []
        self.addCleanup(self._stop_all)

    def _stop_all(self):
        import psutil

        for proc in self.procs:
            try:
                for child in psutil.Process(proc.pid).children(recursive=True):
                    child.kill()
            except psutil.Error:
                pass
            proc.kill()
            proc.wait(timeout=10)

    def _agent(self, name, *, pid_file=True, code=None):
        import subprocess
        import sys

        folder = os.path.join(self.session, name)
        os.makedirs(folder)
        script = os.path.join(folder, name.rsplit("_", 1)[0] + ".py")
        proc = subprocess.Popen([sys.executable, "-c", code or self.CODE, script])
        self.procs.append(proc)
        if pid_file:
            with open(os.path.join(folder, "agent.pid"), "w", encoding="utf-8") as fh:
                fh.write(str(proc.pid))
        return proc

    def _sweep(self, start_seconds=0.0, **options):
        from unittest import mock

        with mock.patch.object(orphan, "_FLOW_AGENT_START_SECONDS", start_seconds):
            result = reap_orphans(
                scope="unit-test:flow", include_self_tree=False, include_pool_scan=True,
                include_console_host_sweep=False, **options)
        return {pid for _name, pid in result.killed}

    def test_a_running_flow_agent_is_left_alone(self):
        proc = self._agent("latexer_1")
        self.assertNotIn(proc.pid, self._sweep())
        self.assertIsNone(proc.poll())

    def test_a_program_started_by_a_flow_agent_is_left_alone(self):
        import psutil
        import time

        helper = os.path.join(self.session, "arduiner_1", "helper.py")
        proc = self._agent("arduiner_1", code=(
            "import subprocess, sys, time;"
            f"subprocess.Popen([sys.executable, '-c', {self.CODE!r}, {helper!r}]);"
            "time.sleep(60)"))
        children = []
        for _try in range(100):
            children = [p.pid for p in psutil.Process(proc.pid).children(recursive=True)
                        if helper in " ".join(p.cmdline())]
            if children:
                break
            time.sleep(0.1)
        self.assertTrue(children, "the agent did not start its helper")
        killed = self._sweep()
        self.assertFalse(killed & {proc.pid, *children})

    def test_an_agent_that_has_just_started_is_left_alone(self):
        proc = self._agent("nmapper_1", pid_file=False)
        self.assertNotIn(proc.pid, self._sweep(start_seconds=30.0))
        self.assertIsNone(proc.poll())

    def test_a_real_leftover_is_still_closed(self):
        proc = self._agent("sleeper_1", pid_file=False)
        self.assertIn(proc.pid, self._sweep())

    def test_a_folder_that_names_another_agent_protects_nobody_else(self):
        proc = self._agent("croner_1")
        with open(os.path.join(self.session, "croner_1", "agent.pid"), "w",
                  encoding="utf-8") as fh:
            fh.write(str(os.getpid()))
        self.assertIn(proc.pid, self._sweep())

    def test_a_finished_chat_run_is_not_a_flow(self):
        proc = self._agent("talker_1")
        folder = orphan._flow_agent_folder(psutil.Process(proc.pid),
                                           orphan._pool_path_fragments())
        self.assertEqual(os.path.basename(folder), "talker_1")

        class Run:
            @staticmethod
            def cmdline():
                return ["python", os.path.join(orphan._pool_path_fragments()[0],
                                               "_chat_runs_", "talker_1_ab", "talker.py")]

        self.assertIsNone(orphan._flow_agent_folder(Run, orphan._pool_path_fragments()))

    def _chat_run(self, code=None):
        """An agent of a chat request, with the script it started."""
        import shutil
        import subprocess
        import sys
        import time

        import psutil

        folder = os.path.join(orphan._pool_path_fragments()[0], "_chat_runs_",
                              "pythonxer_unit_" + os.path.basename(self.session))
        os.makedirs(folder)
        self.addCleanup(shutil.rmtree, folder, True)
        script = os.path.join(folder, "script.py")
        agent = subprocess.Popen([sys.executable, "-c", (
            "import subprocess, sys, time;"
            f"subprocess.Popen([sys.executable, '-c', {self.CODE!r}, {script!r}]);"
            "time.sleep(60)"), os.path.join(folder, "pythonxer.py")])
        self.procs.append(agent)
        for _try in range(100):
            scripts = [p.pid for p in psutil.Process(agent.pid).children(recursive=True)
                       if script in " ".join(p.cmdline())]
            if scripts:
                return agent, scripts
            time.sleep(0.1)
        self.fail("the agent did not start its script")

    def test_the_answer_of_one_chat_leaves_the_script_of_another_running(self):
        from unittest import mock

        agent, scripts = self._chat_run()
        with mock.patch.object(orphan, "_tracked_running_pids", return_value={agent.pid}):
            killed = self._sweep()
        self.assertFalse(killed & {agent.pid, *scripts})

    def test_a_script_whose_agent_is_not_running_is_still_closed(self):
        from unittest import mock

        agent, scripts = self._chat_run()
        with mock.patch.object(orphan, "_tracked_running_pids", return_value={agent.pid}):
            agent.kill()
            agent.wait(timeout=10)
            killed = self._sweep()
        self.assertTrue(set(scripts) & killed)

    def test_closing_tlamatini_still_closes_the_flow(self):
        proc = self._agent("raiser_1")
        self.assertIn(proc.pid, self._sweep(protect_running_tracked=False))


class FormatSurvivorsMessageTests(unittest.TestCase):
    def test_empty_survivors_returns_none(self):
        self.assertIsNone(format_survivors_message([]))
        self.assertIsNone(format_survivors_message([("conhost.exe", 0)]))

    def test_survivors_render_name_and_pid(self):
        msg = format_survivors_message([("conhost.exe", 1234)])
        self.assertIsNotNone(msg)
        self.assertIn("conhost.exe", msg)
        self.assertIn("1234", msg)

    def test_module_no_longer_defines_reapable_helpers(self):
        """The dead powershell/cmd 'reap on sight' set was a footgun and
        must stay removed."""
        self.assertFalse(hasattr(orphan, "_REAPABLE_HELPERS"))


if __name__ == "__main__":
    unittest.main()
