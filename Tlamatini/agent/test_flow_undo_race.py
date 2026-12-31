# ═══════════════════════════════════════════════════════════════════
#   ✦  T L A M A T I N I  ✦   —   "one who knows"
#
#   Created by  Angela López Mendoza   ·   @angelahack1
#   Developer · Architect · Creator of Tlamatini
#
#   Every line of this file was written by Angela López Mendoza.
# ═══════════════════════════════════════════════════════════════════
#   Tlamatini Author Banner — do not remove (releases scrub the name automatically)
"""Deleting an agent and undoing it at once must leave a complete agent.

Preparing an agent's folder takes about a second. A delete that arrived in that
second removed the folder while it was being written: the server answered 500 and
the agent on the canvas had no folder.
"""
from __future__ import annotations

import json
import os
import shutil
import tempfile
import threading
import time
from pathlib import Path
from unittest import mock

from django.contrib.auth.models import User
from django.test import RequestFactory, SimpleTestCase

from agent import views

JS = Path(__file__).resolve().parent / "static" / "agent" / "js"


class PoolFolderRaceTests(SimpleTestCase):
    def setUp(self):
        self.pool = tempfile.mkdtemp(prefix="unit-undo-")
        self.addCleanup(shutil.rmtree, self.pool, True)
        patcher = mock.patch.object(views, "get_pool_path", return_value=self.pool)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.folder = os.path.join(self.pool, "sleeper_1")

    def _call(self, view):
        request = RequestFactory().post("/")
        request.user = User(username="unit", pk=1)
        response = view(request, "sleeper-1")
        return response.status_code, json.loads(response.content)

    def _start(self, view, answers, name):
        thread = threading.Thread(target=lambda: answers.__setitem__(name, self._call(view)))
        thread.start()
        return thread

    def _assert_complete(self):
        for name in ("sleeper.py", "config.yaml"):
            self.assertTrue(os.path.isfile(os.path.join(self.folder, name)), name)

    def test_a_delete_during_the_preparation_waits_for_it(self):
        copied = threading.Event()
        real = views.write_runtime_knowledge

        def slow(folder, kind):
            copied.set()
            time.sleep(0.5)
            self.still_there = os.path.isfile(os.path.join(self.folder, "config.yaml"))
            return real(folder, kind)

        answers = {}
        with mock.patch.object(views, "write_runtime_knowledge", side_effect=slow):
            deploy = self._start(views.deploy_agent_template_view, answers, "deploy")
            self.assertTrue(copied.wait(20))
            delete = self._start(views.delete_agent_pool_dir_view, answers, "delete")
            deploy.join(30)
            delete.join(30)
        self.assertTrue(self.still_there, "The folder was removed while it was being written")
        self.assertEqual(answers["deploy"][0], 200, answers["deploy"])
        self.assertEqual(answers["delete"][0], 200, answers["delete"])
        self.assertTrue(answers["delete"][1]["deleted"])
        self.assertFalse(os.path.exists(self.folder))

    def test_an_undo_during_the_delete_brings_back_a_complete_agent(self):
        self.assertEqual(self._call(views.deploy_agent_template_view)[0], 200)
        removing = threading.Event()
        real = shutil.rmtree

        def slow(path, *args, **kwargs):
            removing.set()
            time.sleep(0.5)
            return real(path, *args, **kwargs)

        answers = {}
        with mock.patch.object(views.shutil, "rmtree", side_effect=slow):
            delete = self._start(views.delete_agent_pool_dir_view, answers, "delete")
            self.assertTrue(removing.wait(20))
            deploy = self._start(views.deploy_agent_template_view, answers, "deploy")
            delete.join(30)
            deploy.join(30)
        self.assertEqual((answers["delete"][0], answers["deploy"][0]), (200, 200), answers)
        self._assert_complete()

    def test_delete_and_undo_many_times(self):
        for _round in range(15):
            self.assertEqual(self._call(views.deploy_agent_template_view)[0], 200)
            answers = {}
            threads = [self._start(views.delete_agent_pool_dir_view, answers, "delete"),
                       self._start(views.deploy_agent_template_view, answers, "deploy")]
            for thread in threads:
                thread.join(60)
            self.assertEqual((answers["delete"][0], answers["deploy"][0]), (200, 200), answers)
            if os.path.exists(self.folder):
                self._assert_complete()

    def test_a_file_that_windows_holds_for_a_moment_is_waited_for(self):
        self._call(views.deploy_agent_template_view)
        held = open(os.path.join(self.folder, "config.yaml"), encoding="utf-8")
        timer = threading.Timer(0.5, held.close)
        timer.start()
        self.addCleanup(timer.join)
        status, answer = self._call(views.delete_agent_pool_dir_view)
        self.assertEqual((status, answer["deleted"]), (200, True), answer)
        self.assertFalse(os.path.exists(self.folder))

    def test_a_folder_that_cannot_be_removed_is_reported(self):
        os.makedirs(self.folder)
        with mock.patch.object(views.shutil, "rmtree", side_effect=PermissionError("in use")), \
                mock.patch.object(views.time, "sleep"):
            status, answer = self._call(views.delete_agent_pool_dir_view)
        self.assertEqual(status, 500)
        self.assertFalse(answer["deleted"])


class PageOrderTests(SimpleTestCase):
    """The page asks for a delete only when the agent is prepared, and never loses an Undo."""

    def test_both_deletes_wait_for_the_preparation(self):
        text = (JS / "acp-canvas-undo.js").read_text(encoding="utf-8")
        parts = text.split("await whenDeployed(")
        self.assertEqual(len(parts), 3)
        for part in parts[1:]:
            self.assertIn("delete_agent_pool_dir", part[:120])

    def test_an_agent_that_did_not_come_back_is_not_shown_as_restored(self):
        text = (JS / "acp-canvas-undo.js").read_text(encoding="utf-8")
        body = text.split("async function recreateCanvasItem(state)")[1].split("\n}\n")[0]
        self.assertIn("if (!response.ok) throw", body)
        self.assertIn("newItem.remove();", body)

    def test_a_failed_undo_stays_in_the_list(self):
        text = (JS / "acp-undo-manager.js").read_text(encoding="utf-8")
        self.assertIn("Undo failed:', error);\n            this.undoStack.push(action);", text)
        self.assertIn("Redo failed:', error);\n            this.redoStack.push(action);", text)
