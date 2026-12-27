# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Inspect the actual model input without a microphone, speech service or live model."""

import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from django.test import TestCase
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables import RunnableLambda

from agent import input_origin, voice_brain
from agent.consumers import AgentConsumer
from agent.global_state import global_state
from agent.mcp_agent import CapabilityAwareToolAgentExecutor, MultiTurnToolAgentExecutor
from agent.rag import interface
from agent.rag.chains.basic import BasicPromptOnlyChain
from agent.rag.chains.history_aware import HistoryAwareNoDocsChain, OptimizedHistoryAwareRAGChain
from agent.rag.chains.unified import UnifiedAgentChain, _fit_tool_less

ES = input_origin.EDITION_LANGUAGE == "es"
QUESTION = "¿Cómo recibiste este mensaje?" if ES else "How did you receive this message?"
VOICE = "Origen del mensaje actual: voz" if ES else "Current message source: voice"
TEXT = "Origen del mensaje actual: texto" if ES else "Current message source: text"


class InputOriginTests(TestCase):
    def setUp(self):
        ready = global_state.get_state("rag_chain_ready")
        self.addCleanup(global_state.set_state, "rag_chain_ready", ready)
        global_state.set_state("rag_chain_ready", True)
        self.history = [AIMessage(content="Earlier answer")]
        self.user = SimpleNamespace(id=986703, pk=986703, username="origin-test", is_authenticated=True)
        self.chat = AgentConsumer()
        self.chat.scope = {"user": self.user}
        self.chat.room_group_name = "origin-test"
        self.chat.channel_layer = SimpleNamespace(group_send=AsyncMock())
        self.chat.save_message = AsyncMock(return_value=101)
        self.chat.load_recent_chat_history = AsyncMock(return_value=self.history)
        self.chat._schedule_context_gauge_refresh = Mock()
        self.chat._tier2_orphan_sweep = AsyncMock()
        self.chat._voice_speaker = Mock(return_value=None)
        self.chat.rag_chain = Mock()

    def submit(self, **fields):
        # Capture only the scheduling boundary, then await the real queued request.
        def discard(coro):
            coro.close()
        with patch.object(self.chat, "queue_llm_retrieval", new_callable=AsyncMock) as queued, \
                patch("agent.consumers.asyncio.create_task", side_effect=discard):
            asyncio.run(self.chat.receive(json.dumps({"message": QUESTION, **fields})))
        queued.assert_called_once()
        self.assertEqual(self.chat.save_message.await_args.args[1], QUESTION)
        self.assertEqual(queued.call_args.args[0], QUESTION)
        with patch("agent.host_voice.answer_finished"), \
                patch("agent.consumers.process_llm_response", new_callable=AsyncMock) as response:
            asyncio.run(self.chat.queue_llm_retrieval(*queued.call_args.args, **queued.call_args.kwargs))
        response.assert_awaited_once()

    def test_same_words_alternate_sources_and_do_not_change_history_or_search(self):
        with patch.object(UnifiedAgentChain, "_initialize_agent"):
            self.chat.rag_chain = UnifiedAgentChain(None, "Original system", {})
        operator = self.chat.rag_chain.unified_agent = Mock()
        operator.invoke.return_value = {"output": "OK"}
        self.chat.inet_enabled = True
        search = Mock()
        search.invoke.return_value = {}
        with patch.object(interface, "is_valid_prompt", return_value=True), \
                patch.object(interface, "_validate_accesses_in_prompt", return_value=None) as validate, \
                patch.object(interface.inet_determiner, "determine_internet_required", return_value=True) as classify, \
                patch.object(interface.web_search_llm, "build_web_search_llm", return_value=search):
            for fields, spoken in [
                ({"voice_input": True}, True),
                ({"voice_input": False}, False),
                ({"voice_mode": True}, True),  # old Talk frame, no speaker connected
                ({"voice_input": False, "voice_mode": True}, False),
                ({"voice_input": "true"}, False),
                ({"type": "steer", "voice_input": True}, True),  # late correction
                ({}, False),
                ({"voice_mode": True, "multi_turn_enabled": True, "voice_input": True}, True),
            ]:
                operator.invoke.reset_mock()
                self.submit(**fields)
                validate.assert_called_with(QUESTION)
                classify.assert_called_with(QUESTION)
                search_payload = search.invoke.call_args.args[0]
                self.assertEqual(search_payload["input"], QUESTION)
                self.assertNotIn("input_origins", search_payload)
                operator.invoke.assert_called_once()
                request = operator.invoke.call_args.args[0]
                self.assertEqual(request["input"], QUESTION)
                self.assertEqual(request["input_origins"], (spoken,))
                self.assertEqual(request["multi_turn_enabled"], bool(fields.get("multi_turn_enabled")))
        self.assertEqual(self.history, [AIMessage(content="Earlier answer")])

    def test_live_speaker_knows_input_independently_of_playback(self):
        self.chat._voice_speaker.return_value = SimpleNamespace(language=input_origin.EDITION_LANGUAGE)
        self.chat.rag_chain.vector_store.similarity_search.return_value = []
        llm = Mock(spec=["stream"])        # a model that takes no tools
        llm.stream.return_value = ["OK."]
        with patch.object(voice_brain, "chat_model", return_value=(llm, "mock", None)):
            for spoken in (True, False):
                self.submit(voice_input=spoken, voice_mode=True)
                messages = llm.stream.call_args.args[0]
                self.assertIn(VOICE if spoken else TEXT, messages[0].content)
                self.assertNotIn(TEXT if spoken else VOICE, messages[0].content)
                self.assertEqual(messages[-1].content, QUESTION)
                self.chat.rag_chain.vector_store.similarity_search.assert_called_with(
                    QUESTION, k=voice_brain.PASSAGES)

    def test_single_and_multi_turn_share_an_executor_without_stale_source(self):
        executor = MultiTurnToolAgentExecutor(llm=Mock(), system_prompt="Original", tools=[])
        seen = []

        def inspect(payload):
            messages, _ = executor.build_request_messages(
                payload["input"], payload["chat_history"], input_origins=payload["input_origins"])
            seen.append(messages)
            return {"output": "OK"}

        fit = {"executor": SimpleNamespace(invoke=inspect), "input": QUESTION,
               "history": self.history, "tools": [], "mode": "full"}
        for multi in (False, True):
            for origins, expected in [((True,), "voz" if ES else "voice"),
                                      ((False,), "texto" if ES else "text"), ((), "Original")]:
                CapabilityAwareToolAgentExecutor._run_fitted(
                    None, fit, payload={"input_origins": origins}, multi_turn_enabled=multi,
                    exec_report_enabled=False, ask_execs_enabled=False, ask_execs_user_id=None,
                    acpx_enabled=False, global_execution_plan=None)
                self.assertIn(expected, seen[-1][0].content)
                self.assertEqual(seen[-1][-1].content, QUESTION)
                if not origins:
                    self.assertEqual(seen[-1][0].content, "Original")
        self.assertEqual(executor.system_prompt, "Original")

    def test_prompt_only_and_document_chains_keep_rewrites_clean(self):
        prompt = ChatPromptTemplate.from_messages([
            ("system", "Answer"), MessagesPlaceholder("chat_history"), ("human", "{input}")])
        seen = []

        def record(value):
            seen.append(value if isinstance(value, list) else value.to_messages())
            return AIMessage(content=QUESTION)

        llm = RunnableLambda(record)
        docs = OptimizedHistoryAwareRAGChain(llm, "{context}", prompt, None, [], {}, {}, {})
        docs._retrieve = Mock(return_value=[])
        docs._compress_and_reorder = Mock(return_value=[])
        with patch("agent.rag.chains.history_aware.save_context_blob") as save, \
                patch("agent.rag.chains.basic.show_rephrased_question"), \
                patch("agent.rag.chains.history_aware.show_rephrased_question"):
            for chain in (BasicPromptOnlyChain(llm, prompt, prompt, "Answer", {}),
                          HistoryAwareNoDocsChain(llm, prompt, prompt, {}), docs):
                for spoken in (True, False):
                    seen.clear()
                    chain.invoke({"input": QUESTION, "input_origins": (spoken,), "chat_history": self.history})
                    self.assertEqual(len(seen), 2)
                    rewrite, answer = seen
                    self.assertEqual(rewrite[-1].content, QUESTION)
                    self.assertNotIn(VOICE, str(rewrite))
                    self.assertNotIn(TEXT, str(rewrite))
                    self.assertIn(VOICE if spoken else TEXT, str(answer))
                    self.assertNotIn(TEXT if spoken else VOICE, str(answer))
                    self.assertEqual(self.history, [AIMessage(content="Earlier answer")])
                    self.assertEqual([m.content for m in answer if isinstance(m, HumanMessage)], [QUESTION])
            docs._retrieve.assert_called_with(QUESTION)
            self.assertNotIn(VOICE, str(save.call_args_list))
            self.assertNotIn(TEXT, str(save.call_args_list))

    def test_mixed_corrections_keep_their_order_in_the_fallback(self):
        payload = {"input": QUESTION, "chat_history": self.history}
        with patch("agent.rag.chains.unified.self_modify_on", return_value=False), \
                patch("agent.context_fitter.compact_mode_setting", return_value="always"):
            prompt, fitted = _fit_tool_less("System", None, payload, (True, False))
        self.assertIn("1. voz" if ES else "1. voice", prompt)
        self.assertIn("2. texto" if ES else "2. text", prompt)
        self.assertEqual(fitted["input"], QUESTION)
        self.assertEqual(input_origin.model_note(()), "")
