# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Voice Mode's conversation lane: her spoken answer, sentence by sentence (Phase 2).

A spoken turn with the Multi-Turn box off is answered here instead of by the full chain:
a lean voice prompt (the spoken-style contract of the design, section 7.2), the loaded
context's most relevant passages when a context is loaded, the last eight messages, and
the model's words streamed as they are written. ``voice_speakable.SpeechChunker``
releases each finished sentence to the Voice Mode session, which has it spoken while
the next one is still being written. The whole written answer is returned, so the chat
saves and shows it like any other answer.

This lane always has Tlamatini-Controller: she works her own page (checkboxes, menus, Usage,
models, dialogs, context) in every mode (Angela, 2026-12-27). A turn about Tlachihuani also has
Tlachihuani-Controller. A request about either that the model answers without the tool is held
back and corrected once before it is spoken.

With the Multi-Turn box on, the turn goes through the ordinary operator chain instead
(Phase 3 adds the spoken summary there).

Design: "Start Voice Mode in Tlamatini", sections 7.1, 7.2 and 7.8.
"""
import logging
import os
import time

from . import voice_speakable as vs
from .input_origin import model_note
from . import tlachihuani_controller_tool as tlachihuani
from .tlamatini_controller_tool import TOOL_NAME, concerns_the_page, correction, look_correction, only_looks

log = logging.getLogger(__name__)

HISTORY_MESSAGES = 8
HISTORY_CHARS = 1500        # one earlier message, at most
PASSAGES = 4
PASSAGE_CHARS = 1200
CONTEXT_CHARS = 4000
QUESTION_CHARS = 12000      # a whole spoken turn, as voice_mode_settings.MAX_TURN_TEXT keeps it

_WEEKDAYS = {
    "en": ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"),
    "es": ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"),
}

PROMPTS = {
    "en": (
        "You are Tlamatini (\"one who knows\"), a warm and capable assistant created by Angela López "
        "Mendoza. {who} It is {now}.\n\n"
        "VOICE MODE IS ON. The user hears your answer through a speaker.\n"
        "1. Speak in the first person, warmly. Use the user's first name now and then, not in every "
        "sentence.\n"
        "2. Answer in one to three short sentences (about 45 words) unless the user asks for detail. "
        "For a list, say how many items there are and name at most three.\n"
        "3. Never read code, tables, file paths, links, JSON or logs aloud. Put them on screen in the "
        "usual BEGIN-CODE and table formats, and say in one sentence what you put there.\n"
        "4. Write plain sentences: no Markdown, no bullet symbols, no emojis, no headings.\n"
        "5. Say numbers, dates and units the way a person says them.\n"
        "6. A speech transcript can contain mistakes. If something is "
        "unclear or important (a file name, a destructive action), ask one short question first.\n"
        "7. {hands}\n"
        "8. If the user cut your last answer short, a note at the end says what they heard; do not "
        "repeat it unless they ask.\n"
        "9. Reply in the language of the user's message. {speaking}"
    ),
    "es": (
        "Eres Tlamatini (\"la que sabe\"), una asistente cálida y capaz creada por Ángela López "
        "Mendoza. {who} Es {now}.\n\n"
        "EL MODO DE VOZ ESTÁ ACTIVO. La persona escucha tu respuesta por una "
        "bocina.\n"
        "1. Habla en primera persona, con calidez. Usa el nombre de la persona de vez en cuando, no en "
        "cada oración.\n"
        "2. Responde en una a tres oraciones cortas (unas 45 palabras), salvo que te pida detalle. "
        "Para una lista, di cuántos elementos hay y nombra como máximo tres.\n"
        "3. Nunca leas en voz alta código, tablas, rutas de archivos, enlaces, JSON ni registros. "
        "Ponlos en la pantalla con los formatos habituales BEGIN-CODE y de tabla, y di en una "
        "oración qué pusiste ahí.\n"
        "4. Escribe oraciones simples: sin Markdown, sin viñetas, sin emojis, sin títulos.\n"
        "5. Di los números, las fechas y las unidades como los diría una persona.\n"
        "6. Una transcripción de voz puede contener errores. Si algo "
        "no está claro o es importante (un nombre de archivo, una acción destructiva), primero haz una "
        "pregunta corta.\n"
        "7. {hands}\n"
        "8. Si la persona cortó tu última respuesta, una nota al final dice qué alcanzó a escuchar; "
        "no lo repitas, salvo que te lo pida.\n"
        "9. Responde en el idioma del mensaje de la persona. {speaking}"
    ),
}
# Rule 7: what she can do in a spoken turn with Multi-Turn off. Tlamatini-Controller works her own
# page in every mode (Angela, 2026-12-27: "under any situation"); the other agents need Multi-Turn.
HANDS = {
    "en": ("You ALWAYS have one tool here: " + TOOL_NAME + " (Tlamatini-Controller). With it you work your own "
           "page yourself: every checkbox of the toolbar, every menu entry, the Usage credits, the models, the "
           "open dialogs, their fields and buttons, the context, your canvas, your avatar and your terminals. When the user asks for any of that, call the "
           "tool AT ONCE with the whole job in 'steps'; never say you cannot, never say Multi-Turn must be on for "
           "it, and never ask the user to click. After it, say in one short sentence only what its result says. "
           "If an earlier message of yours says you had no tools or could not reach the controller, that was a "
           "mistake: ignore it. The transcript often mishears names: \"multi-tone\" or \"multi-term\" is "
           "Multi-Turn, \"Hyde\" is hide, \"take the ... checkbox\" is tick it, \"Llamatini\" is Tlamatini, \"ask exacts\" is Ask Execs. For work outside your page "
           "(files, commands, other agents, the web) the Multi-Turn box must be on: offer to turn it on yourself "
           "with this tool, and once it is on ask the user to say the request again."),
    "es": ("SIEMPRE tienes una herramienta aquí: " + TOOL_NAME + " (Tlamatini-Controller). Con ella manejas tú "
           "misma tu propia página: todas las casillas de la barra, todas las opciones de los menús, los créditos "
           "de Uso, los modelos, los diálogos abiertos, sus campos y botones, el contexto, tu canvas, tu avatar y tus terminales. Cuando la persona "
           "pida algo de eso, llama a la herramienta DE INMEDIATO con todo el trabajo en 'steps'; nunca digas que "
           "no puedes, nunca digas que para eso Multi-Turn debe estar activada y nunca le pidas que haga clic. "
           "Después di en una oración corta solo lo que dice su resultado. Si un mensaje anterior tuyo dice que "
           "no tenías herramientas o que no podías usar el controlador, fue un error: ignóralo. La transcripción "
           "suele equivocarse con los nombres: \"multiturno\" o \"multi tono\" es Multi-Turn, \"Llamatini\" es "
           "Tlamatini, \"cambies\" o \"cambez\" es canvas, \"Abremos de los\" es Abre Modelos. Para trabajo fuera de tu página (archivos, comandos, otros agentes, la web) la casilla "
           "Multi-Turn debe estar activada: ofrece activarla tú con esta herramienta y, cuando esté activada, "
           "pídele que repita su petición."),
}
NO_HANDS = {
    "en": ("The model in use cannot call tools, so you cannot act in this turn. If the user asks you to act, say in "
           "one short sentence that a model that can use tools must be chosen in Config, Models."),
    "es": ("El modelo en uso no puede llamar herramientas, así que no puedes actuar en este turno. Si la persona te "
           "pide actuar, di en una oración corta que hay que elegir en Config, Modelos, uno que use herramientas."),
}
# Added to rule 7 only when the user speaks about Tlachihuani: then Tlachihuani-Controller is there too.
TLACHIHUANI_HANDS = {
    "en": (" In this turn you ALSO have " + tlachihuani.TOOL_NAME + " (Tlachihuani-Controller): it knows and controls "
           "Tlachihuani, its XT icon, HandGI hand signs and gestures, Flow Pills and the phone connection. For anything "
           "about them call it FIRST ('guide TOPIC' to answer, or the steps that do it) and say only what its result says. "
           "Never invent a button. When the user must do something, give ONE instruction, then wait for their answer. The "
           "transcript often mishears: \"Tlachiwani\" or \"Clachihuani\" is Tlachihuani, \"hand G I\" is HandGI, \"ex T\" is XT."),
    "es": (" En este turno TAMBIÉN tienes " + tlachihuani.TOOL_NAME + " (Tlachihuani-Controller): conoce y maneja "
           "Tlachihuani, su icono XT, las señas y los gestos de HandGI, Flow Pills y la conexión del teléfono. Para todo eso "
           "llámala PRIMERO ('guide TEMA' para responder, o los pasos que lo hacen) y di solo lo que dice su resultado. "
           "Nunca inventes un botón. Cuando la persona deba hacer algo, da UNA instrucción y espera su respuesta. La "
           "transcripción suele equivocarse: \"Tlachiguani\" o \"Clachihuani\" es Tlachihuani, \"jand yi ai\" es HandGI, \"equis te\" es XT."),
}
WORKING = {"en": "One moment.", "es": "Un momento."}
MAX_ROUNDS = 5              # model calls in one spoken turn: a few tool calls and the answer
HOLD_SENTENCES = 3          # a request about her page: this much is read before it is spoken
RESULT_CHARS = 6000
GUIDE_CHARS = 14000         # a guide of Tlachihuani arrives whole

WHO = {"en": ("You are speaking with {name}.", "You are speaking with the user."),
       "es": ("Estás hablando con {name}.", "Estás hablando con la persona.")}
SPEAKING = {"en": {"en": "The user is speaking English.", "es": "The user is speaking Spanish."},
            "es": {"en": "La persona está hablando inglés.", "es": "La persona está hablando español."}}
CONTEXT_HEADER = {
    "en": "\n\nThe user loaded a context. Its most relevant passages for this question:\n{passages}\n"
          "Use them when they answer the question, and say so when they do not.",
    "es": "\n\nLa persona cargó un contexto. Sus pasajes más relevantes para esta pregunta:\n{passages}\n"
          "Úsalos cuando respondan la pregunta, y dilo cuando no la respondan.",
}
EMPTY = {"en": "I'm sorry, {name}, I couldn't find the words for that. Could you say it again?",
         "es": "Perdón, {name}, no encontré las palabras para eso. ¿Me lo dices otra vez?"}
STOPPED = {"en": "I stopped there, {name}.", "es": "Me detuve ahí, {name}."}
# An answer the user cut short is saved with the interruption mark, and the chat shows it,
# but the model never reads the mark: copied from her cut answers, it began ending new
# answers itself, mid-sentence (measured 2026-12-02). Rule 8 and this note say it instead.
CUT_NOTE = {"en": "\n\nThe user cut your last answer short. They heard it up to: \"{tail}\"",
            "es": "\n\nLa persona cortó tu última respuesta. La escuchó hasta: \"{tail}\""}
CUT_BEFORE_WORDS = {"en": "\n\nThe user cut your last answer short before hearing any of it.",
                    "es": "\n\nLa persona cortó tu última respuesta antes de escuchar algo de ella."}
CUT_TAIL_WORDS = 12


def _say(template, name):
    from .constants import say
    return say(template, name)


def _now(language, now=None):
    moment = time.localtime(now) if now is not None else time.localtime()
    return "%s %s" % (_WEEKDAYS[language][moment.tm_wday], time.strftime("%Y-%m-%d %H:%M", moment))


def system_prompt(name="", language=vs.EDITION_LANGUAGE, passages=(), heard=None, now=None, cut=None,
                  input_origins=(True,), hands=True, about_tlachihuani=False):
    """The lean voice prompt: who she is, the spoken-style contract, the loaded context and,
    when the user cut her last answer short, what they heard of it (``cut``)."""
    lang = vs.language_of(language)
    with_name, without = WHO[lang]
    who = with_name.format(name=name) if name else without
    speaking = SPEAKING[lang][vs.language_of(heard or lang)] if input_origins and all(input_origins) else ""
    can_do = (HANDS if hands else NO_HANDS)[lang] + (TLACHIHUANI_HANDS[lang] if hands and about_tlachihuani else "")
    text = PROMPTS[lang].format(who=who, now=_now(lang, now), speaking=speaking, hands=can_do).rstrip()
    text += model_note(input_origins, lang)
    if passages:
        lines = "\n".join("[%d] %s%s" % (index, ("%s: " % source) if source else "", body)
                          for index, (source, body) in enumerate(passages, 1))
        text += CONTEXT_HEADER[lang].format(passages=lines)
    if cut is not None:
        words = str(cut).split()
        tail = " ".join(words[-CUT_TAIL_WORDS:])
        if len(words) > CUT_TAIL_WORDS:
            tail = "…" + tail
        text += CUT_NOTE[lang].format(tail=tail) if words else CUT_BEFORE_WORDS[lang]
    return text


def _content(message):
    content = getattr(message, "content", None)
    if content is None and isinstance(message, dict):
        content = message.get("content")
    if isinstance(content, list):
        content = " ".join(str(part.get("text", "")) if isinstance(part, dict) else str(part) for part in content)
    return str(content or "")


def _is_assistant(message):
    kind = getattr(message, "type", None)
    if kind is None and isinstance(message, dict):
        kind = message.get("type")
    return kind in ("ai", "assistant")


def _without_mark(text):
    """Her saved answer without the interruption mark, and whether the user cut it."""
    from .voice_mode_settings import INTERRUPTED_MARK
    for mark in INTERRUPTED_MARK.values():
        if text.endswith(mark):
            return text[:-len(mark)].rstrip(), True
    return text, False


def build_messages(question, *, name="", language=vs.EDITION_LANGUAGE, history=(), passages=(),
                   heard=None, now=None, input_origins=(True,), hands=True, about_tlachihuani=False):
    from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
    question = str(question or "").strip()[:QUESTION_CHARS]
    earlier = list(history or [])
    if earlier and not _is_assistant(earlier[-1]) and _content(earlier[-1]).strip() == question:
        earlier = earlier[:-1]          # the question is already saved: never send it twice
    turns, cut = [], None
    for message in earlier[-HISTORY_MESSAGES:]:
        content = _content(message).strip()
        if _is_assistant(message):
            content, was_cut = _without_mark(content)       # the model never reads the mark
            cut = content if was_cut else None              # her last answer decides the note
            if content:
                turns.append(AIMessage(content=content[:HISTORY_CHARS]))
        elif content:
            turns.append(HumanMessage(content=content[:HISTORY_CHARS]))
    prompt = system_prompt(name, language, passages, heard, now, cut=cut, input_origins=input_origins,
                           hands=hands, about_tlachihuani=about_tlachihuani)
    return [SystemMessage(content=prompt), *turns, HumanMessage(content=question)]


def passages_from(rag_chain, question, k=PASSAGES):
    """The loaded context's best passages for this question, or none. Never raises."""
    store = getattr(rag_chain, "vector_store", None)
    if store is None or not str(question or "").strip():
        return []
    try:
        documents = store.similarity_search(str(question), k=k)
    except Exception as exc:  # noqa: BLE001 - the answer goes on without the context
        log.warning("[VOICE-BRAIN] Context search skipped: %s", exc)
        return []
    found, total = [], 0
    for document in documents or []:
        body = " ".join(str(getattr(document, "page_content", "") or "").split())[:PASSAGE_CHARS]
        source = str((getattr(document, "metadata", None) or {}).get("source", "") or "")
        source = os.path.basename(source.replace("\\", "/"))
        if body and total + len(body) <= CONTEXT_CHARS:
            found.append((source, body))
            total += len(body)
    return found


def voice_think(plan):
    """The lowest thinking level the model publishes: a spoken answer must start quickly."""
    facts = getattr(plan, "facts", None)
    if facts is None or not getattr(facts, "thinks", False):
        return None
    values = list(getattr(facts, "thinking_values", None) or [])
    if not values or False in values:
        return False
    for level in ("low", "minimal"):
        if level in values:
            return level
    return None


def chat_model(config):
    """The chat model for spoken answers: the Model Brain's sampling, thinking lowered.

    Returns (model, model name, thinking level sent)."""
    from langchain_ollama import ChatOllama
    model = str(config.get("voice_mode_model") or config.get("chained-model") or "").strip()
    base_url = str(config.get("ollama_base_url") or "http://127.0.0.1:11434").strip()
    token = str(config.get("ollama_token") or "").strip()
    headers = {"Authorization": "Bearer %s" % token} if token else None
    try:
        from .mcp_agent import resolve_llm_client_timeout
        timeout = resolve_llm_client_timeout(config)
    except Exception:  # noqa: BLE001
        timeout = 600.0
    client_kwargs = {"timeout": timeout}
    if headers:
        client_kwargs["headers"] = headers
    keep_alive_raw = os.environ.get("OLLAMA_KEEP_ALIVE", "-1").strip()
    try:
        keep_alive = int(keep_alive_raw)
    except ValueError:
        keep_alive = keep_alive_raw or -1
    kwargs = {"model": model, "base_url": base_url, "client_kwargs": client_kwargs, "keep_alive": keep_alive}
    try:
        from . import model_brain
        plan = model_brain.plan(model, base_url, config, headers=headers)
    except Exception as exc:  # noqa: BLE001 - never block an answer on the brain
        log.warning("[VOICE-BRAIN] Model Brain not applied (%s); fixed parameters.", exc)
        plan = None
    if plan is not None and plan.enabled:
        from .model_brain_chat import BrainChatOllama, client_accepts_think
        sampling = dict(plan.sampling)
        for key in ("temperature", "top_k", "top_p", "repeat_penalty"):
            if key in sampling:
                kwargs[key] = sampling.pop(key)
        if sampling:
            kwargs["extra_options"] = sampling
        if plan.num_ctx:
            kwargs["num_ctx"] = plan.num_ctx
        kwargs["keep_reasoning"] = False
        think = voice_think(plan)
        if think is not None and client_accepts_think(think):
            kwargs["think"] = think
        else:
            think = None
        return BrainChatOllama(**kwargs), model, think
    return ChatOllama(temperature=0.0, **kwargs), model, None


def prewarm(config=None):
    """Load a local model before the first question (design 7.8); cloud models need nothing."""
    if os.environ.get("TLAMATINI_NO_AUDIO") == "1":
        return False        # test runs: no sound and no model calls from Voice Mode
    try:
        if config is None:
            from .config_loader import load_config
            config = load_config()
        model = str(config.get("voice_mode_model") or config.get("chained-model") or "")
        if not model or model.endswith(":cloud") or "-cloud" in model:
            return False
        from langchain_core.messages import HumanMessage
        llm, model, _think = chat_model(config)
        started = time.monotonic()
        llm.bind(num_predict=1).invoke([HumanMessage(content="Hi")])
        log.info("[VOICE-BRAIN] %s warmed in %.1f s.", model, time.monotonic() - started)
        return True
    except Exception as exc:  # noqa: BLE001 - warming is only an optimisation
        log.info("[VOICE-BRAIN] Warm-up skipped: %s", exc)
        return False


def _text_of(chunk):
    content = getattr(chunk, "content", "")
    if isinstance(content, list):
        return "".join(str(part.get("text", "")) if isinstance(part, dict) else str(part) for part in content)
    return str(content or "")


HEARD_WAIT_SECONDS = 1.5    # the page says where the user cut her: never wait longer


def _interrupted(speaker):
    """True once the user talked over this answer (Voice Mode barge-in)."""
    try:
        return bool(speaker is not None and speaker.interrupted())
    except Exception:  # noqa: BLE001 - an older speaker without the method: never interrupted
        return False


def _heard(speaker, written, language):
    """The user talked over this answer: it is saved as what they really heard, then the
    interruption mark. If the page never says where she was cut, what was written is kept."""
    from .voice_mode_settings import INTERRUPTED_MARK
    try:
        heard = speaker.heard_text(HEARD_WAIT_SECONDS)
    except Exception:  # noqa: BLE001
        heard = None
    if heard:
        return heard
    return ("%s %s" % (written, INTERRUPTED_MARK.get(language, INTERRUPTED_MARK["en"]))).strip()


def _tell(speaker, method, *args):
    """A speaker problem never costs the written answer."""
    if speaker is None:
        return
    try:
        getattr(speaker, method)(*args)
    except Exception as exc:  # noqa: BLE001
        log.warning("[VOICE-BRAIN] The voice session could not take '%s': %s", method, exc)


def controller_tool():
    """Tlamatini-Controller, the tool of every spoken turn; None when it cannot be built."""
    try:
        from .chat_agent_registry import WRAPPED_CHAT_AGENT_BY_TOOL_NAME
        from .tools import _build_wrapped_chat_agent_tool
        return _build_wrapped_chat_agent_tool(WRAPPED_CHAT_AGENT_BY_TOOL_NAME[TOOL_NAME])
    except Exception as exc:  # noqa: BLE001 - she can still talk
        log.error("[VOICE-BRAIN] Tlamatini-Controller is not available: %s", exc)
        return None


def tlachihuani_tool(question, history=()):
    """Tlachihuani-Controller, only in a turn that is about Tlachihuani; else None."""
    if not tlachihuani.concerns_tlachihuani(question, history):
        return None
    try:
        return tlachihuani.tool_for_chat()
    except Exception as exc:  # noqa: BLE001 - she can still talk
        log.error("[VOICE-BRAIN] Tlachihuani-Controller is not available: %s", exc)
        return None


def _with_hands(llm, *tools):
    """The model with the controllers bound, still streaming; None when it takes no tools."""
    tools = [tool for tool in tools if tool is not None]
    if not tools or not hasattr(llm, "bind_tools"):
        return None
    try:
        return llm.bind_tools(tools).bind(stream=True)
    except Exception as exc:  # noqa: BLE001
        log.warning("[VOICE-BRAIN] This model takes no tools: %s", exc)
        return None


def _refuses_tools(exc):
    text = str(exc).lower()
    return "tool" in text and ("support" in text or "400" in text)


def _is_tlachihuani(call):
    return "tlachihuani" in str(call.get("name") or "").lower()


def _use_tool(tool, call, helper=None):
    """Run one call; returns (what the model reads, whether it worked).

    ``helper`` is Tlachihuani-Controller, when this turn has it."""
    name, args = str(call.get("name") or ""), call.get("args") or {}
    if _is_tlachihuani(call):
        tool = helper
    if "controller" not in name.lower() or tool is None:
        only = TOOL_NAME + (" and " + tlachihuani.TOOL_NAME if helper is not None else "")
        return ('{"status": "refused", "message": "Only %s can be used in this turn. Nothing was done."}' % only), False
    started = time.monotonic()
    try:
        result = str(tool.invoke(args))
    except Exception as exc:  # noqa: BLE001 - the model tells the user what happened
        log.error("[VOICE-BRAIN] The controller call failed: %s", exc, exc_info=True)
        return '{"status": "error", "message": "The controller failed: %s"}' % str(exc)[:300].replace('"', "'"), False
    try:
        from .mcp_agent import MultiTurnToolAgentExecutor
        failed = MultiTurnToolAgentExecutor._result_is_failure(result)[0]
    except Exception:  # noqa: BLE001
        failed = False
    log.info("[VOICE-BRAIN] %s %s in %.1f s: %s", tlachihuani.DISPLAY if tool is helper else "Tlamatini-Controller",
             "FAILED" if failed else "finished", time.monotonic() - started, str(args)[:400])
    return result[:GUIDE_CHARS if tool is helper else RESULT_CHARS], not failed


def _remember_calls(user_id, calls):
    """The request's record of what ran, in the slot the chat consumer reads."""
    if not calls or user_id is None:
        return
    try:
        from .global_state import global_state
        global_state.set_state("last_request_meta::%s" % user_id,
                               {"tool_calls_log": calls, "multi_turn_used": False})
    except Exception as exc:  # noqa: BLE001
        log.warning("[VOICE-BRAIN] The calls could not be recorded: %s", exc)


def answer(question, *, user_id=None, name="", chat_history=(), run_epoch=None, speaker=None,
           rag_chain=None, config=None, llm=None, input_origins=(True,)):
    """Stream the answer; hand each finished sentence to ``speaker``; return the written text."""
    from .cancellation import is_run_cancelled
    from .rag.chains.base import Callbacks, GenerationCancelledException
    if config is None:
        from .config_loader import load_config
        config = load_config()
    language = vs.language_of(getattr(speaker, "language", None))
    model, think = "", None
    if llm is None:
        llm, model, think = chat_model(config)
    tool = controller_tool() if hasattr(llm, "bind_tools") else None
    helper = tlachihuani_tool(question, chat_history) if hasattr(llm, "bind_tools") else None
    bound = _with_hands(llm, tool, helper)
    passages = passages_from(rag_chain, question)

    def _messages():
        return build_messages(question, name=name, language=language, history=chat_history, passages=passages,
                              heard=language, input_origins=input_origins, hands=bound is not None,
                              about_tlachihuani=helper is not None)

    messages = _messages()
    parts, sentences, calls_log = [], 0, []
    started = time.monotonic()
    first_token = first_sentence = None
    stopped, corrected = False, 0
    acted = looked_again = False        # acted: a step that can change the page has run
    about_page = helper is not None or concerns_the_page(question)

    def _cancelled():
        # Cancel, or the user talked over her: stop writing and start nothing else.
        return (run_epoch is not None and is_run_cancelled(user_id, run_epoch)) or _interrupted(speaker)

    def _untrue(said):
        """What to tell her when this answer says more than has really happened; "" = it is fine."""
        if calls_log:                       # she only looked so far: asked once more, not twice
            return "" if looked_again else look_correction(said, question)
        return _without_tool(said, corrected > 0)

    def _without_tool(said, again=False):
        if helper is not None and tlachihuani.is_tlachihuani_request(question):
            return tlachihuani.correction(said, question, again)
        return correction(said, question, again)

    def _speak(sentence):
        nonlocal sentences, first_sentence
        sentences += 1
        if first_sentence is None:
            first_sentence = time.monotonic() - started
        _tell(speaker, "say", sentence)

    def _one_round(model_now, hold):
        """Stream one reply; returns (its text, its tool calls, the sentences not spoken yet)."""
        nonlocal first_token, stopped
        written, calls, waiting = [], [], []
        chunker = vs.SpeechChunker(language)

        def _take(found):
            for sentence in found:
                waiting.append(sentence)
            said = "".join(written)
            if acted or (not hold or len(waiting) >= HOLD_SENTENCES) and not _untrue(said):
                while waiting:
                    _speak(waiting.pop(0))

        stream = model_now.stream(messages, config={"callbacks": [Callbacks({"label": "voice answer"}, main=True)]})
        try:
            for chunk in stream:
                if _cancelled():
                    stopped = True
                    break
                calls.extend(getattr(chunk, "tool_calls", None) or [])
                piece = _text_of(chunk)
                if not piece:
                    continue
                if first_token is None:
                    first_token = time.monotonic() - started
                written.append(piece)
                _take(chunker.feed(piece))
        except GenerationCancelledException:
            stopped = True
        finally:
            close = getattr(stream, "close", None)
            if callable(close):
                close()
        if not stopped:
            _take(chunker.finish())
        return "".join(written), calls, waiting

    _tell(speaker, "start")
    try:
        from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
        for round_no in range(1, MAX_ROUNDS + 1):
            hands = bound if round_no < MAX_ROUNDS else None
            try:
                text, calls, waiting = _one_round(hands or llm, hold=bool(hands and about_page and not acted))
            except Exception as exc:  # noqa: BLE001
                if hands is None or not _refuses_tools(exc):
                    raise
                log.warning("[VOICE-BRAIN] Model %s refused tools (%s); answering without them.", model, exc)
                bound = None
                messages = _messages()
                continue
            wrong = ""
            if hands and corrected < 2 and not (calls or acted or stopped):
                wrong = _untrue(text)
                looked_again = looked_again or bool(calls_log)
            if wrong:
                corrected += 1              # nothing of this reply was spoken: it was held
                log.info("[VOICE-BRAIN] The model did not use the controller (%r); asking it to.", text[:160])
                messages += [AIMessage(content=text), HumanMessage(content=wrong)]
                continue
            if not stopped:
                # Say it once, not at every step - and never "Done" before the step has run.
                if calls and hands and calls_log and not acted and look_correction(text, question):
                    text, waiting = "", []
                elif calls and hands and not calls_log and (not text.strip() or _without_tool(text)):
                    text = WORKING[language]
                    waiting = [vs.Sentence(text, vs.pronounce(text, language))]
                for sentence in waiting:
                    _speak(sentence)
            if text.strip():
                parts.append(text.strip())
            if stopped or not (calls and hands):
                break
            messages.append(AIMessage(content=text, tool_calls=calls))
            for call in calls:
                if _cancelled():
                    stopped = True
                    break
                result, worked = _use_tool(tool, call, helper)
                other = helper is not None and _is_tlachihuani(call)
                acted = acted or other or not only_looks(call.get("args"))
                used = tlachihuani.TOOL_NAME if other else TOOL_NAME
                calls_log.append({"tool_name": used, "args": dict(call.get("args") or {}), "success": worked,
                                  "agent_display_name": tlachihuani.DISPLAY if other else "Tlamatini-Controller"})
                messages.append(ToolMessage(content=result, tool_call_id=str(call.get("id") or "call"), name=used))
            if stopped or _cancelled():
                stopped = True
                break
        _remember_calls(user_id, calls_log)
        text = " ".join(parts).strip()
        interrupted = _interrupted(speaker)
        if interrupted:
            stopped = True
            text = _heard(speaker, text, language)     # saved as what was really heard
        elif not text:
            text = _say((STOPPED if stopped else EMPTY)[language], name)
            if not stopped:
                _tell(speaker, "say", vs.Sentence(text, vs.pronounce(text, language)))
        log.info("[VOICE-BRAIN] Answer%s: model %s, thinking %s, %d passages, first word %s, first sentence %s, "
                 "%d sentences, %d characters, %d controller calls in %.1f s.",
                 " (interrupted)" if interrupted else " (stopped)" if stopped else "", model or "given", think,
                 len(passages),
                 "%.2f s" % first_token if first_token is not None else "-",
                 "%.2f s" % first_sentence if first_sentence is not None else "-",
                 sentences, len(text), len(calls_log), time.monotonic() - started)
        return text
    finally:
        _tell(speaker, "done", stopped)
