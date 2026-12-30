# Tlamatini Author Banner — Angela López Mendoza · @angelahack1
"""The typed chat tool of Tlachihuani-Controller: she explains and controls Tlachihuani.

The model writes the whole job as ``steps``, one per line. They are checked here with the SAME
parser the agent uses (``agents/tlachihuani_controller/tlachihuani_steps.py``, loaded by path), so
a mistake comes back as a refusal it can correct before anything has run.

Three things are decided here and never by the model: who asks and from where (chat or phone),
which steps need Proceed / Deny (only while Ask Execs is on), and the ticket that tells the agent so.
The ticket is sealed with a key that only this Tlamatini and the agents it starts know, and it is
only good for these exact steps.

The tool appears by itself when a message is about Tlachihuani, in Compact mode and without
Multi-Turn too; in any other message it uses no space (``concerns_tlachihuani``).
"""

from __future__ import annotations

import base64
import contextlib
import hashlib
import hmac
import importlib.util
import json
import logging
import os
import re
import time
from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List

log = logging.getLogger(__name__)

TOOL_NAME = "chat_agent_tlachihuani_controller"
TEMPLATE = "tlachihuani_controller"
DISPLAY = "Tlachihuani-Controller"
TICKET_SECONDS = 1800
CHAT_WAIT_SECONDS = 12

_STEPS_HELP = (
    "The whole job, one step per line, in order. Steps: 'guide TOPIC' (start, phone, signs, "
    "gestures = several signs in order that do an action, windows, teach = HandGI learns a NEW SIGN of the person, camera, "
    "flows, downloads, services, new) | 'find WORDS' | 'list abilities' | 'status' or 'status phone|"
    "handgi|flows|services' | 'check phone' | 'connect phone' | 'start handgi' (or stop, restart; also "
    "remote-controller, jobs, flow pills, services) | 'hand control on' | 'open handgi signs|camera|try' | "
    "'open xt xaiht.org' | 'list signs|gestures|flows|runs|actions' | 'set sign Open hand = Page Down' | "
    "'sign Open hand on' | 'gesture NAME on' | 'practice NAME' | 'open flow PATH' | 'run flow NAME' | 'stop run 1' | "
    "'read log 40' | 'do ABILITY {json}'. "
    "New gesture: 'new gesture NAME = close window', then 'stage 1: right open hand', 'stage 2: right closed fist, "
    "finish', then 'save gesture'. New flow pill: 'new pill NAME', then 'ask person: QUESTION', "
    "'prompt: TEXT with {{last_output}}', 'wait 5', then 'save pill'. "
    "Condition: 'if phone.state == missing: connect phone'."
)

# The one line of the system prompt, only in a request that has this tool.
PROMPT_RULE = (
    f"**TLACHIHUANI**: For any question or request about Tlachihuani, XT, HandGI, hand signs or gestures, Flow Pills, or using "
    f"Tlamatini from a phone (Tlamatini-RC, Remote-Controller, xaiht.org), call `{TOOL_NAME}` FIRST: 'guide TOPIC' or 'find WORDS' "
    "to answer, or the steps that do it. Answer only with what it says and never invent a button, menu or setting. When the user "
    "must do something, give ONE instruction at a time, in simple words. Do ONLY what the NEWEST message asks: "
    "an older request is over, also when it has no answer, so never run it, finish it or repeat it by yourself. For this chat "
    "page itself use `chat_agent_tlamatini_controller`."
)

# (name, type, default, what the model reads).
_FIELDS = (
    ("steps", str, "", _STEPS_HELP),
    ("language", str, "", "en or es: the language of the user, for the guides."),
    ("stop_on_error", bool, True, "false = go on with the next steps after one fails."),
)
_STEPS_ALIASES = ("request", "input", "script", "commands", "instructions", "step", "__arg1")

# ── What is a message about Tlachihuani ───────────────────────────────────
# Typed or spoken, English or Spanish, with the names a transcript gets wrong.

_NAMES = re.compile(
    r"\b(?:t?[lk]?l?achi[hgjw]?u?[aei]?[hw]?u?an[iy]|tlachi\s?(?:wani|huani|guani|juani)|clachi\w*ani|"
    r"tlamatini[\s-]*r\.?\s?c\.?|remote[\s-]controll?er|control\s+remoto\s+de\s+tlamatini|"
    r"hand\s?-?\s?g\.?\s?[iy]\b\.?|hand\s?(?:gee|ji|jee)(?:\s?(?:i|eye))?|handg[iy]|"
    r"flow[\s-]?pills?|flujo[\s-]?pills?|\w+\.fpmt|fpmt|xrc_\w*)", re.IGNORECASE)
_TOPIC = re.compile(
    r"\bxt\b(?=.{0,40}\b(?:icon|tray|panel|window|services?|log|icono|bandeja|ventana|servicios?)\b)|"
    r"\b(?:open|start|close|launch|show|abre|abrir|inicia|cierra|muestra|in|en|on)\s+(?:the\s+|el\s+)?xt\b|"
    r"\bhand[\s-](?:signs?|gestures?|control|poses?|recognition)\b|\bgestures?\b(?!\s+(?:in|on)\s+(?:css|html|android|ios|a\s+phone))|"
    r"\bsigns?\b(?=.{0,30}\b(?:hand|fist|palm|thumb|claw|camera|volume)\b)|\b(?:hand|fist|palm|thumb|claw)s?\b(?=.{0,40}\b(?:signs?|camera|"
    r"volume|window|mute|page|tab)s?\b)|"
    r"\bgestos?\b|\bse[ñn]as?\b(?!\s+particulares)|\b(?:mano|pu[ñn]o|palma|pulgar|garra)s?\b(?=.{0,40}\b(?:c[aá]mara|volumen|ventana|p[aá]gina|"
    r"pesta[ñn]a|silencia\w*)s?\b)|"
    r"\b(?:volumen|ventana|p[aá]gina|pesta[ñn]a|volume|window|mute|tab)s?\b.{0,40}\b(?:con|with)\s+"
    r"(?:(?:el|la|los|las|mis?|una?|dos|ambas|ambos|my|the|a|two|both)\s+){0,2}"
    r"(?:pu[ñn]o|palma|pulgar(?:es)?|garra|mano|fist|palm|thumb|claw|hand)s?\b|"
    r"\b(?:connect|link|pair|set\s*up|use|control|access|reach|conect\w*|vincul\w*|enlaz\w*|usar?|control\w*|acced\w*|entr\w*)\b.{0,50}"
    r"\b(?:phone|cell\s?(?:phone)?|smart\s?phone|mobile|android|iphone|tel[eé]fono|celular|m[oó]vil)\b|"
    r"\b(?:phone|cell\s?(?:phone)?|mobile|tel[eé]fono|celular|m[oó]vil)\b.{0,50}\b(?:connect\w*|link\w*|pair\w*|key|remote|offline|online|"
    r"conect\w*|vincul\w*|llave|remot\w*|desconect\w*|sin\s+conexi[oó]n)\b|"
    r"\bxaiht\.org\b.{0,60}\b(?:key|connect\w*|computer|phone|account|online|offline|llave|conect\w*|computadora|tel[eé]fono|cuenta)\b|"
    r"\b(?:key|connect\w*|llave|conect\w*)\b.{0,60}\bxaiht\.org\b", re.IGNORECASE)
# The main page of Tlamatini has a menu entry with this name; opening THAT is Tlamatini-Controller's work.
_FOLLOWS = re.compile(
    r"^\W*(?:(?:hey|ok|okay|yes|yeah|yep|sure|no|not\s+yet|done|ready|next|continue|go(?:\s+(?:on|ahead))?|do\s+it|and|then|now|what|which|how|why|"
    r"where|it|that|this|try|again|i|same|please|s[ií]|claro|dale|adelante|hazlo|contin[uú]a|sigue|siguiente|listo|lista|ya|ahora|y|"
    r"qu[eé]|cu[aá]l|c[oó]mo|d[oó]nde|por|eso|ese|esa|otra|otro|no|todav[ií]a)\b.{0,160}|.{1,40})$", re.IGNORECASE | re.DOTALL)
_BROKEN = re.compile(r"\b(?:cannot|can(?:'|’)?t|unable|no\s+tool|don(?:'|’)?t\s+have|multi-?turn|no\s+puedo|no\s+tengo|paso\s+a\s+paso)\b", re.IGNORECASE)
_BUTTONS = re.compile(r"(?:→|->|»|\bclick\b|\bpress\b|\bpresiona\b|\bpulsa\b|\bhaz\s+clic\b|\bselect\b|\bopen\b|\babre\b|\*\*[^*]{2,60}\*\*)", re.IGNORECASE)
_DONE = re.compile(r"^\W*(?:(?:okay|ok|vale|claro)\W+)?(?:done|all\s+(?:done|set)|listo|lista|hecho)\b|\b(?:i(?:'|’)ve|i\s+have|i\s+just|i)\s+"
                   r"(?:just\s+|now\s+|already\s+)?(?:started|stopped|restarted|opened|closed|created|saved|switched|turned|connected|paused|set|ran|run)\b|"
                   r"\bhe\s+(?:iniciado|detenido|abierto|cerrado|creado|guardado|encendido|apagado|conectado|pausado)\b|"
                   r"\b(?:inici|cre|guard|conect|paus|cerr|detuv|abr|encend|apagu)(?:é|í|e)\b", re.IGNORECASE)


# The words the user really wrote in this request. The text a model receives also carries loaded
# documents, and a document that talks about hand signs is not a request about HandGI.
_ASKED: ContextVar[str] = ContextVar("tlachihuani_controller_asked", default="")
_OWN_FILES = re.compile(r"\b(?:flow|pill|gesture|sign)s?\s+files?\b|\b(?:archivos?|ficheros?)\s+(?:de\s+(?:el\s+|la\s+)?|del\s+)?"
                        r"(?:flujos?|p[ií]ldoras?|gestos?|se[ñn]as?)\b|\b(?:run|ejecuta\w*|corre)\b(?=.{0,40}\b(?:flow|pill|flujo|p[ií]ldora))|"
                        r"\bxaiht\.org\b|\b(?:xt|tlachihuani)\s+log\b|\bremote-controller\b", re.IGNORECASE)


@contextlib.contextmanager
def asked_by_user(question: Any):
    """Remember the user's own words while this request runs."""
    token = _ASKED.set(question if isinstance(question, str) else "")
    try:
        yield
    finally:
        _ASKED.reset(token)


def asked_now() -> str:
    return _ASKED.get()


def touches_only_tlachihuani(question: Any) -> bool:
    """True when a request about Tlachihuani names no other file, folder or command of the computer."""
    from .tlamatini_controller_tool import _BEYOND_PANEL
    return is_tlachihuani_request(question) and not _BEYOND_PANEL.search(_OWN_FILES.sub(" ", question))


def is_tlachihuani_request(question: Any) -> bool:
    """A message that names Tlachihuani, one of its parts, or what only it does."""
    return isinstance(question, str) and bool(_NAMES.search(question) or _TOPIC.search(question[:4000]))


def _text_of(message: Any) -> str:
    content = message.get("content", "") if isinstance(message, dict) else getattr(message, "content", message)
    if isinstance(content, (list, tuple)):
        content = " ".join(str(part.get("text", "") if isinstance(part, dict) else part) for part in content)
    return str(content or "")


def concerns_tlachihuani(question: Any, history: Any = ()) -> bool:
    """True for a message about Tlachihuani, and for a short "yes, do it" after one."""
    if not isinstance(question, str):
        return False
    if is_tlachihuani_request(question):
        return True
    if not _FOLLOWS.match(question.strip()):
        return False
    recent = list(history or [])[-2:]
    return any(_NAMES.search(_text_of(message)) for message in recent)


def correction(answer: Any, question: Any, again: bool = False) -> str:
    """What to tell a model that answered about Tlachihuani WITHOUT its tool. "" = the answer is fine.

    Without the tool it can only guess: it invents a button, says "I can't", or says "Done" with
    nothing done. A question back to the user is fine.
    """
    text = str(answer or "").strip()
    if not text or not is_tlachihuani_request(question):
        return ""
    if _BROKEN.search(text):
        problem = "Your last answer is wrong: you CAN do this now, with Multi-Turn on or off."
    elif _DONE.search(text):
        problem = "Nothing has happened yet: you said it was done without calling the tool."
    elif not again and _BUTTONS.search(text) and not text.rstrip(" *_)\"'»\n").endswith("?"):
        problem = "You described Tlachihuani from memory, and its real buttons may be different."
    else:
        return ""
    return (f"{problem} Call the tool {TOOL_NAME} now. For a question, use the step 'guide TOPIC' (or 'find WORDS') and answer only with "
            "what it says. For something to do, write the steps that do it, or 'list abilities' if you are not sure. Then answer in the "
            "user's language, in few and simple words, only with what the result says.")


# ── The call ──────────────────────────────────────────────────────────────

_steps_module: Any = None


class ArgError(ValueError):
    """The request cannot run as written."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code, self.message = code, message


@dataclass
class Prepared:
    cfg: Dict[str, Any]
    request_text: str
    steps: List[Dict[str, Any]] = field(default_factory=list)


def _agent_folder() -> str:
    from .services.agent_paths import get_agents_root
    return os.path.join(str(get_agents_root()), TEMPLATE)


def steps_module() -> Any:
    """The agent's own step parser, loaded from the agents tree (source and frozen alike)."""
    global _steps_module
    if _steps_module is None:
        path = os.path.join(_agent_folder(), "tlachihuani_steps.py")
        module_spec = importlib.util.spec_from_file_location("tlachihuani_controller_steps", path)
        if module_spec is None or module_spec.loader is None:
            raise ImportError(f"cannot load {path}")
        module = importlib.util.module_from_spec(module_spec)
        module_spec.loader.exec_module(module)
        _steps_module = module
    return _steps_module


def _catalog() -> Dict[str, Any]:
    with open(os.path.join(_agent_folder(), "knowledge", "catalog.json"), "r", encoding="utf-8") as handle:
        return json.load(handle)


def build_args_model() -> Any:
    from pydantic import ConfigDict, Field, create_model
    fields = {name: (kind, Field(default=default, description=text)) for name, kind, default, text in _FIELDS}
    return create_model("TlachihuaniControllerArgs", __config__=ConfigDict(extra="forbid"), **fields)


def _plain(value: Any) -> str:
    """Models send lists and objects where a text is asked; read them for what they mean."""
    if isinstance(value, (list, tuple)) and all(isinstance(item, str) for item in value):
        return "\n".join(value)
    return json.dumps(value, ensure_ascii=False) if isinstance(value, (list, tuple, dict)) else str(value)


def tidy_input(raw: Dict[str, Any]) -> Dict[str, Any]:
    """Drop nulls, accept the other names of 'steps', and turn every text field into text."""
    given = {key: value for key, value in raw.items() if value is not None}
    for alias in _STEPS_ALIASES:
        if alias in given:
            text = given.pop(alias)
            if not given.get("steps"):
                given["steps"] = text
    for name, kind, _default, _text in _FIELDS:
        if kind is str and name in given and not isinstance(given[name], str):
            given[name] = _plain(given[name])
    return given


def prepare(raw: Dict[str, Any]) -> Prepared:
    """Check the request with the agent's parser and return the run's configuration."""
    module = steps_module()
    script = str(raw.get("steps") or "").strip()
    if not script:
        raise ArgError("no_steps", "Say what to do in 'steps', one step per line. " + _STEPS_HELP)
    # In a chat the user reads what to do in her answer, so the agent does not wait long for it.
    cfg: Dict[str, Any] = {"steps": script, "action": "run", "area": "", "name": "", "value": "",
                           "wait_for_person_seconds": CHAT_WAIT_SECONDS,
                           "language": str(raw.get("language") or "").strip()[:2].lower(),
                           "stop_on_error": bool(raw.get("stop_on_error", True))}
    try:
        steps = module.plan(cfg)
    except (module.StepError, module.ConditionError) as exc:
        raise ArgError("bad_step", f"{exc} Nothing was changed.") from None
    return Prepared(cfg, "\n".join(module.describe(step) for step in steps), steps)


# ── Permission and the ticket ─────────────────────────────────────────────

def _questions(steps: List[Dict[str, Any]], origin: str) -> List[Dict[str, Any]]:
    """The steps that need Proceed / Deny while Ask Execs is on: the ones marked A, wherever the request came from."""
    return steps_module().needs_permission(steps, _catalog(), origin)


def _permission(prepared: Prepared, origin: str) -> bool:
    """With Ask Execs on, show Proceed / Deny once for all the steps of this call that need it. True = they may run."""
    from .exec_permission import ask_if_enabled
    asked = _questions(prepared.steps, origin)
    if not asked:
        return False
    describe = steps_module().describe
    decision = ask_if_enabled({
        "tool_name": TOOL_NAME, "agent_display": DISPLAY, "kind": "Agent", "shell": "Tlachihuani",
        "program": "\n".join(f"{number}. {describe(step)}" for number, step in enumerate(asked, 1))[:1500],
        "parameters": prepared.request_text[:1500],
    })
    log.info("[TLACHIHUANI-CONTROLLER] permission for %d step(s): %s", len(asked), decision)
    if decision != "proceed":
        raise ArgError("denied", "The user did not give permission, so nothing was done. Do not try it again unless the user asks.")
    return True


def issue_ticket(steps: List[Dict[str, Any]], origin: str, approved: bool) -> str:
    """Tell the agent who asks, from where, and that these exact steps were approved."""
    from . import controller_hub
    token = controller_hub.ensure_ready()["token"]
    account = ""
    try:
        from .context_governor import current_user
        from django.contrib.auth import get_user_model
        user_id = current_user()
        if user_id is not None and str(user_id).isdigit():
            account = get_user_model().objects.values_list("username", flat=True).get(pk=int(user_id))
    except Exception as exc:  # noqa: BLE001 - the phone check then speaks of "a Tlamatini account"
        log.debug("[TLACHIHUANI-CONTROLLER] the account name is not known: %s", exc)
    content = {"origin": origin, "account": account, "edition": "english", "approved": bool(approved),
               "steps": steps_module().fingerprint(steps), "until": time.time() + TICKET_SECONDS}
    body = base64.urlsafe_b64encode(json.dumps(content).encode("utf-8")).decode("ascii").rstrip("=")
    return body + "." + hmac.new(token.encode("utf-8"), body.encode("ascii"), hashlib.sha256).hexdigest()


def refusal(code: str, message: str, wrap_output: Callable[[Any], str]) -> str:
    """The standard JSON reply for a request that was refused before anything ran."""
    status = "denied" if code == "denied" else "refused"
    return wrap_output({
        "tool": TOOL_NAME, "status": status, "agent_status": status, "success": False, "code": code,
        "message": message, "retryable": code != "denied", "error_kind": "request",
    })


def tool_description(spec: Any) -> str:
    return f"{spec.purpose}\n\nExample: {spec.example_request}"


def tool_for_chat() -> Any:
    """The tool, to join a message about Tlachihuani; None when the user switched it off.

    Compact mode unticks every row by itself, so there an unticked row says nothing."""
    from .chat_agent_registry import WRAPPED_CHAT_AGENT_BY_TOOL_NAME
    from .global_state import global_state
    from .tools import _agent_status_key, _build_wrapped_chat_agent_tool, _compact_mode_active, _tool_status_key
    rows = (_tool_status_key("chat-agent-tlachihuani-controller"), _agent_status_key(DISPLAY))
    if not _compact_mode_active() and any(global_state.get_state(row, "enabled") != "enabled" for row in rows):
        return None
    return _build_wrapped_chat_agent_tool(WRAPPED_CHAT_AGENT_BY_TOOL_NAME[TOOL_NAME])


def build_tool(spec: Any, launch: Callable[..., str], wrap_output: Callable[[Any], str]) -> Any:
    """The tool the model binds.  ``launch`` is ``tools._launch_wrapped_chat_agent``."""
    from langchain_core.tools import StructuredTool

    class ControllerTool(StructuredTool):
        """A StructuredTool that reads what a model meant before it checks the types."""

        def _parse_input(self, tool_input, *args, **kwargs):  # noqa: ANN001
            if isinstance(tool_input, str):
                tool_input = {"steps": tool_input}
            if isinstance(tool_input, dict):
                tool_input = tidy_input(tool_input)
            return super()._parse_input(tool_input, *args, **kwargs)

    def _run(**kwargs: Any) -> str:
        from .exec_permission import request_origin
        try:
            prepared = prepare(kwargs)
            origin = request_origin() or "flow"
            approved = _permission(prepared, origin) if origin != "flow" else False
            prepared.cfg["ticket"] = issue_ticket(prepared.steps, origin, approved)
        except ArgError as exc:
            return refusal(exc.code, exc.message, wrap_output)
        except Exception as exc:  # noqa: BLE001
            log.exception("[TLACHIHUANI-CONTROLLER] the request could not be prepared")
            return refusal("bad_arguments", f"The steps could not be read: {exc}", wrap_output)
        return launch(spec, prepared.request_text, config_overrides=prepared.cfg)

    def _on_validation_error(error: Any) -> str:
        problems = []
        try:
            for item in error.errors():
                where = ".".join(str(part) for part in item.get("loc", ())) or "arguments"
                problems.append(f"{where}: {item.get('msg', 'invalid')}")
        except Exception:  # noqa: BLE001
            problems.append(str(error)[:300])
        return refusal("bad_argument", "These arguments are not valid - " + "; ".join(problems[:6]) + ". " + _STEPS_HELP, wrap_output)

    return ControllerTool.from_function(
        func=_run, name=spec.tool_name, description=tool_description(spec),
        args_schema=build_args_model(), handle_validation_error=_on_validation_error,
    )
