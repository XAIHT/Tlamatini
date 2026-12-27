# Tlamatini Author Banner — Created by Angela López Mendoza · @angelahack1
"""Replay stocked requests through chat, the planner and the actual fitted tool loop.

Only the model reply is scripted. Storage, UI effects, external services and
user privileges are isolated. Never execute a generated tool call in this test.
"""
import asyncio
from contextlib import ExitStack, redirect_stdout
import io
import json
import os
from pathlib import Path
import re
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from langchain_core.messages import AIMessage

from agent import mcp_agent as runtime, path_guard, terminal_guard, user_creation_wizard as wizard
from agent.cancellation import current_run_epoch
from agent.consumers import AgentConsumer
from agent.context_fitter import Window
from agent.global_state import global_state
from agent.prompt_catalog_v2 import REVISIONS
from agent.rag import factory, interface
from agent.rag.chains import unified

# Independent of the classifier. A wording change must not silently alter pacing or tools.
_ONE_SHOT = {2, 3, 4, 5, 6, 7, 8, 9, 10, 14, 15, 16, 17, 18, 20, 21, 22, 23, 24, 25, 27, 28, 29, 82, 131}
_GUIDED = {1, 69, 70, 83, 84, 97, 98, 99, 100, 101, 102, 103, 104, 105, 106, 108, 109, 114, 129}
_ACPX = {33, 34, 35, 36, 37, 38, 39, 40, 71, 72, 103}
_ALL = set(range(1, 140)) - {90, 91, 92, 93, 121, 122}


class OfflineModel:
    model = 'catalog-test'

    def bind_tools(self, tools):
        return self


async def _receive(consumer, request):
    queued = []
    create = asyncio.create_task

    def schedule(coro):
        task = create(coro)
        queued.append(task)
        return task

    with patch('agent.consumers.asyncio.create_task', side_effect=schedule):
        await consumer.receive(json.dumps(request, ensure_ascii=False))
    await asyncio.gather(*queued)


def verify_dispatch(case):
    rows, requests = case.catalog_requests()
    case.assertEqual({row['idPrompt'] for row in rows}, _ALL)
    case.assertEqual(len(rows), len(_ALL))
    previous = global_state.get_state('rag_chain_ready')
    case.addCleanup(global_state.set_state, 'rag_chain_ready', previous)
    results = []
    events = []
    builtins = runtime.get_mcp_tools(ignore_gates=True)
    names = {tool.name for tool in builtins}
    case.assertIn('window_present', names)
    case.assertIn('chat_agent_summarize_text', names)
    case.assertTrue(set(runtime.ACPX_TOOL_NAMES) & names)
    # Cards added after the frozen catalog carry their title in their own first line.
    titles = {row['idPrompt']: row['promptContent'].splitlines()[0].strip('* ') for row in rows}
    titles.update({rev.seed_id: rev.title for rev in REVISIONS.values()})
    llm = OfflineModel()
    plans = []
    invoke = runtime.MultiTurnToolAgentExecutor.invoke

    def observe_plan(executor, payload):
        plans.append(bool(payload.get('global_execution_plan') and payload.get('planner_summary')))
        return invoke(executor, payload)

    def step(executor, model, messages, **kwargs):
        events.append({
            'uid': executor._run_user_id,
            'epoch': executor._run_epoch,
            'text': executor._request_input_text,
            'report': executor._exec_report_enabled,
            'guided': runtime._STEP_BY_STEP_SYSTEM_GUIDANCE.strip() in executor.system_prompt,
            'acpx': bool(set(executor.tool_map) & set(runtime.ACPX_TOOL_NAMES)),
            'names': set(executor.tool_map),
            'tutorial': executor._tutorial_mode.user_runs,
            'notice': executor._completion_notification_due,
        })
        return AIMessage(content='CATALOG_DISPATCH_OK')

    # Keep the real cost of every schema, without serializing the same static
    # schema once per card. A name missing from the fixture is a test failure.
    costs = {t.name: runtime._estimate_tool_schema_tokens(t) for t in builtins}
    tool_word = re.compile(r'\b(?:chat_agent_\w+|acp_\w+|window_present|invoke_skill|list_skills|list_acp_agents)\b')
    forbidden = re.compile(
        r"\b(?:(?:do\s+not|don['’]?t|never|not)\s+use|(?:no|nunca|jam[aá]s)\s+(?:uses|utilices)|sin\s+usar)"
        r"\b[^.;\n]*", re.I)
    with ExitStack() as stack:
        stack.enter_context(patch.object(runtime, '_estimate_tool_schema_tokens', new=lambda t: costs[t.name]))
        stack.enter_context(patch.object(runtime, 'resolve_window', return_value=Window(262144, 'test', False, 4, 2048)))
        stack.enter_context(patch.object(runtime, '_context_ceiling_tokens', return_value=(262144, 'test')))
        stack.enter_context(patch.object(runtime, 'compact_mode_setting', return_value='never'))
        stack.enter_context(patch.object(runtime._compact_mode, 'is_active', return_value=False))
        stack.enter_context(patch.object(runtime._compact_mode, 'note_capacity'))
        stack.enter_context(patch.object(runtime._compact_mode, 'note_self_modify'))
        stack.enter_context(patch.object(runtime._compact_mode, 'self_modify_available', return_value=False))
        stack.enter_context(patch.object(runtime.CapabilityAwareToolAgentExecutor, '_refresh_toggle_tool_surface', return_value=False))
        stack.enter_context(patch.object(runtime.CapabilityAwareToolAgentExecutor, '_refresh_external_mcp_tool_surface'))
        stack.enter_context(patch.object(runtime.MultiTurnToolAgentExecutor, 'invoke', new=observe_plan))
        stack.enter_context(patch.object(runtime.MultiTurnToolAgentExecutor, '_model_step', new=step))
        actions = stack.enter_context(patch.object(runtime.MultiTurnToolAgentExecutor, '_invoke_tool',
                     side_effect=AssertionError('Model tools must not run')))
        stack.enter_context(patch.object(unified.DBChatHistoryLoader, 'load', return_value=[]))
        stack.enter_context(patch.object(factory, 'get_mcp_tools', return_value=builtins))
        stack.enter_context(patch.object(factory, '_system_context_enabled', return_value=False))
        stack.enter_context(patch.object(factory, '_files_context_enabled', return_value=False))
        intent = stack.enter_context(patch.object(interface, '_get_classifier_llm', side_effect=AssertionError('Unexpected intent inference')))
        stack.enter_context(patch.object(path_guard, '_ALLOWED_DIRS', ['C:/CatalogSandbox']))
        stack.enter_context(patch.object(wizard, '_authorized_user', return_value=True))
        console = stack.enter_context(patch.object(wizard, '_launch_console', side_effect=AssertionError('Missing username')))
        stack.enter_context(patch.object(wizard, '_pending', {}))
        stack.enter_context(patch.object(wizard, '_sessions', {}))
        stack.enter_context(patch.object(terminal_guard, '_MODES', {}))
        stack.enter_context(patch('agent.host_voice.answer_finished'))
        delivered = stack.enter_context(patch('agent.consumers.process_llm_response', new_callable=AsyncMock))
        stack.enter_context(patch('agent.consumers.AgentConsumer._tier2_orphan_sweep', new_callable=AsyncMock))
        stack.enter_context(patch('agent.consumers.AgentConsumer._schedule_context_gauge_refresh'))
        stack.enter_context(patch('agent.consumers.AgentConsumer._restore_connection_gauge_sink'))
        runner = runtime.CapabilityAwareToolAgentExecutor(llm, 'Offline dispatch verification', builtins, 3)
        with patch.object(unified, 'create_unified_agent', return_value=runner):
            chain = factory._wrap_chain_with_context_prefetch(
                unified.UnifiedAgentChain(llm, 'Offline dispatch verification', {}), 'catalog')

        for row, original in zip(rows, requests):
            key = row['idPrompt']
            uid = 902000 + key
            flags = dict(original)
            text = flags.pop('input')
            expected = {
                'multi_turn_enabled': key not in _ONE_SHOT, 'exec_report_enabled': key not in _ONE_SHOT,
                'step_by_step_enabled': key in _GUIDED, 'acpx_enabled': key in _ACPX,
            }
            record = {'id': key, 'title': titles[key], 'flags': flags, 'passed': False}
            results.append(record)
            with case.subTest(prompt=key):
                case.assertEqual(flags, expected)
                case.assertEqual(text, row['promptContent'])
                consumer = AgentConsumer()
                consumer.scope = {'user': SimpleNamespace(
                    id=uid, pk=uid, username=f'catalog-test-{key}', is_authenticated=True)}
                consumer.channel_layer = SimpleNamespace(group_send=AsyncMock())
                consumer.room_group_name = f'catalog-{uid}'
                consumer._say = str
                consumer.save_message = AsyncMock(return_value=101)
                consumer.load_recent_chat_history = AsyncMock(return_value=[])
                consumer.rag_chain = None if key in (1, 8) else chain
                consumer.setup_rag_chain = AsyncMock()
                global_state.set_state('rag_chain_ready', consumer.rag_chain is not None)
                events.clear()
                plans.clear()
                delivered.reset_mock()
                runner.last_fit = None
                log = io.StringIO()
                with redirect_stdout(log):
                    asyncio.run(_receive(consumer, {'message': text, **flags}))
                consumer.save_message.assert_awaited_once()
                consumer.setup_rag_chain.assert_not_called()
                case.assertEqual(delivered.await_count, 1, log.getvalue()[-500:])
                output = delivered.await_args.args[0]
                meta = delivered.await_args.kwargs
                if key in (1, 8):
                    case.assertFalse(events)
                    case.assertFalse(plans)
                    case.assertFalse(global_state.get_state('rag_chain_ready'))
                    case.assertIn(wizard._ASK_NAME if key == 1 else 'CatalogSandbox', output)
                    record['route'] = 'wizard' if key == 1 else 'directory'
                else:
                    case.assertIn('CATALOG_DISPATCH_OK', output, log.getvalue()[-500:])
                    case.assertIsNotNone(runner.last_fit, log.getvalue()[-500:])
                    case.assertTrue(events)
                    case.assertEqual(plans, [key not in _ONE_SHOT], log.getvalue()[-450:])
                    record['planned'] = plans[0]
                    event = events[0]
                    case.assertEqual(event['uid'], uid)
                    case.assertEqual(event['epoch'], current_run_epoch(uid))
                    case.assertIsNotNone(event['epoch'])
                    case.assertEqual(event['text'], text)
                    case.assertEqual(event['guided'], key in _GUIDED)
                    case.assertEqual(event['report'], key not in _ONE_SHOT)
                    case.assertEqual(event['acpx'], key in _ACPX)
                    case.assertEqual(bool(meta['multi_turn_used']), key not in _ONE_SHOT)
                    case.assertEqual(bool(meta['exec_report_enabled']), key not in _ONE_SHOT)
                    # A prohibition must name a real tool, but that tool must
                    # not force a capability onto the request (notably acp_spawn).
                    case.assertFalse(set(tool_word.findall(text)) - names)
                    referenced = set(tool_word.findall(forbidden.sub(' ', text)))
                    record.update(route='executor', tool_count=len(event['names']), calls=len(events),
                                  tutorial=event['tutorial'], notice=event['notice'],
                                  missing=sorted(referenced - event['names']))
                    case.assertFalse(record['missing'], record['missing'])
                    case.assertFalse(event['notice'], 'No stock draft authorizes a completion message')
                    if key in _GUIDED:
                        case.assertFalse(event['tutorial'], 'Pacing must not transfer terminal ownership')
                record['passed'] = True
            print(f"#{key:03d} {record.get('route', 'check')} {'PASS' if record['passed'] else 'FAIL'}")
        actions.assert_not_called()
        intent.assert_not_called()
        console.assert_not_called()
    if path := os.environ.get('CATALOG_ROUTE_REPORT'):
        Path(path).write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding='utf-8')
