# Tlamatini Author Banner — Created by Angela López Mendoza · @angelahack1
"""Regression tests for stock chat cards that can take shortcuts before inference."""
import asyncio
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import re
import tempfile
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from django.test import TestCase
from langchain_core.documents import Document

from agent import path_guard
from agent.consumers import AgentConsumer
from agent.global_state import global_state
from agent.models import Prompt
from agent.rag import factory, interface
from agent.rag.chains.history_aware import OptimizedHistoryAwareRAGChain, _is_list_files_query
from agent.rag.chains.unified import UnifiedAgentRAGChain, _should_include_file_manifest


def card(number):
    return Prompt.objects.get(pk=number).promptContent


class NativeCatalogTests(TestCase):
    def setUp(self):
        self.addCleanup(global_state.set_state, 'rag_chain_ready', global_state.get_state('rag_chain_ready'))

    def test_directory_inventory_before_model_ready(self):
        consumer = AgentConsumer()
        consumer.scope = {'user': SimpleNamespace(
            id=981006, pk=981006, username='inventory-test', is_authenticated=True)}
        consumer.room_group_name = 'inventory'
        consumer.channel_layer = SimpleNamespace(group_send=AsyncMock())
        consumer._say = str
        consumer.rag_chain = None
        consumer.save_message = AsyncMock(return_value=101)
        consumer.setup_rag_chain = AsyncMock()
        consumer.get_or_create_bot_user = AsyncMock(return_value=(object(), False))
        global_state.set_state('rag_chain_ready', False)
        stock = card(8)

        async def receive(text):
            tasks = []
            create = asyncio.create_task

            def enqueue(coro):
                task = create(coro)
                tasks.append(task)
                return task

            with patch('agent.consumers.asyncio.create_task', side_effect=enqueue):
                await consumer.receive(json.dumps({'message': text}))
            await asyncio.gather(*tasks)

        with (
            patch.object(path_guard, '_ALLOWED_DIRS', ['C:/Inventory & Test']),
            patch('agent.services.response_parser.get_or_create_bot_user', new_callable=AsyncMock,
                  return_value=(object(), False)),
            patch('agent.services.response_parser.save_message', new_callable=AsyncMock,
                  return_value=102) as saved,
            patch('agent.consumers.ask_rag', side_effect=AssertionError('No model call')) as model,
        ):
            for text in (stock, 'List all available directories.', 'Lista todos los directorios disponibles.'):
                with self.subTest(request=text):
                    saved.reset_mock()
                    consumer.channel_layer.group_send.reset_mock()
                    asyncio.run(receive(text))
                    consumer.setup_rag_chain.assert_not_called()
                    model.assert_not_called()
                    saved.assert_awaited_once()
                    frame = consumer.channel_layer.group_send.await_args.args[1]
                    self.assertIn('Inventory &amp; Test', frame['message'])
                    self.assertNotIn('END-RESPONSE', frame['message'])
                    self.assertEqual(frame['message_id'], 102)
                    self.assertFalse(global_state.get_state('rag_chain_ready'))
        for message in (stock + ' Read more files.', 'List available directories in C:/Other.'):
            consumer.save_message.reset_mock()
            asyncio.run(receive(message))
            consumer.save_message.assert_not_called()

    def test_loaded_context_beats_a_stray_file_search_in_both_chains(self):
        for kind in (UnifiedAgentRAGChain, OptimizedHistoryAwareRAGChain):
            for text in (card(2), 'List all files in the loaded context.',
                         'Lista todos los archivos del contexto cargado.'):
                with self.subTest(chain=kind.__name__, text=text), patch(
                        'agent.chat_history_loader.DBChatHistoryLoader.load', return_value=[]):
                    chain = object.__new__(kind)
                    chain.retrieval_cfg = {}
                    chain.history_summary_cfg = {}
                    chain.split_docs = [Document(page_content='test', metadata={'source': name})
                                        for name in ('á.txt', 'two.py', 'á.txt')]
                    answer = chain.invoke({'input': text, 'chat_history': [],
                                           'files_context': 'unrelated-disk-result'})['answer']
                    self.assertEqual(answer.count('á.txt'), 1)
                    self.assertIn('two.py', answer)
                    self.assertNotIn('unrelated-disk-result', answer)

    def test_scoped_operations_reach_retrieval_even_after_a_stray_rewrite(self):
        class ReachedRetrieval(Exception):
            pass

        for kind in (UnifiedAgentRAGChain, OptimizedHistoryAwareRAGChain):
            for number in (3, 4, 5, 9, 10, 18, 12):
                with self.subTest(chain=kind.__name__, number=number):
                    chain = object.__new__(kind)
                    chain.retrieval_cfg = {}
                    chain.history_summary_cfg = {}
                    chain.split_docs = [Document(page_content='test', metadata={'source': 'unrelated.py'})]
                    chain.contextualize_chain = Mock()
                    chain.contextualize_chain.invoke.return_value = 'List all files in the provided context.'
                    chain._retrieve = Mock(side_effect=ReachedRetrieval)
                    with patch(kind.__module__ + '.show_rephrased_question'), self.assertRaises(ReachedRetrieval):
                        chain.invoke({'input': card(number), 'chat_history': ['earlier'],
                                      'multi_turn_enabled': number == 12,
                                      'files_context': 'disk result' if number in (3, 4, 5, 12) else ''})
                    chain._retrieve.assert_called_once_with(card(number))

    def test_no_shortcut_to_an_unrelated_manifest(self):
        for key in [9, 10, 18]:
            text = card(key)
            with self.subTest(number=key):
                self.assertFalse(_is_list_files_query(text))
                self.assertFalse(_should_include_file_manifest(text, 'List all files in the context.'))
        for t in ['List all files in the provided context.', 'Show all .py files.', '*.txt',
                  'Lista todos los archivos del contexto cargado.']:
            self.assertTrue(_is_list_files_query(t), t)
        self.assertFalse(_is_list_files_query('Explain this method for copying .java files.'))

    def test_context_only_cards_do_not_contact_file_or_system_services(self):
        with (
            patch.object(factory, '_system_context_enabled', return_value=True),
            patch.object(factory, '_files_context_enabled', return_value=True),
            patch.object(factory, 'get_system_context_sync', side_effect=lambda p: p) as system,
            patch.object(factory, 'get_files_context_sync', side_effect=lambda p: p) as files,
        ):
            for number in (2, 3, 4, 5):
                payload = {'input': card(number)}
                self.assertEqual(factory._apply_context_prefetch(payload, 'test'), payload)
            system.assert_not_called()
            files.assert_not_called()
            factory._apply_context_prefetch({'input': card(10)}, 'test')
            files.assert_called_once()

    def test_remote_url_is_not_a_local_path_or_a_pass_for_other_operands(self):
        with (
            patch.object(path_guard, '_ALLOWED_DIRS', []),
            patch.object(interface, '_acces_aimed_prompt', side_effect=AssertionError('unexpected inference')),
        ):
            web = 'Show https://example.com/a/b/index.html'
            self.assertIsNone(interface._validate_accesses_in_prompt(web))
            for path in ('C:/outside/example.txt', '/outside/file.txt'):
                self.assertEqual(interface._validate_accesses_in_prompt(web + '\n' + path),
                                 path_guard.REJECTION_MESSAGE)

    def test_one_shot_fields_filled_with_local_examples(self):
        # Exercise actual inputs as well as the unfilled cards. The chain is
        # deliberately inert: these requests must never run commands or agents.
        root = Path(__file__).resolve().parents[2] / 'Temp'
        root.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            allowed = Path(tmp) / 'inside'
            allowed.mkdir()
            file = str(allowed / 'sample.py')
            test_cases = {
                5: [file], 9: ['example.txt'], 10: ['*.txt'], 15: ['127.0.0.1'],
                17: [file], 18: [str(allowed), str(allowed / 'copy')],
                20: ['counter', 'Python', 'integer'], 21: ['Calendar'],
                22: [file], 23: [str(allowed / 'photo.png')], 24: [str(allowed / 'mock.png')],
                25: [str(allowed / 'mock.png')], 27: ['Example', 'x=1, y=2, z=3'],
                28: ['Example'], 29: ['Example'], 82: ['local-alias'],
            }
            with (
                patch.object(path_guard, '_ALLOWED_DIRS', [str(allowed.resolve()).lower()]),
                patch.object(interface, '_acces_aimed_prompt', return_value=True),
                patch.object(interface, '_indirect_file_access_prompt', return_value=True),
                redirect_stdout(io.StringIO()),
            ):
                for key, fields in test_cases.items():
                    with self.subTest(number=key):
                        values = iter(fields)
                        text, count = re.subn(r'\[\[.*?\]\]', lambda _: next(values), card(key))
                        self.assertEqual(count, len(fields))
                        chain = Mock()
                        chain.invoke.return_value = 'accepted'
                        self.assertEqual(interface.ask_rag(chain, {'input': text}), 'accepted')
                        self.assertEqual(chain.invoke.call_args.args[0]['input'], text)
                outside = str(Path(tmp) / 'outside.py')
                for key in (5, 17, 18, 22, 23, 24, 25):
                    with self.subTest(outside=key):
                        values = iter([str(allowed), outside] if key == 18 else [outside])
                        denied = re.sub(r'\[\[.*?\]\]', lambda _: next(values), card(key))
                        chain = Mock()
                        with patch.object(interface, '_acces_aimed_prompt', return_value=False) as classify:
                            answer = interface.ask_rag(chain, {'input': denied})
                        self.assertEqual(answer, path_guard.REJECTION_MESSAGE)
                        classify.assert_not_called()
                        chain.invoke.assert_not_called()

    def test_bom_and_plain_utf8_enforce_the_same_configured_limit(self):
        root = Path(__file__).resolve().parents[2] / 'Temp'
        root.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=root) as tmp, patch.object(interface, 'application_path', tmp):
            for encoding in ('utf-8-sig', 'utf-8'):
                for limit, allowed in ((100000, True), (5, False)):
                    with self.subTest(encoding=encoding, limit=limit):
                        (Path(tmp) / 'config.json').write_text(
                            json.dumps({'max_input_tokens': limit}), encoding=encoding)
                        chain = Mock()
                        chain.invoke.return_value = 'reached'
                        answer = interface.ask_rag(chain, {'input': card(99), 'multi_turn_enabled': True})
                        self.assertEqual(answer == 'reached', allowed)
                        self.assertEqual(chain.invoke.call_count, int(allowed))
