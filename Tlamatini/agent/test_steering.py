# Tlamatini Author Banner — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner - do not remove (releases scrub the name automatically)
"""
Steering (Angela López Mendoza, 2026-11-29): type into the chat while a
request runs, to correct what Tlamatini is doing, or just tell her "stop".

These tests pin:
  * the box: a queued message is read once, close never swallows a waiting
    message, Cancel hands back what was queued, the limits hold;
  * "stop" alone works like Cancel, a longer message is a steer;
  * the Multi-Turn loop reads a queued message at its next step, and a
    message that arrives during the final step gets one more step;
  * the consumer queues a prompt for the running request, sends the unread
    ones next as ONE request, gives the words back on Cancel or a full queue,
    and leaves the phone (Remote-Controller) path exactly as it was;
  * the page contract: the box stays open only for a request, Enter steers,
    the Cancel button still asks, the chip strip is counted by the composer
    layout, and the new files travel with the build.
"""
import json
import os
from types import SimpleNamespace

from asgiref.sync import async_to_sync
from django.contrib.auth.models import User
from django.test import SimpleTestCase, TestCase

from agent import steering
from agent.consumers import AgentConsumer
from agent.models import AgentMessage

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(os.path.dirname(_HERE))
_JS = os.path.join(_HERE, 'static', 'agent', 'js')
_TEXT_ORIGIN = '[Input origin: text]'
_VOICE_ORIGIN = '[Input origin: voice (speech-to-text)]'
_NOT_SHOWN = 'NOT been shown'


def _read(path):
    with open(path, 'r', encoding='utf-8') as fh:
        return fh.read()


# --------------------------------------------------------------------------- #
# 1. The box                                                                  #
# --------------------------------------------------------------------------- #

class SteerBoxTests(SimpleTestCase):
    def setUp(self):
        steering.reset_for_tests()

    tearDown = setUp

    def test_a_queued_message_is_read_once_at_a_step(self):
        seen = []
        box = steering.SteerBox(1, on_read=lambda steers, step: seen.append(([s.text for s in steers], step)))
        box.submit('use the blue theme', 'st-1', {'multi_turn_enabled': True})
        self.assertEqual([s.text for s in box.take_for_step(3)], ['use the blue theme'])
        self.assertEqual(seen, [(['use the blue theme'], 3)])
        self.assertEqual(box.take_for_step(4), [])
        self.assertEqual(box.take_unread(), [])

    def test_a_broken_read_notice_never_costs_the_run(self):
        def boom(steers, step):
            raise RuntimeError('the socket is gone')
        box = steering.SteerBox(1, on_read=boom)
        box.submit('hello')
        self.assertEqual(len(box.take_for_step(1)), 1)

    def test_empty_text_a_closed_box_and_a_full_queue_are_refused(self):
        box = steering.SteerBox(1)
        self.assertIsNone(box.submit('   '))
        for number in range(steering.MAX_QUEUED):
            self.assertIsNotNone(box.submit(f'message {number}'))
        self.assertIsNone(box.submit('one too many'))
        box.close()
        self.assertIsNone(box.submit('after close'))

    def test_close_if_empty_never_closes_over_a_waiting_message(self):
        box = steering.SteerBox(1)
        box.submit('wait for me')
        self.assertFalse(box.close_if_empty())
        self.assertFalse(box.closed)
        self.assertEqual([s.text for s in box.take_unread()], ['wait for me'])
        self.assertTrue(box.close_if_empty())
        self.assertTrue(box.closed)

    def test_cancel_returns_what_was_queued_and_closes_the_box(self):
        box = steering.open_box(7)
        box.submit('first')
        box.submit('second')
        dropped = steering.cancel(7)
        self.assertEqual([s.text for s in dropped], ['first', 'second'])
        self.assertTrue(box.cancelled)
        self.assertIsNone(steering.get_box(7))
        self.assertEqual(box.take_for_step(1), [])

    def test_a_message_keeps_only_the_prompt_settings(self):
        steer = steering.SteerBox(1).submit('x', '', {'multi_turn_enabled': True, 'evil': 'rm -rf'})
        self.assertEqual(steer.flags, {'multi_turn_enabled': True})
        self.assertTrue(steer.steer_id)

    def test_the_registry_is_identity_guarded(self):
        first = steering.open_box(5)
        second = steering.open_box(5)          # a leftover box is replaced and closed
        self.assertTrue(first.closed)
        steering.close_box(5, first)            # an old owner cannot close the new box
        self.assertIs(steering.get_box(5), second)
        steering.close_box(5, second)
        self.assertIsNone(steering.get_box(5))
        self.assertIsNone(steering.get_box(None))


class StopWordTests(SimpleTestCase):
    def test_stop_alone_works_like_cancel(self):
        for text in ('stop', 'Stop!', '  STOP.  ', 'cancel', 'Cancel...', 'stop?'):
            self.assertTrue(steering.is_stop_request(text), text)

    def test_a_longer_message_is_a_steer(self):
        for text in ('stop the email part', 'please stop', 'stopping', '', None, 'cancel the second step'):
            self.assertFalse(steering.is_stop_request(text), text)

    def test_the_page_and_the_server_share_one_list(self):
        js = _read(os.path.join(_JS, 'chat_steering.js'))
        for word in steering._STOP_WORDS:
            self.assertIn(f"'{word}'", js, f"the page does not know the stop word {word!r}")


class ModelTextTests(SimpleTestCase):
    def test_one_message(self):
        text = steering.text_for_model([steering.Steer('use Arial', 'a')])
        self.assertIn(_TEXT_ORIGIN, text)
        self.assertIn('use Arial', text)
        self.assertNotIn(_NOT_SHOWN, text)

    def test_several_messages_keep_their_order_and_the_final_note(self):
        text = steering.text_for_model([steering.Steer('one', 'a'), steering.Steer('two', 'b')], final=True)
        self.assertLess(text.index(f'1. {_TEXT_ORIGIN} one'), text.index(f'2. {_TEXT_ORIGIN} two'))
        self.assertIn(_NOT_SHOWN, text)

    def test_each_steer_keeps_its_origin_even_when_reply_mode_differs(self):
        box = steering.SteerBox(1)
        box.submit('same words', 'a', {'voice_input': True, 'voice_mode': False})
        box.submit('same words', 'b', {'voice_input': False, 'voice_mode': True})
        steers = box.take_for_step(2)
        prompt = steering.text_for_model(steers)
        self.assertIn(f'1. {_VOICE_ORIGIN} same words', prompt)
        self.assertIn(f'2. {_TEXT_ORIGIN} same words', prompt)
        self.assertEqual([item.text for item in steers], ['same words', 'same words'])

    def test_single_dictated_followup_preserves_origin_without_requesting_speech(self):
        box = steering.SteerBox(1)
        box.submit('same words', flags={'voice_input': True, 'voice_mode': False})
        text, flags = steering.merge_for_next_request(box.take_unread())
        self.assertEqual(text, 'same words')
        self.assertEqual(flags, {'voice_input': True, 'voice_mode': False})

    def test_unread_messages_become_one_request_with_the_last_settings(self):
        text, flags = steering.merge_for_next_request([
            steering.Steer('one', 'a', {'multi_turn_enabled': False}),
            steering.Steer('two', 'b', {'multi_turn_enabled': True}),
        ])
        self.assertEqual(text, 'one\n\ntwo')
        self.assertEqual(flags, {'multi_turn_enabled': True})


# --------------------------------------------------------------------------- #
# 2. The Multi-Turn loop                                                      #
# --------------------------------------------------------------------------- #

class _ScriptedLLM:
    """Plays a fixed script; a step may run `during` while the model 'works'."""

    def __init__(self, script):
        self.script = list(script)
        self.seen = []

    def bind_tools(self, tools):
        return self

    def invoke(self, messages, *args, **kwargs):
        self.seen.append([getattr(m, 'content', '') for m in messages])
        step = self.script.pop(0) if self.script else {'content': 'wrap up'}
        if step.get('during'):
            step['during']()
        calls = [{'id': f'c{i}', 'name': name, 'args': args_}
                 for i, (name, args_) in enumerate(step.get('calls', []))]
        return SimpleNamespace(content=step.get('content', ''), tool_calls=calls)


class ExecutorSteeringTests(TestCase):
    USER = 'steer-user'

    def setUp(self):
        from agent import terminal_guard
        terminal_guard.reset()
        steering.reset_for_tests()

    def tearDown(self):
        steering.reset_for_tests()

    def executor(self, script):
        from langchain_core.tools import tool
        from agent.mcp_agent import MultiTurnToolAgentExecutor

        ran = []

        @tool
        def write_note(text: str) -> str:
            """Write a note."""
            ran.append(text)
            return f'note written: {text}'

        llm = _ScriptedLLM(script)
        executor = MultiTurnToolAgentExecutor(llm=llm, system_prompt='test', tools=[write_note], max_iterations=12)
        return executor, llm, ran

    def payload(self, text):
        return {'input': text, 'ask_execs_user_id': self.USER, 'chat_history': []}

    def test_a_message_typed_during_a_step_is_read_at_the_next_step(self):
        reads = []
        box = steering.open_box(self.USER, on_read=lambda steers, step: reads.append(step))
        exe, llm, ran = self.executor([
            {'calls': [('write_note', {'text': 'draft'})], 'during': lambda: box.submit('make it formal')},
            {'content': 'Done. I read your message and made it formal.'},
        ])
        result = exe.invoke(self.payload('write a note'))
        self.assertEqual(ran, ['draft'])
        self.assertIn('make it formal', llm.seen[1][-1])
        self.assertIn(_TEXT_ORIGIN, llm.seen[1][-1])
        self.assertEqual(reads, [2])
        self.assertIn('formal', result['output'])

    def test_a_message_that_arrives_during_the_final_step_gets_one_more_step(self):
        box = steering.open_box(self.USER)
        exe, llm, _ = self.executor([
            {'content': 'Here is the plan in English.',
             'during': lambda: box.submit('answer in Spanish', flags={'voice_input': True})},
            {'content': 'Aquí está el plan en español.'},
        ])
        result = exe.invoke({**self.payload('give me a plan'), 'input_origins': (False,)})
        self.assertRegex(llm.seen[0][0], 'Initial request source: text|Origen de la solicitud inicial: texto')
        self.assertEqual(llm.seen[0][0], llm.seen[1][0])
        self.assertEqual(len(llm.seen), 2, 'the late message did not get its extra step')
        self.assertIn(f'{_VOICE_ORIGIN} answer in Spanish', llm.seen[1][-1])
        self.assertIn(_NOT_SHOWN, llm.seen[1][-1])
        self.assertIn('español', result['output'])
        self.assertFalse(box.pending())

    def test_without_a_box_the_loop_runs_exactly_as_before(self):
        exe, llm, _ = self.executor([{'content': 'plain answer'}])
        result = exe.invoke(self.payload('hello'))
        self.assertEqual(len(llm.seen), 1)
        self.assertIn('plain answer', result['output'])

    def test_a_cancelled_box_hands_the_model_nothing(self):
        box = steering.open_box(self.USER)
        box.submit('this must not be read')
        steering.cancel(self.USER)
        exe, llm, _ = self.executor([{'content': 'plain answer'}])
        exe.invoke(self.payload('hello'))
        self.assertNotIn('this must not be read', ' '.join(str(c) for c in llm.seen[0]))


# --------------------------------------------------------------------------- #
# 3. The consumer                                                             #
# --------------------------------------------------------------------------- #

class _FakeLayer:
    """Stands in for the channel layer: records every group_send."""

    def __init__(self):
        self.sent = []

    async def group_send(self, group, event):
        self.sent.append((group, event))


def _consumer_for(user):
    """A real AgentConsumer with its transport replaced by recorders."""
    consumer = AgentConsumer()
    consumer.channel_layer = _FakeLayer()
    consumer.room_group_name = f'chat_user_{user.id}'
    consumer.scope = {'user': user}
    consumer.sent_frames = []

    async def _send(text_data=None, bytes_data=None, close=False):
        consumer.sent_frames.append(json.loads(text_data))

    consumer.send = _send
    consumer._schedule_context_gauge_refresh = lambda *args, **kwargs: None
    return consumer


class ConsumerSteeringTests(TestCase):
    def setUp(self):
        steering.reset_for_tests()
        self.user = User.objects.create_user(username='alice', password='secret123')

    def tearDown(self):
        steering.reset_for_tests()

    @staticmethod
    def updates(consumer):
        return [event['detail'] for _, event in consumer.channel_layer.sent if event.get('type') == 'steer_update']

    def test_with_nothing_running_it_is_an_ordinary_prompt(self):
        consumer = _consumer_for(self.user)
        self.assertIsNone(async_to_sync(consumer._route_steer)(self.user, 'hello', {}))

    def test_a_prompt_for_the_running_request_is_queued_and_shown_to_every_tab(self):
        consumer = _consumer_for(self.user)
        box = steering.open_box(self.user.id, owner=consumer)
        box.set_mode(True)
        outcome = async_to_sync(consumer._route_steer)(
            self.user, 'use the blue theme', {'steer_id': 'st-9', 'multi_turn_enabled': True})
        self.assertEqual(outcome, 'queued')
        detail = self.updates(consumer)[-1]
        self.assertEqual((detail['state'], detail['when'], detail['steer_id']), ('queued', 'step', 'st-9'))
        self.assertTrue(box.pending())

    def test_without_multi_turn_the_message_waits_for_the_next_turn(self):
        consumer = _consumer_for(self.user)
        steering.open_box(self.user.id, owner=consumer).set_mode(False)
        async_to_sync(consumer._route_steer)(self.user, 'and then this', {'steer_id': 'st-1'})
        self.assertEqual(self.updates(consumer)[-1]['when'], 'next')

    def test_stop_alone_works_like_cancel(self):
        consumer = _consumer_for(self.user)
        steering.open_box(self.user.id, owner=consumer)
        self.assertEqual(async_to_sync(consumer._route_steer)(self.user, 'Stop!', {}), 'cancel')

    def test_a_full_queue_gives_the_words_back(self):
        consumer = _consumer_for(self.user)
        box = steering.open_box(self.user.id, owner=consumer)
        for number in range(steering.MAX_QUEUED):
            box.submit(f'message {number}')
        outcome = async_to_sync(consumer._route_steer)(self.user, 'one more', {'steer_id': 'st-x'})
        self.assertEqual(outcome, 'queued')
        frame = consumer.sent_frames[-1]
        self.assertEqual((frame['type'], frame['detail']['state']), ('steer-update', 'refused'))
        self.assertEqual(frame['detail']['steers'][0]['text'], 'one more')

    def test_receive_queues_a_prompt_for_the_running_request_without_saving_it_yet(self):
        consumer = _consumer_for(self.user)
        box = steering.open_box(self.user.id, owner=consumer)
        async_to_sync(consumer.receive)(json.dumps({'type': 'steer', 'message': 'go faster', 'steer_id': 'st-r'}))
        self.assertEqual([s.text for s in box.take_unread()], ['go faster'])
        self.assertFalse(AgentMessage.objects.filter(message='go faster').exists())

    def test_cancel_drops_the_queue_and_returns_the_words(self):
        consumer = _consumer_for(self.user)
        steering.open_box(self.user.id, owner=consumer).submit('first')
        async_to_sync(consumer._drop_steers)(self.user.id)
        detail = self.updates(consumer)[-1]
        self.assertEqual(detail['state'], 'dropped')
        self.assertEqual([s['text'] for s in detail['steers']], ['first'])
        self.assertIsNone(steering.get_box(self.user.id))

    def test_a_message_read_at_a_step_joins_the_history_where_it_was_read(self):
        consumer = _consumer_for(self.user)
        async_to_sync(consumer._steers_read)(self.user, [steering.Steer('make it formal', 'st-3')], 2)
        detail = self.updates(consumer)[-1]
        self.assertEqual((detail['state'], detail['step'], detail['steer_id']), ('read', 2, 'st-3'))
        row = AgentMessage.objects.get(pk=detail['message_id'])
        self.assertEqual((row.message, row.conversation_user), ('make it formal', self.user))

    def test_unread_messages_go_next_as_one_request(self):
        consumer = _consumer_for(self.user)
        box = steering.open_box(self.user.id, owner=consumer)
        box.submit('one', 'a', {'multi_turn_enabled': False})
        box.submit('two', 'b', {'multi_turn_enabled': False})
        calls = []

        async def fake_owned(message, user, **flags):
            calls.append((message, flags))

        consumer._queue_llm_retrieval_owned = fake_owned
        async_to_sync(consumer._run_steer_followups)(box, self.user)
        self.assertEqual(calls, [('one\n\ntwo', {'multi_turn_enabled': False})])
        self.assertTrue(box.closed)
        self.assertEqual(self.updates(consumer)[0], {'state': 'next', 'steer_ids': ['a', 'b']})
        cards = [event for _, event in consumer.channel_layer.sent
                 if event.get('type') == 'agent_message' and event.get('username') == 'alice']
        self.assertEqual(cards[0]['message'], 'one\n\ntwo')
        self.assertTrue(cards[0]['message_id'])

    def test_mixed_followup_sends_origins_separately_from_stored_words(self):
        consumer = _consumer_for(self.user)
        box = steering.open_box(self.user.id, owner=consumer)
        for number, spoken in enumerate((True, False), 1):
            async_to_sync(consumer.receive)(json.dumps({
                'type': 'steer', 'message': f'part {number}', 'steer_id': str(number),
                'voice_input': spoken, 'voice_mode': False,
            }))
        calls = []

        async def fake_owned(message, user, **flags):
            calls.append((message, flags))

        consumer._queue_llm_retrieval_owned = fake_owned
        async_to_sync(consumer._run_steer_followups)(box, self.user)
        self.assertEqual(len(calls), 1)
        message, flags = calls[0]
        self.assertEqual(message, 'part 1\n\npart 2')
        self.assertEqual(flags['steer_origins'], (True, False))
        card = next(event for _, event in consumer.channel_layer.sent
                    if event.get('type') == 'agent_message' and event.get('username') == 'alice')
        self.assertEqual(card['message'], message)
        self.assertEqual(AgentMessage.objects.get(pk=card['message_id']).message, message)

    def test_a_request_opens_its_box_and_closes_it_at_the_end(self):
        consumer = _consumer_for(self.user)
        seen = {}

        async def fake_owned(message, user, *args, **flags):
            box = steering.get_box(user.id)
            seen['open'] = box is not None
            seen['reads_at_steps'] = box.reads_at_steps if box else None

        consumer._queue_llm_retrieval_owned = fake_owned
        async_to_sync(consumer.queue_llm_retrieval)('hi', self.user, multi_turn_enabled=True)
        self.assertEqual(seen, {'open': True, 'reads_at_steps': True})
        self.assertIsNone(steering.get_box(self.user.id))

    def test_the_phone_path_opens_no_box(self):
        from agent.remote_controller_runtime import _consumer_type
        self.assertFalse(_consumer_type().STEERING)
        consumer = _consumer_for(self.user)
        consumer.STEERING = False
        seen = {}

        async def fake_owned(message, user, *args, **flags):
            seen['box'] = steering.get_box(user.id)

        consumer._queue_llm_retrieval_owned = fake_owned
        async_to_sync(consumer.queue_llm_retrieval)('hi', self.user, multi_turn_enabled=True)
        self.assertIsNone(seen['box'])


# --------------------------------------------------------------------------- #
# 4. The page and the build                                                   #
# --------------------------------------------------------------------------- #

class PageContractTests(SimpleTestCase):
    def test_the_template_carries_the_strip_the_script_and_the_style(self):
        html = _read(os.path.join(_HERE, 'templates', 'agent', 'agent_page.html'))
        self.assertIn('id="steer-queue"', html)
        self.assertIn('agent/js/chat_steering.js', html)
        self.assertIn('agent/css/chat_steering.css', html)
        self.assertLess(html.index('chat_steering.css'), html.index('dialog_theme.css'))

    def test_the_composer_layout_counts_the_strip(self):
        layout = _read(os.path.join(_JS, 'agent_page_layout.js'))
        self.assertEqual(layout.count("'steer-queue'"), 2)

    def test_enter_steers_and_the_cancel_button_still_asks(self):
        chat = _read(os.path.join(_JS, 'agent_page_chat.js'))
        self.assertIn('window.TlamatiniSteering?.canSteer()', chat)
        self.assertIn("data.type === 'steer-update'", chat)
        init = _read(os.path.join(_JS, 'agent_page_init.js'))
        self.assertIn('function cancelCurrentRequest()', init)
        self.assertIn('cancelRun() { return cancelCurrentRequest(); }', init)
        self.assertIn('preRenderConfirmationDialog(', init)

    def test_only_a_request_opens_the_box(self):
        chat = _read(os.path.join(_JS, 'agent_page_chat.js'))
        request = chat[chat.index('isBusyMessageRequest(message)) {'):chat.index('isBusyMessageContext(message)) {')]
        self.assertIn('openComposer()', request)
        context = chat[chat.index('isBusyMessageContext(message)) {'):]
        self.assertNotIn('openComposer', context[:context.index('} else if')])
        ui = _read(os.path.join(_JS, 'agent_page_ui.js'))
        enable = ui[ui.index('function enableControlsAfterOperation()'):]
        self.assertIn('closeComposer()', enable[:400])

    def test_a_card_read_during_the_run_never_drives_the_busy_state(self):
        chat = _read(os.path.join(_JS, 'agent_page_chat.js'))
        card = chat[chat.index('window.TlamatiniSteeredCard = function'):]
        card = card[:card.index('};')]
        self.assertIn('buildingInitial = true;', card)
        self.assertIn('buildingInitial = wasBuilding;', card)

    def test_the_new_files_travel_with_the_build(self):
        build = _read(os.path.join(_ROOT, 'build.py'))
        self.assertIn('"agent.steering"', build)
        self.assertIn("'--hidden-import=agent.steering'", build)
        assets = _read(os.path.join(_ROOT, 'build_runtime_assets.py'))
        self.assertIn('"agent/js/chat_steering.js"', assets)
        self.assertIn('"agent/css/chat_steering.css"', assets)
