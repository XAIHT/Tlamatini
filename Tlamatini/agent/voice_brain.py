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

With the Multi-Turn box on, the turn goes through the ordinary operator chain instead
(Phase 3 adds the spoken summary there).

Design: "Start Voice Mode in Tlamatini", sections 7.1, 7.2 and 7.8.
"""
import logging
import os
import time

from . import voice_speakable as vs
from .input_origin import model_note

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
        "7. In this spoken conversation you have no tools. If the user asks you to act on the computer "
        "(files, commands, agents, the web), say in one short sentence that the Multi-Turn box must "
        "be on for that.\n"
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
        "7. En esta conversación hablada no tienes herramientas. Si la persona te pide actuar en la "
        "computadora (archivos, comandos, agentes, la web), di en una oración corta que para eso debe "
        "estar activada la casilla Multi-Turn.\n"
        "8. Si la persona cortó tu última respuesta, una nota al final dice qué alcanzó a escuchar; "
        "no lo repitas, salvo que te lo pida.\n"
        "9. Responde en el idioma del mensaje de la persona. {speaking}"
    ),
}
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
                  input_origins=(True,)):
    """The lean voice prompt: who she is, the spoken-style contract, the loaded context and,
    when the user cut her last answer short, what they heard of it (``cut``)."""
    lang = vs.language_of(language)
    with_name, without = WHO[lang]
    who = with_name.format(name=name) if name else without
    speaking = SPEAKING[lang][vs.language_of(heard or lang)] if input_origins and all(input_origins) else ""
    text = PROMPTS[lang].format(who=who, now=_now(lang, now), speaking=speaking).rstrip()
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
                   heard=None, now=None, input_origins=(True,)):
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
    prompt = system_prompt(name, language, passages, heard, now, cut=cut, input_origins=input_origins)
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
    passages = passages_from(rag_chain, question)
    messages = build_messages(question, name=name, language=language, history=chat_history,
                              passages=passages, heard=language, input_origins=input_origins)
    chunker = vs.SpeechChunker(language)
    parts, sentences = [], 0
    started = time.monotonic()
    first_token = first_sentence = None
    stopped = False
    _tell(speaker, "start")
    try:
        stream = llm.stream(messages, config={"callbacks": [Callbacks({"label": "voice answer"}, main=True)]})
        try:
            for chunk in stream:
                if run_epoch is not None and is_run_cancelled(user_id, run_epoch):
                    stopped = True
                    break
                if _interrupted(speaker):
                    stopped = True         # the user talked over her: stop writing
                    break
                piece = _text_of(chunk)
                if not piece:
                    continue
                if first_token is None:
                    first_token = time.monotonic() - started
                parts.append(piece)
                for sentence in chunker.feed(piece):
                    sentences += 1
                    if first_sentence is None:
                        first_sentence = time.monotonic() - started
                    _tell(speaker, "say", sentence)
        except GenerationCancelledException:
            stopped = True
        finally:
            close = getattr(stream, "close", None)
            if callable(close):
                close()
        if not stopped:
            for sentence in chunker.finish():
                sentences += 1
                if first_sentence is None:
                    first_sentence = time.monotonic() - started
                _tell(speaker, "say", sentence)
        text = "".join(parts).strip()
        interrupted = _interrupted(speaker)
        if interrupted:
            stopped = True
            text = _heard(speaker, text, language)     # saved as what was really heard
        elif not text:
            text = _say((STOPPED if stopped else EMPTY)[language], name)
            if not stopped:
                _tell(speaker, "say", vs.Sentence(text, vs.pronounce(text, language)))
        log.info("[VOICE-BRAIN] Answer%s: model %s, thinking %s, %d passages, first word %s, first sentence %s, "
                 "%d sentences, %d characters in %.1f s.",
                 " (interrupted)" if interrupted else " (stopped)" if stopped else "", model or "given", think,
                 len(passages),
                 "%.2f s" % first_token if first_token is not None else "-",
                 "%.2f s" % first_sentence if first_sentence is not None else "-",
                 sentences, len(text), time.monotonic() - started)
        return text
    finally:
        _tell(speaker, "done", stopped)
