# Tlamatini Author Banner — Created by Angela López Mendoza · @angelahack1
"""The chat waits for an agent that works, and never for one that hangs (2026-12-27).

Angela: "if the agent hangs indefinitely ... Tlamatini will hang forever!".  Three
minutes without a sign of life end the wait, and the three minutes are a setting.
"""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

from agent import run_liveness, tools
from agent.chat_agent_registry import WRAPPED_CHAT_AGENT_SPECS
from agent.run_liveness import RunWatch, Sample

PID = 4242


class _Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


class RunWatchTests(unittest.TestCase):
    """How silence is counted, with a clock and measurements under control."""

    def _watch(self, sample):
        self.clock = _Clock()
        self.sample = sample
        self.measured = 0

        def sampler(_pid):
            self.measured += 1
            return self.sample

        return RunWatch("", sampler=sampler, clock=self.clock)

    def _look(self, watch, seconds, limit=180.0, **kwargs):
        self.clock.now += seconds
        return watch.silent_seconds(PID, limit=limit, **kwargs)

    def test_a_process_that_does_nothing_is_silent(self):
        watch = self._watch(Sample({PID: (1.0, 100.0)}))
        silent = [self._look(watch, 2) for _ in range(90)]
        self.assertAlmostEqual(silent[-1], 180.0)

    def test_processor_use_is_a_sign_of_life(self):
        watch = self._watch(Sample({PID: (1.0, 0.0)}))
        for step in range(200):
            self.sample = Sample({PID: (1.0 + step * 0.1, 0.0)})
            self.assertLess(self._look(watch, 2), 20)

    def test_moving_data_is_a_sign_of_life(self):
        watch = self._watch(Sample({PID: (1.0, 0.0)}))
        for step in range(200):
            self.sample = Sample({PID: (1.0, step * 50_000.0)})
            self.assertLess(self._look(watch, 2), 20)

    def test_a_child_that_starts_or_ends_is_a_sign_of_life(self):
        watch = self._watch(Sample({PID: (1.0, 0.0)}))
        for step in range(40):
            self.sample = Sample({PID: (1.0, 0.0), 5000 + step: (0.0, 0.0)})
            self.assertLess(self._look(watch, 15), 20)

    def test_the_local_model_working_for_it_is_a_sign_of_life(self):
        """The agent itself is silent; Ollama, on the other end, is not."""
        watch = self._watch(Sample({PID: (1.0, 0.0)}, {99: (5.0, 0.0)}))
        for step in range(200):
            self.sample = Sample({PID: (1.0, 0.0)}, {99: (5.0 + step, 0.0)})
            self.assertLess(self._look(watch, 2), 20)

    def test_a_local_model_that_does_nothing_is_not(self):
        watch = self._watch(Sample({PID: (1.0, 0.0)}, {99: (5.0, 0.0)}))
        silent = [self._look(watch, 2) for _ in range(90)]
        self.assertAlmostEqual(silent[-1], 180.0)

    def test_a_process_that_only_wakes_up_to_check_is_silent(self):
        """One 16 ms step of processor time every half a minute is not work."""
        watch = self._watch(Sample({PID: (1.0, 0.0)}))
        silent = 0.0
        for step in range(90):
            self.sample = Sample({PID: (1.0 + 0.0156 * (step // 15), 0.0)})
            silent = self._look(watch, 2)
        self.assertAlmostEqual(silent, 180.0)

    def test_a_script_that_prints_one_short_line_is_alive(self):
        watch = self._watch(Sample({PID: (1.0, 0.0)}, operations={5000: 0}))
        watch._runs_a_script = True
        for step in range(200):
            self.sample = Sample({PID: (1.0, 0.0)}, operations={5000: step // 10})
            self.assertLess(self._look(watch, 2), 40)

    def test_a_script_that_only_waits_is_still_silent(self):
        watch = self._watch(Sample({PID: (1.0, 0.0)}, operations={5000: 7}))
        watch._runs_a_script = True
        self.assertAlmostEqual([self._look(watch, 2) for _ in range(90)][-1], 180.0)

    def test_only_the_agents_that_run_a_script_are_measured_this_way(self):
        watch = self._watch(Sample({PID: (1.0, 0.0)}, operations={5000: 0}))
        for step in range(90):
            self.sample = Sample({PID: (1.0, 0.0)}, operations={5000: step})
            silent = self._look(watch, 2)
        self.assertAlmostEqual(silent, 180.0)
        self.assertEqual({spec.key for spec in WRAPPED_CHAT_AGENT_SPECS if spec.runs_a_script},
                         {'executer', 'pythonxer'})

    def test_what_cannot_be_measured_is_never_called_silent(self):
        watch = self._watch(None)
        for _ in range(200):
            self.assertLess(self._look(watch, 2), 20)

    def test_waiting_for_tlamatini_herself_is_not_silence(self):
        watch = self._watch(Sample({PID: (1.0, 0.0)}, talks_to_us=True))
        for _ in range(200):
            self.assertLess(self._look(watch, 2), 20)

    def test_a_new_line_in_the_log_is_a_sign_of_life(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "agent.log")
            open(path, "w", encoding="utf-8").close()
            clock = _Clock()
            watch = RunWatch(path, sampler=lambda _pid: Sample({PID: (1.0, 0.0)}), clock=clock)
            clock.now += 100
            self.assertEqual(watch.silent_seconds(PID), 100.0)
            with open(path, "a", encoding="utf-8") as handle:
                handle.write("still here\n")
            clock.now += 10
            self.assertEqual(watch.silent_seconds(PID), 0.0)

    def test_it_is_measured_again_right_before_it_is_called_silent(self):
        watch = self._watch(Sample({PID: (1.0, 0.0)}))
        self._look(watch, 0)
        self._look(watch, 175)
        self.sample = Sample({PID: (9.0, 0.0)})   # it woke up a moment ago
        self.assertEqual(self._look(watch, 6), 0.0)

    def test_the_total_wait_adds_up_and_starts_again_with_a_new_request(self):
        watch = self._watch(None)
        for _ in range(11):
            self._look(watch, 2, request=1)
        self.assertAlmostEqual(watch.waited_seconds, 20.0)
        self._look(watch, 3600, request=1)        # an hour spent on something else
        self.assertAlmostEqual(watch.waited_seconds, 80.0)
        self._look(watch, 2, request=2)
        self.assertEqual(watch.waited_seconds, 0.0)


class RealProcessTests(unittest.TestCase):
    """The same questions, asked about real processes on this computer."""

    def _child(self, code):
        child = subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.DEVNULL,
                                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        self.addCleanup(child.wait, 10)
        self.addCleanup(child.kill)
        time.sleep(2.0)
        return child

    def _silent_after(self, pid, looks=8):
        watch = RunWatch("", window=1.0)
        silent = 0.0
        for _ in range(looks):
            silent = watch.silent_seconds(pid, limit=30)
            time.sleep(0.6)
        return silent

    def test_a_hung_process_is_silent(self):
        child = self._child("import time; time.sleep(120)")
        self.assertGreater(self._silent_after(child.pid), 3.0)

    def test_a_busy_process_is_not(self):
        child = self._child("while True: pass")
        self.assertLess(self._silent_after(child.pid), 3.0)

    def test_an_agent_waiting_for_a_busy_local_server_is_not_silent(self):
        server = self._child_server(busy=True)
        self.assertLess(self._silent_after(self._client(server)), 3.0)

    def test_an_agent_waiting_for_a_dead_local_server_is_silent(self):
        server = self._child_server(busy=False)
        self.assertGreater(self._silent_after(self._client(server)), 3.0)

    def _child_server(self, busy):
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        work = "\nwhile True: pass" if busy else "\nimport time; time.sleep(120)"
        self._child("import socket; s = socket.socket(); s.bind(('127.0.0.1', %d)); s.listen(); "
                    "c = s.accept()%s" % (port, work))
        return port

    def _client(self, port):
        return self._child("import socket; s = socket.create_connection(('127.0.0.1', %d)); "
                           "s.recv(1)" % port).pid


class _Run:
    def __init__(self, template="executer", status="running"):
        self.runId = f"run-{id(self)}"
        self.templateAgentDir = template
        self.status = status
        self.pid = PID
        self.logPath = ""


class WaitDecisionTests(unittest.TestCase):
    """What ``chat_agent_run_wait`` does with the answer."""

    def _wait(self, run, *, sample=None, settings=None, finish_after=None, interruption="", **kwargs):
        values = {"chat_agent_run_wait_hang_seconds": 180, "chat_agent_run_wait_max_seconds": 1800}
        values.update(settings or {})
        started = time.monotonic()

        def reconcile(subject):
            if finish_after is not None and time.monotonic() - started >= finish_after:
                subject.status = "completed"
            return subject

        watch = RunWatch("", sampler=lambda _pid: sample, window=0.2)
        with mock.patch.object(tools, "get_chat_agent_run", return_value=run), \
             mock.patch.object(tools, "reconcile_chat_agent_run", side_effect=reconcile), \
             mock.patch.object(tools, "get_int_config_value",
                               side_effect=lambda key, default, minimum=None: values.get(key, default)), \
             mock.patch.object(tools, "_run_wait_interruption", return_value=interruption), \
             mock.patch.object(run_liveness, "watch_for", return_value=watch), \
             mock.patch.object(tools, "serialize_chat_agent_run",
                               side_effect=lambda subject, **_kw: {"status": subject.status,
                                                                   "run_id": subject.runId}):
            payload = json.loads(tools.chat_agent_run_wait.func(run.runId, poll_interval_seconds=1, **kwargs))
        return payload, time.monotonic() - started

    def test_the_default_waits_until_the_agent_finishes(self):
        payload, seconds = self._wait(_Run(), finish_after=2.5)
        self.assertEqual((payload["status"], payload["wait_ended"]), ("completed", "finished"))
        self.assertLess(seconds, 6)

    def test_a_hung_agent_ends_the_wait_after_the_configured_seconds(self):
        payload, seconds = self._wait(_Run(), sample=Sample({PID: (1.0, 0.0)}),
                                      settings={"chat_agent_run_wait_hang_seconds": 3})
        self.assertEqual((payload["status"], payload["wait_ended"]), ("running", "no_sign_of_life"))
        self.assertIn("STUCK", payload["message"])
        self.assertIn("for 3 seconds", payload["message"])
        self.assertIn("never describe a result you have not read", payload["message"])
        self.assertGreaterEqual(seconds, 2.9)
        self.assertLess(seconds, 8)

    def test_zero_turns_the_hang_check_off(self):
        payload, _ = self._wait(_Run(), sample=Sample({PID: (1.0, 0.0)}), max_seconds=3,
                                settings={"chat_agent_run_wait_hang_seconds": 0})
        self.assertEqual(payload["wait_ended"], "time_limit")

    def test_an_agent_that_works_stops_at_the_longest_total_wait(self):
        payload, _ = self._wait(_Run(), settings={"chat_agent_run_wait_max_seconds": 2})
        self.assertEqual((payload["status"], payload["wait_ended"]), ("running", "total_limit"))
        self.assertIn("still working", payload["message"])

    def test_cancel_and_a_new_message_end_the_wait_at_once(self):
        for word in ("cancelled", "steer"):
            payload, seconds = self._wait(_Run(), interruption=word)
            self.assertEqual(payload["wait_ended"], word)
            self.assertLess(seconds, 2)

    def test_an_agent_that_never_finishes_by_itself_gets_a_short_wait(self):
        with mock.patch.object(tools, "_RUN_WAIT_WATCHER_SECONDS", 2):
            payload, _ = self._wait(_Run("monitor_log"), sample=Sample({PID: (1.0, 0.0)}),
                                    settings={"chat_agent_run_wait_hang_seconds": 1})
        self.assertEqual(payload["wait_ended"], "time_limit")
        self.assertIn("never finishes by itself", payload["message"])

    def test_agents_whose_job_is_to_be_quiet_are_not_called_stuck(self):
        for template in ("sleeper", "asker"):
            payload, _ = self._wait(_Run(template), sample=Sample({PID: (1.0, 0.0)}), max_seconds=3,
                                    settings={"chat_agent_run_wait_hang_seconds": 1})
            self.assertEqual(payload["wait_ended"], "time_limit", template)

    def test_only_these_agents_are_treated_differently(self):
        self.assertEqual({s.template_dir for s in WRAPPED_CHAT_AGENT_SPECS if s.runs_until_stopped},
                         {"monitor_log", "monitor_netstat", "recmailer"})
        self.assertEqual({s.template_dir for s in WRAPPED_CHAT_AGENT_SPECS if s.quiet_while_waiting},
                         {"asker", "sleeper"})

    def test_looking_at_a_hung_agent_says_so_too(self):
        run = _Run()
        payload = {}
        with mock.patch.object(tools, "_run_gave_up", return_value="no_sign_of_life"):
            tools._note_unfinished_run(payload, run)
        self.assertEqual(payload["wait_ended"], "no_sign_of_life")
        run.status = "completed"
        payload = {}
        tools._note_unfinished_run(payload, run)
        self.assertEqual(payload, {})


class SettingsAndTextTests(unittest.TestCase):
    HERE = os.path.dirname(os.path.abspath(__file__))

    def test_three_minutes_is_the_default_and_both_limits_are_settings(self):
        self.assertEqual(tools._RUN_WAIT_HANG_SECONDS, 180)
        spec = next(s for s in WRAPPED_CHAT_AGENT_SPECS if s.template_dir == "executer")
        values = {"chat_agent_run_wait_hang_seconds": 45, "chat_agent_run_wait_max_seconds": 600}
        with mock.patch.object(tools, "get_int_config_value",
                               side_effect=lambda key, default, minimum=None: values[key]):
            self.assertEqual(tools._run_wait_limits(spec), (45, 600))

    def test_the_model_is_told_not_to_choose_a_limit(self):
        text = tools.chat_agent_run_wait.description
        self.assertIn("DO NOT PASS ``max_seconds`` unless the user named a time limit", text)
        self.assertEqual(tools.chat_agent_run_wait.args["max_seconds"]["default"], 0)
        for name in ("mcp_agent.py", "prompt.pmt"):
            with open(os.path.join(self.HERE, name), encoding="utf-8") as handle:
                self.assertIn("chat_agent_run_wait` with its", handle.read(), name)


class NeverPollForeverTests(unittest.TestCase):
    """A weak model that keeps asking about a stuck agent must not hold the chat."""

    def test_the_third_look_at_a_stuck_agent_ends_the_request(self):
        from langchain_core.messages import AIMessage

        from agent.mcp_agent import MultiTurnToolAgentExecutor

        class _Model:
            def __init__(self):
                self.calls = 0

            def bind_tools(self, _tools, **_kwargs):
                return self

            def invoke(self, _messages, *_args, **_kwargs):
                self.calls += 1
                if self.calls > 30:
                    raise AssertionError("the chat kept polling a stuck agent")
                return AIMessage(content="", tool_calls=[{
                    "name": "chat_agent_run_status", "args": {"run_id": "abc"}, "id": f"c{self.calls}"}])

        from langchain_core.tools import tool as make_tool

        @make_tool
        def chat_agent_run_status(run_id: str) -> str:
            """Status."""
            return json.dumps({"status": "running", "run_id": run_id, "wait_ended": "no_sign_of_life",
                               "message": "Executer looks STUCK."})

        model = _Model()
        executor = MultiTurnToolAgentExecutor(llm=model, tools=[chat_agent_run_status], system_prompt="x")
        done = {}
        worker = threading.Thread(
            target=lambda: done.update(executor.invoke({"input": "run it", "chat_history": []})), daemon=True)
        worker.start()
        worker.join(60)
        self.assertFalse(worker.is_alive(), "the request never ended")
        self.assertLess(model.calls, 10)
        self.assertIn("output", done)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
