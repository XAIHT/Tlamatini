# Tlamatini Author Banner — Created by Angela López Mendoza · @angelahack1
"""Verify the route for each seeded English catalog card in its browser modes.

Run from a verified visible PowerShell console. No catalog action is executed:
the chain is a recording mock, while catalog migrations, browser classification
and the real request-admission path are exercised together.
"""
import contextlib
import io
import json
from pathlib import Path
import shutil
import subprocess
from unittest.mock import Mock, patch

from django.test import TestCase

from agent.models import Prompt
from agent.rag import interface


class CatalogAdmissionTests(TestCase):
    def test_catalog_dispatch(self):
        from agent.catalog_dispatch_check import verify_dispatch
        verify_dispatch(self)

    def catalog_requests(self):
        rows = list(Prompt.objects.filter(hidden=False).order_by('idPrompt').values(
            'idPrompt', 'promptContent'))
        self.assertTrue(rows)
        node = shutil.which('node')
        self.assertIsNotNone(node, 'Node.js is required to verify the real catalog JavaScript')
        script = Path(__file__).parent / 'static/agent/js/tools_dialog.js'
        result = subprocess.run(
            [node, '-e', r"""
const fs = require('fs');
const vm = require('vm');
const source = fs.readFileSync(process.argv[1], 'utf8');
const start = source.indexOf('function classifyPromptModes(');
const end = source.indexOf('// ═', source.indexOf('function applyPromptModesToToggles('));
if (start < 0 || end < 0) throw Error('Catalog classifier/toggle functions missing');
const boxes = {};
const sandbox = {document: {getElementById: id => boxes[id]}, Event: class {}};
vm.createContext(sandbox);
vm.runInContext(source.slice(start, end), sandbox);
const rows = JSON.parse(fs.readFileSync(0, 'utf8'));
process.stdout.write(JSON.stringify(rows.map(row => {
    for (const id of ['multi-turn-enabled', 'acpx-enabled', 'exec-report-enabled', 'step-by-step-enabled']) {
        boxes[id] = {checked: false, dispatchEvent() {}};
    }
    const modes = sandbox.classifyPromptModes(row.promptContent);
    sandbox.applyPromptModesToToggles(modes);
    return {input: row.promptContent,
        multi_turn_enabled: boxes['multi-turn-enabled'].checked,
        acpx_enabled: boxes['acpx-enabled'].checked,
        exec_report_enabled: boxes['exec-report-enabled'].checked,
        step_by_step_enabled: boxes['step-by-step-enabled'].checked};
})));
""", str(script)],
            input=json.dumps(rows, ensure_ascii=False), text=True, encoding='utf-8',
            capture_output=True, check=True, timeout=30,
        )
        requests = json.loads(result.stdout)
        self.assertEqual(len(requests), len(rows))
        return rows, requests

    def test_every_catalog_card_reaches_its_handler_with_actual_browser_modes(self):
        rows, requests = self.catalog_requests()
        accepted = 0
        for row, request in zip(rows, requests):
            with self.subTest(prompt=row['idPrompt']):
                if row['idPrompt'] == 1:
                    # The exact account wizard bypasses the model. With no signed-in
                    # session the real handler must refuse before launching a console.
                    chain = Mock()
                    self.assertTrue(request['step_by_step_enabled'])
                    answer = interface.ask_rag(chain, request)
                    self.assertIn('without an active signed-in user', answer)
                    chain.invoke.assert_not_called()
                    accepted += 1
                    continue
                if row['idPrompt'] == 8:
                    # A directory-scope inventory is deliberately answered from
                    # the active guard without consulting a probabilistic chain.
                    answer = interface.ask_rag(Mock(), request)
                    self.assertIn('Available directories', answer)
                    accepted += 1
                    continue
                chain = Mock()
                chain.invoke.return_value = 'CATALOG_REACHED_CHAIN'
                # Model-dependent intent classification must not decide whether
                # a built-in, unambiguous sample is accepted. Simulate an outage.
                with patch.object(interface, '_indirect_file_access_prompt', return_value=True), \
                     patch.object(interface, '_acces_aimed_prompt', return_value=True), \
                     contextlib.redirect_stdout(io.StringIO()):
                    answer = interface.ask_rag(chain, request)
                self.assertEqual(answer, 'CATALOG_REACHED_CHAIN', row['promptContent'][:160])
                chain.invoke.assert_called_once()
                payload = chain.invoke.call_args.args[0]
                self.assertEqual(payload['input'], row['promptContent'])
                for key in ('multi_turn_enabled', 'acpx_enabled', 'step_by_step_enabled'):
                    self.assertEqual(payload[key], request[key])
                if row['idPrompt'] in (2, 3, 4, 5, 6, 7, 8, 20, 21, 22):
                    self.assertFalse(request['step_by_step_enabled'],
                                     'The common instance contract must not enable guided mode')
                if row['idPrompt'] in (1, 69, 70, 83, 84, 97, 104, 108, 121, 129):
                    self.assertTrue(request['step_by_step_enabled'])
                if 'Torrenter' in row['promptContent']:
                    self.assertFalse(request['multi_turn_enabled'])
                    self.assertFalse(request['exec_report_enabled'])
                accepted += 1
        print(f'Catalog admission: {accepted}/{len(rows)} cards followed the expected route.')

    def test_every_catalog_card_can_be_loaded_by_its_stable_number(self):
        from django.test import RequestFactory
        from agent.views import load_prompt_view
        for row in Prompt.objects.filter(hidden=False):
            with self.subTest(prompt=row.pk):
                response = load_prompt_view(RequestFactory().get('/'), f'prompt-{row.pk}')
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.content.decode(), row.promptContent)
