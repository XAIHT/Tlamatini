"""A long wait for an agent must never look like a hang.

On 2026-12-31 Image-Interpreter checked ten pages for 23 minutes. Tlamatini waited for
it correctly, but the log and the chat stayed silent, and Angela read it as a hang. Now
she says every 30 seconds what she is waiting for, in both places.
"""
import inspect
import json
import os
import tempfile
from datetime import timedelta
from types import SimpleNamespace
from unittest import mock

from django.test import SimpleTestCase
from django.utils import timezone

from . import run_liveness, self_healing, tools

_HERE = os.path.dirname(os.path.abspath(__file__))
_IMAGE = SimpleNamespace(display_name="Image-Interpreter")


class _Case(SimpleTestCase):
    def setUp(self):
        handle, self.log = tempfile.mkstemp(suffix=".log")
        os.close(handle)
        self.addCleanup(os.remove, self.log)
        self.run = SimpleNamespace(
            runId="progress-test", status="running", logPath=self.log, pid=None,
            templateAgentDir="image_interpreter", startedAt=timezone.now() - timedelta(minutes=7, seconds=5))
        self.addCleanup(run_liveness.forget, self.run)

    def write(self, text):
        with open(self.log, "w", encoding="utf-8") as handle:
            handle.write(text)


class ProgressFromTheLogTests(_Case):
    def assertProgress(self, text, expected):
        self.write(text)
        self.assertEqual(tools._run_progress(self.run), expected)

    def test_the_agents_own_counts(self):
        for line, expected in (
            ("--- Processing image 9/10: C:/a/p9.png", "image 9 of 10"),
            ("Processing link 2/5: https://example.com", "link 2 of 5"),
            ("[depth=1/2] Processing link 3/5: https://example.com", "link 3 of 5"),
            ("--- [4/6] Processing: C:/a/b.txt", "file 4 of 6"),
            ("Fetching result 1/3: https://example.com", "result 1 of 3"),
            ("Chunk 2/8 OK (900 chars response)", "part 2 of 8"),
            ("\u25b6\ufe0f Step 2/4: read usage", "step 2 of 4"),
        ):
            with self.subTest(line=line):
                self.assertProgress("2026-12-31 INFO - " + line + "\n", expected)

    def test_the_last_count_wins(self):
        self.assertProgress("--- Processing image 1/10: a\n--- Processing image 2/10: b\n", "image 2 of 10")

    def test_other_fractions_are_not_progress(self):
        self.assertProgress("Triggered 1/2 agents\nAttempt 1/3\n--- Processing image 1/1: a\n"
                            "   Applied 2/3 mappings to x\n", "")

    def test_text_inside_a_result_is_not_progress(self):
        body = "INI_SECTION_CRAWLER<<<\nurl: x\n\nProcessing link 7/9: fake\n>>>END_SECTION_CRAWLER\n"
        self.assertProgress("Processing link 1/3: real\n" + body, "link 1 of 3")

    def test_a_tail_that_begins_inside_a_result(self):
        self.assertProgress("Processing link 7/9: fake\n>>>END_SECTION_CRAWLER\n", "")

    def test_a_missing_log_is_not_an_error(self):
        self.run.logPath = self.log + ".gone"
        self.assertEqual(tools._run_progress(self.run), "")


class NoteTests(_Case):
    def note(self, quiet=0.0, hang=180):
        with mock.patch.object(run_liveness.RunWatch, "quiet_seconds", new=quiet), \
             mock.patch.object(tools, "_run_wait_limits", return_value=(hang, 1800)):
            return tools._run_wait_note(self.run, _IMAGE, 30)

    def test_it_says_who_how_far_and_how_long(self):
        self.write("--- Processing image 8/10: a\n")
        self.assertEqual(self.note(), "Image-Interpreter is still working: image 8 of 10, 7 minutes so far.")

    def test_without_a_count(self):
        self.assertEqual(self.note(), "Image-Interpreter is still working, 7 minutes so far.")

    def test_a_silent_agent_is_not_called_working(self):
        self.assertEqual(self.note(quiet=90), "Image-Interpreter has been quiet for 1 minute. I'm still waiting for it.")

    def test_silence_that_is_the_job_is_not_mentioned(self):
        self.assertEqual(self.note(quiet=900, hang=0), "Image-Interpreter is still working, 7 minutes so far.")


class WaitTests(_Case):
    def setUp(self):
        super().setUp()
        self.run.startedAt = timezone.now()

    def wait(self, polls, note=None):
        """Run the real wait on a clock that moves only when it sleeps."""
        clock = [1000.0]
        shown, looks = [], [0]

        def reconcile(run):
            looks[0] += 1
            if looks[0] > polls:
                run.status = "completed"
            return run

        def sleep(seconds):
            clock[0] += seconds

        call = getattr(tools.chat_agent_run_wait, "func", tools.chat_agent_run_wait)
        with mock.patch.object(tools, "get_chat_agent_run", return_value=self.run), \
             mock.patch.object(tools, "reconcile_chat_agent_run", side_effect=reconcile), \
             mock.patch.object(tools, "_run_wait_blocker", return_value=""), \
             mock.patch.object(tools, "serialize_chat_agent_run", side_effect=lambda r, **_k: {"status": r.status}), \
             mock.patch.object(tools, "_show_run_wait", side_effect=shown.append), \
             mock.patch.object(tools, "_run_wait_note", side_effect=note or (lambda *_a: "NOTE")), \
             mock.patch("time.monotonic", side_effect=lambda: clock[0]), \
             mock.patch("time.sleep", side_effect=sleep), \
             mock.patch.object(tools.logger, "info") as info:
            payload = json.loads(call(self.run.runId, poll_interval_seconds=5))
        logged = [c.args[1] for c in info.call_args_list if c.args[0] == "[RUN-WAIT] %s"]
        return payload, shown, logged

    def test_a_short_wait_says_nothing(self):
        payload, shown, logged = self.wait(polls=5)
        self.assertEqual((payload["status"], shown, logged), ("completed", [], []))

    def test_a_long_wait_says_it_every_30_seconds_and_then_clears_the_line(self):
        _payload, shown, logged = self.wait(polls=20)  # 100 s
        self.assertEqual(logged, ["NOTE"] * 3)
        self.assertEqual(shown, ["NOTE"] * 3 + [""])

    def test_an_agent_that_already_works_for_a_while_is_named_at_once(self):
        self.run.startedAt = timezone.now() - timedelta(seconds=90)
        _payload, shown, _logged = self.wait(polls=3)  # 15 s
        self.assertEqual(shown, ["NOTE", ""])
        self.run.status = "running"
        _payload, shown, _logged = self.wait(polls=20)  # 100 s: at 0, 30, 60 and 90 s
        self.assertEqual(shown, ["NOTE"] * 4 + [""])

    def test_starting_an_agent_says_it_too(self):
        source = inspect.getsource(tools._launch_wrapped_chat_agent)
        self.assertLess(source.index("_notes.tick(run)"), source.index("wait_briefly_for_initial_state("))
        self.assertLess(source.index("wait_briefly_for_initial_state("), source.index("_notes.clear()"))

    def test_a_broken_note_never_breaks_the_wait(self):
        payload, _shown, _logged = self.wait(polls=20, note=RuntimeError("boom"))
        self.assertEqual(payload["status"], "completed")


class ChannelTests(SimpleTestCase):
    KEY = "progress-channel-test"

    def setUp(self):
        self.chat, self.line = [], []
        self.addCleanup(self_healing.unregister_status_broadcaster, self.KEY)

    def test_the_line_never_becomes_a_chat_message(self):
        self_healing.register_status_broadcaster(self.KEY, self.chat.append, self.line.append)
        self_healing.notify_progress(self.KEY, "working")
        self.assertEqual((self.chat, self.line), ([], ["working"]))

    def test_it_ends_with_the_request(self):
        emit = self.chat.append
        self_healing.register_status_broadcaster(self.KEY, emit, self.line.append)
        self_healing.unregister_status_broadcaster(self.KEY, emit)
        self_healing.notify_progress(self.KEY, "late")
        self_healing.notify_progress(None, "nobody")
        self.assertEqual(self.line, [])

    def test_a_new_request_does_not_keep_the_old_line(self):
        self_healing.register_status_broadcaster(self.KEY, self.chat.append, self.line.append)
        self_healing.register_status_broadcaster(self.KEY, self.chat.append)
        self_healing.notify_progress(self.KEY, "working")
        self.assertEqual(self.line, [])

    def test_a_broken_page_never_breaks_the_wait(self):
        def boom(_text):
            raise RuntimeError("closed")
        self_healing.register_status_broadcaster(self.KEY, self.chat.append, boom)
        self_healing.notify_progress(self.KEY, "working")

    def test_the_server_and_the_page_use_the_same_names(self):
        def read(*parts):
            with open(os.path.join(_HERE, *parts), encoding="utf-8") as handle:
                return handle.read()
        consumer = read("consumers.py")
        self.assertIn("{'type': 'agent_progress', 'text': text}", consumer)
        self.assertIn("async def agent_progress(self, event)", consumer)
        self.assertIn("data.type === 'agent-progress'", read("static", "agent", "js", "agent_page_chat.js"))
