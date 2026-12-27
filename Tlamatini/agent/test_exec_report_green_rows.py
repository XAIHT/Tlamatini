# Tlamatini Author Banner — Created by Angela López Mendoza · @angelahack1
"""A row of the Exec Report is green only when the agent did the work.

Seen on 2026-12-26: Deleter deleted nothing, File-Extractor found no file and
Apirer got a 404, and all three rows were green, because those agents always
exit 0 and publish no status.  An agent that outlived its launch call also kept
the green row it got for having STARTED, even when it failed a minute later.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import threading
import unittest
import uuid
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest import mock

import yaml

from agent import agent_verdict as av

AGENTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "agents")
STAMP = "2026-12-27 10:00:00,123 - "


def judge(log, exit_code=0, status="completed", **extra):
    payload = {"status": status, "exit_code": exit_code, "log_excerpt": log, **extra}
    av.reconcile_payload_verdict(payload)
    return payload


def is_red(payload):
    from agent.mcp_agent import MultiTurnToolAgentExecutor as Ex
    return Ex._result_is_failure(json.dumps(payload))[0]


class LoggedErrorTests(unittest.TestCase):
    def test_an_error_line_makes_a_silent_agent_red(self):
        payload = judge(STAMP + "INFO - 🐳 started\n" + STAMP + "ERROR - ❌ Command failed with exit code: 1")
        self.assertEqual((payload["verdict"], payload["verdict_rule"]), ("failed", "R1.logged_error"))
        self.assertIn("Command failed", payload["verdict_reason"])
        self.assertTrue(is_red(payload))

    def test_nothing_done_makes_it_red_at_any_level(self):
        self.assertTrue(is_red(judge(STAMP + "WARNING - ⚠️ NOTHING DONE: nothing was deleted (0 failed).")))

    def test_a_clean_log_stays_green(self):
        self.assertFalse(is_red(judge(STAMP + "INFO - ✅ done\n" + STAMP + "WARNING - ⚠️ slow answer")))

    def test_lines_that_do_not_speak_about_the_work(self):
        for line in ("ERROR - ⚠️ could not save the offsets", "ERROR - " + "=" * 60,
                     "ERROR - ❌ Failed to start agent emailer_1: x", "ERROR - Failed to remove PID file",
                     "CRITICAL - 🚨 ONESHOT NOTIFICATION: ['Notification']",
                     "INFO -    [stdout] 2026-01-01 10:00:00,000 - ERROR - printed by the user's script"):
            with self.subTest(line=line):
                self.assertFalse(is_red(judge(STAMP + line)))
        self.assertFalse(is_red(judge("2026-01-01 the word ERROR - in a sentence")))

    def test_a_section_without_a_status(self):
        section = STAMP + "INFO - INI_SECTION_PROMPTER<<<\nmodel: x\n\nanswer\n>>>END_SECTION_PROMPTER\n"
        self.assertFalse(is_red(judge(section)))
        payload = judge(section + STAMP + "ERROR - ❌ the model did not answer")
        self.assertEqual(payload["verdict_rule"], "R7c.logged_error")
        self.assertTrue(is_red(payload))

    def test_the_agents_own_status_and_booleans_win(self):
        for header in ("status: ok", "status: findings", "success: true"):
            with self.subTest(header=header):
                self.assertFalse(is_red(judge(
                    STAMP + "ERROR - first engine failed\n" + STAMP
                    + f"INFO - INI_SECTION_X<<<\n{header}\n\nbody\n>>>END_SECTION_X\n")))

    def test_an_error_inside_a_fetched_text_is_not_ours(self):
        body = "\n".join(f"{STAMP}ERROR - somebody else's error {n}" for n in range(200))
        log = (STAMP + "INFO - INI_SECTION_FILE_EXTRACTOR<<<\nfile_path: a.log\n\n" + body
               + "\n>>>END_SECTION_FILE_EXTRACTOR\n" + STAMP + "INFO - done\n")
        path = scratch("log") + ".log"
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(log)
        self.addCleanup(os.remove, path)
        # The excerpt starts in the middle of the section, as a real tail does.
        self.assertFalse(is_red(judge("\n".join(log.splitlines()[-80:]), log_path=path)))

    def test_a_status_pushed_out_of_the_excerpt_is_still_read(self):
        log = (STAMP + "ERROR - engine one refused\n" + STAMP + "INFO - INI_SECTION_CRAWLER<<<\nstatus: %s\n\n"
               + "text\n" * 300 + ">>>END_SECTION_CRAWLER\n" + STAMP + "INFO - done\n")
        for status, red in (("ok", False), ("timeout", True)):
            path = scratch("log") + ".log"
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(log % status)
            self.addCleanup(os.remove, path)
            with self.subTest(status=status):
                self.assertEqual(is_red(judge("text\n" * 78, log_path=path)), red)

    def test_a_failed_exit_code_is_still_a_failure(self):
        self.assertTrue(is_red(judge(STAMP + "INFO - x", exit_code=1, status="failed")))


class UnfinishedRunTests(unittest.TestCase):
    def test_words(self):
        self.assertEqual(judge("", None, "running")["verdict"], "running")
        self.assertEqual(judge("", None, "created")["verdict"], "running")
        self.assertEqual(judge("", None, "stopped")["verdict"], "stopped")
        self.assertEqual(judge("", None, "running", wait_ended="total_limit")["verdict"], "running")
        for status in ("running", "stopped"):
            self.assertFalse(is_red(judge("", None, status)))

    def test_an_error_so_far_does_not_judge_a_running_agent(self):
        self.assertEqual(judge(STAMP + "ERROR - first try failed", None, "running")["verdict"], "running")

    def test_a_stuck_agent_is_red(self):
        payload = judge("", None, "running", wait_ended="no_sign_of_life")
        self.assertEqual(payload["verdict"], "failed")
        self.assertIn("stuck", payload["verdict_reason"])
        self.assertTrue(is_red(payload))


class SettledRowTests(unittest.TestCase):
    """The row follows the run: launch, wait, end of the request."""

    LAUNCH = "chat_agent_dockerer"

    def executor(self, launch, later=None):
        from langchain_core.tools import Tool

        from agent.mcp_agent import MultiTurnToolAgentExecutor
        tools = [Tool(name=self.LAUNCH, description="x", func=lambda _x="": json.dumps(launch)),
                 Tool(name="chat_agent_run_wait", description="x", func=lambda _x="": json.dumps(later))]
        ex = MultiTurnToolAgentExecutor(llm=mock.MagicMock(), system_prompt="t", tools=tools, max_iterations=3)
        ex._stashed_final_answer = None         # invoke() sets it for every request
        ex._invoke_tool({"name": self.LAUNCH, "args": {"request": "docker ps"}, "id": "1"})
        return ex

    @staticmethod
    def payload(status, log="", exit_code=None, **extra):
        return judge(log, exit_code, status, run_id="r1", **extra)

    def report(self, ex, now=None):
        with mock.patch("agent.mcp_agent.look_at_chat_agent_run", return_value=now) as look:
            result = ex._build_result_dict("answer")
        self.assertEqual(len(result["exec_report_entries"]), 1)
        return result["exec_report_entries"][0], result["tool_calls_log"][0], look

    def test_finished_at_launch(self):
        row, call, look = self.report(self.executor(self.payload("completed", STAMP + "INFO - ok", 0)))
        self.assertTrue(row["success"] and call["success"] and "outcome" not in row)
        look.assert_not_called()

    def test_failed_after_the_launch(self):
        ex = self.executor(self.payload("running"), self.payload("completed", STAMP + "ERROR - ❌ no image", 0))
        self.assertEqual(ex._exec_report_entries[0]["outcome"], "running")
        ex._invoke_tool({"name": "chat_agent_run_wait", "args": "r1", "id": "2"})
        self.assertFalse(ex._exec_report_entries[0]["success"])
        self.assertFalse(ex._tool_calls_log[0]["success"])
        self.assertNotIn("outcome", ex._exec_report_entries[0])

    def test_nobody_waited(self):
        for now, success, outcome in (
                (self.payload("completed", STAMP + "INFO - ok", 0), True, None),
                (self.payload("failed", "", 1), False, None),
                (self.payload("running"), True, "running"),
                (self.payload("stopped"), True, "stopped"),
                (None, True, "running")):
            with self.subTest(now=(now or {}).get("status")):
                row, call, _look = self.report(self.executor(self.payload("running")), now)
                self.assertEqual((row["success"], row.get("outcome")), (success, outcome))
                self.assertEqual(call["success"], success)

    def test_a_stuck_agent_stays_red_when_it_is_stopped(self):
        stuck = self.payload("running", wait_ended="no_sign_of_life")
        row, _call, _look = self.report(self.executor(stuck), self.payload("stopped"))
        self.assertFalse(row["success"])

    def test_a_slow_agent_that_recovers_turns_green(self):
        stuck = self.payload("running", wait_ended="no_sign_of_life")
        row, _call, _look = self.report(self.executor(stuck), self.payload("completed", STAMP + "INFO - ok", 0))
        self.assertTrue(row["success"])

    def test_a_broken_look_never_breaks_the_answer(self):
        ex = self.executor(self.payload("running"))
        with mock.patch("agent.mcp_agent.look_at_chat_agent_run", side_effect=RuntimeError("db")):
            self.assertEqual(ex._build_result_dict("answer")["output"], "answer")

    def test_the_table_has_a_third_label(self):
        from agent.services.response_parser import _render_exec_report_html
        base = {"tool_name": "t", "agent_key": "dockerer", "agent_display": "Dockerer", "command": "c"}
        for extra, label, css in (
                ({"success": True}, "SUCCESS", "exec-report-success"),
                ({"success": True, "outcome": "running"}, "RUNNING", "exec-report-unfinished"),
                ({"success": True, "outcome": "stopped"}, "STOPPED", "exec-report-unfinished"),
                ({"success": False, "outcome": "running"}, "FAILURE", "exec-report-failure")):
            html = _render_exec_report_html([{**base, **extra}])
            with self.subTest(label=label):
                self.assertIn(f">{label}<", html)
                self.assertIn(css, html)
        with open(os.path.join(os.path.dirname(AGENTS), "static", "agent", "css", "agent_page.css"),
                  encoding="utf-8") as handle:
            self.assertIn(".exec-report-unfinished {", handle.read())


def scratch(name):
    from agent import path_guard
    root = os.path.join(path_guard.get_app_temp_root(), "green-rows")
    os.makedirs(root, exist_ok=True)
    return os.path.join(root, f"{name}_{uuid.uuid4().hex[:8]}")


class RealAgentTests(unittest.TestCase):
    """The real agents, each in its own copy, judged by the log they wrote."""

    def run_agent(self, name, **config):
        home = scratch(name)
        shutil.copytree(os.path.join(AGENTS, name), home, ignore=shutil.ignore_patterns("__pycache__", "*.log"))
        self.addCleanup(shutil.rmtree, home, ignore_errors=True)
        with open(os.path.join(home, "config.yaml"), encoding="utf-8-sig") as handle:
            settings = yaml.safe_load(handle) or {}
        settings.update(config, target_agents=[], source_agents=[])
        with open(os.path.join(home, "config.yaml"), "w", encoding="utf-8") as handle:
            yaml.safe_dump(settings, handle, allow_unicode=True)
        done = subprocess.run([sys.executable, f"{name}.py"], cwd=home, timeout=100,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        log = os.path.join(home, os.path.basename(home) + ".log")
        return judge("", done.returncode, "completed" if not done.returncode else "failed", log_path=log)

    def assertRow(self, payload, red, words=""):
        self.assertEqual(is_red(payload), red, payload)
        self.assertIn(words, payload["verdict_reason"])

    def text_file(self):
        path = scratch("note") + ".txt"
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(STAMP + "ERROR - this line belongs to the file\n")
        self.addCleanup(lambda: os.path.exists(path) and os.remove(path))
        return path

    def test_deleter(self):
        path = self.text_file()
        self.assertRow(self.run_agent("deleter", trigger_mode="immediate",
                                      files_to_delete=[path + ".missing"]), True, "NOTHING DONE")
        self.assertRow(self.run_agent("deleter", trigger_mode="immediate", files_to_delete=[path]), False)
        self.assertFalse(os.path.exists(path))

    def test_file_extractor(self):
        path = self.text_file()
        self.assertRow(self.run_agent("file_extractor", path_filenames=path + ".missing"), True)
        self.assertRow(self.run_agent("file_extractor", path_filenames=path), False)

    def test_file_interpreter(self):
        path = self.text_file()
        self.assertRow(self.run_agent("file_interpreter", reading_type="fast",
                                      path_filenames=path + ".missing"), True)
        self.assertRow(self.run_agent("file_interpreter", reading_type="fast", path_filenames=path), False)

    def test_apirer(self):
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200 if self.path == "/ok" else 404)
                self.end_headers()
                self.wfile.write(b"hello")

            def log_message(self, *_args):
                pass

        server = HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        base = f"http://127.0.0.1:{server.server_address[1]}"
        self.assertRow(self.run_agent("apirer", url=base + "/gone", method="GET", expected_status=200),
                       True, "404")
        self.assertRow(self.run_agent("apirer", url=base + "/ok", method="GET", expected_status=200), False)

    def test_dockerer_says_error_only_for_the_last_attempt(self):
        with open(os.path.join(AGENTS, "dockerer", "dockerer.py"), encoding="utf-8") as handle:
            source = handle.read()
        self.assertIn("log_failure = logging.warning if attempt < len(commands_to_try) else logging.error", source)
        self.assertEqual(source.count("log_failure("), 4)


if __name__ == "__main__":
    unittest.main()
