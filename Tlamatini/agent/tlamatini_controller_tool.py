# Tlamatini Author Banner — Angela López Mendoza · @angelahack1
"""The typed chat tool of Tlamatini-Controller: she operates her own main panel.

The model writes the whole job as ``steps``, one per line, with conditions inside the steps, so a
request such as "turn Multi-Turn on, read the Usage credits and, if there are more than 100, change
the Chained reasoning model" is ONE call.  That is what makes it work with Multi-Turn off too.

Nothing here touches the page.  The steps are checked with the SAME parser the agent uses
(``agents/tlamatini_controller/controller_steps.py``, loaded by path so there is one definition),
and a mistake comes back to the model as a refusal it can correct before anything has run.
The page and the account are decided by the server (``tools._launch_wrapped_chat_agent`` puts the
caller's ticket in the run), never by the model, so this tool has no "user" argument.
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import unicodedata
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List

TOOL_NAME = "chat_agent_tlamatini_controller"
TEMPLATE = "tlamatini_controller"

_STEPS_HELP = (
    "The whole job, one step per line, in order. Steps: "
    "'set checkbox Multi-Turn = on' (or off, toggle) | 'read checkbox ACPX' | 'read usage' | "
    "'set model Chained reasoning = the-model-name' | 'read model Chained reasoning' | "
    "'open menu Config > Models' (any menu entry) | 'set field LABEL = VALUE' | 'press BUTTON' | "
    "'read dialog' | 'close dialog' | 'set context directory = PATH' | 'send message TEXT' | "
    "'wait 5' | 'read state' | 'list controls'. "
    "Condition: 'if usage.credits_available > 100 then set model Chained reasoning = NAME'."
)

# (name, type, default, what the model reads).  Short on purpose: this schema travels with every
# request, in Compact mode too.
_FIELDS = (
    ("steps", str, "", _STEPS_HELP),
    ("action", str, "", "Only for one single action without 'steps': set_checkbox, get_checkbox, "
                        "open_menu, set_model, get_model, read_usage, set_field, press, read_dialog, "
                        "close_dialog, get_state, list_controls, set_context, send_message."),
    ("name", str, "", "With 'action': the checkbox, menu entry, model setting, field or button."),
    ("value", str, "", "With 'action': on, off, the model name, the text or the path."),
    ("stop_on_error", bool, True, "false = go on with the next steps after one fails."),
)

# Names a model sometimes uses for the script; all of them mean "steps".
_STEPS_ALIASES = ("request", "input", "script", "commands", "instructions", "__arg1")

# ── Requests about her own page ───────────────────────────────────────────
# Typed or spoken, English or Spanish, with the names a transcript gets wrong ("multi-tone").
# rag/interface.py lets these requests through with Multi-Turn off; the voice lane and the
# executor use them to notice an answer that says "I can't" about something she can do.

_PANEL_ACTION = re.compile(
    r"\b(?:(?:de|re)?activat\w*|(?:en|dis)abl\w*|(?:un)?tick\w*|(?:un)?check|turn|switch|toggle|set|put|open|show|"
    r"close|click|press|push|select|choose|pick|change|use|read|look|see|get|tell|reload|reset|"
    r"control|operate|save|cancel|hide|fill|type|send|clear|call|try|start|stop|launch|bring|give|need|want|"
    r"leave|add|run|make|go|dismiss|load|unload|empty|refresh|reconnect|restore|drop|dock|undock|resize|move|mute|"
    r"c[aá]rg\w*|vac[ií]\w*|actualiz\w*|refresc\w*|reconect\w*|restaur(?:a|e|ar|as|es|arl[oa]|al[oa])|muev\w*|silenci\w*|"
    r"(?:des)?act[ií]v[ae]\w*|(?:des)?m[aá]r(?:ca|que)\w*|enciend\w*|apag\w*|pon\w*|[aá]br[ei]\w*|ci[eé]rr\w*|p[uú]ls\w*|"
    r"presion\w*|haz|elig\w*|escog\w*|seleccion\w*|cambi\w*|[uú]s[ae]\w*|l[eé]e\w*|m[ií]r\w*|rev[ií]s\w*|"
    r"consult\w*|muestr\w*|dime|recarg\w*|restablec\w*|control[ae]\w*|oper[ae]\w*|gu[aá]rd\w*|canc[eé]l\w*|oc[uú]lt\w*|"
    r"ll[eé]n\w*|escr[ií]b\w*|env[ií]\w*|limpi\w*|llam\w*|quier\w*|necesit\w*|quit\w*|deja\w*|borr\w*|desconect\w*|log|sign)\b", re.IGNORECASE)
_PANEL_PLACE = re.compile(
    r"\b(?:check\s?box(?:es)?|tool\s?bar|menus?|multi[- ]?(?:turns?|tone|term|tern|town)|exec(?:ution)?\s+report|"
    r"ask\s+exec(?:ute|ution)?s?|compact\s+mode|self[- ]modify|live\s+editor|step[- ]by[- ]step\s+(?:box|mode)|"
    r"usage\s+(?:credits?|dialog|window)|chained\s+reasoning|voice\s+mode|access\s+keys?\s+wizard|"
    r"dialog(?:ue)?s?|agentic\s+control\s+panel|prompt\s+flow\s+panel|(?:l?tlamatini|llamatini)[- ]controller|"
    r"controller\s+agent|your\s+controller|"
    r"configure\s+(?:agents?|mcps?|skills?)|(?:your|the|as|this|chat)\s+(?:\w+\s+)?context|(?:your|the)\s+canvas|(?:our|my|the|this)\s+(?:chat|(?:chat\s+)?history|conversation)|"
    r"your\s+(?:own\s+)?(?:avatar|terminals?|(?:chat\s+)?history|chat|message\s+box|tool\s?bar)|"
    r"configurar\s+(?:agentes?|mcps?|skills?|habilidades)|(?:tu|el|como|este)\s+(?:\w+\s+)?contexto|(?:tu|el)\s+canvas|(?:nuestro|mi|el|este|la|nuestra)\s+(?:chat|historial|conversaci[oó]n)|"
    r"tus?\s+(?:propi[ao]\s+)?(?:avatar|terminal(?:es)?|historial|chat|cuadro\s+de\s+mensajes?)|"
    r"(?:config|about|views?|panels?|external|db|context|usage)\s+(?:menu|dialog|panel|window|entry)|"
    r"your\s+(?:own\s+)?(?:usage|credits?|settings?|config\w*|gui|interface|page|screen|window|panels?|buttons?|"
    r"(?:\w+\s+){0,2}models?)|"
    r"casillas?|barra\s+de\s+herramientas|modo\s+compacto|modo\s+de\s+voz|editor\s+en\s+vivo|"
    r"razonamiento\s+encadenado|asistente\s+de\s+claves|"
    r"tus?\s+(?:propi[ao]s?\s+)?(?:uso|cr[eé]ditos?|modelos?|ajustes|config\w*|interfaz|p[aá]gina|pantalla|ventana|"
    r"panel(?:es)?|bot(?:[oó]n|ones)|controlador))\b|\bmen[uú](?:s|es)?\b|\bdi[aá]logos?\b|"
    r"^\W*(?:(?:l?tlamatini|llamatini)\W+)?(?:please\s+|por\s+favor\W+)?(?:open|abre)\s+(?:the\s+|your\s+|el\s+|la\s+|tu\s+)?"
    r"(?:config|about|views?|panels?|external|usage|models?|contacts?|db|uso|modelos|contactos|vistas|paneles)\W*$|"
    r"\b(?:(?:de|re)?activate|enable|disable|(?:un)?tick|(?:un)?check|(?:turn|switch)\s+(?:on|off)|(?:turn|switch|put)|"
    r"(?:des)?act[ií]va\w*|(?:des)?m[aá]rca\w*|enciende\w*|apaga\w*)\s+(?:\w+\s+){0,3}"
    r"(?:acpx|step[- ]by[- ]step|paso\s+a\s+paso|internet)\b|"
    # The whole request is one of her menu buttons: "Reconnect.", "Reconéctate, por favor", "Log out".
    r"^\W*(?:(?:l?tlamatini|llamatini)\W+)?(?:(?:please|now|por\s+favor|ahora)\W+)?"
    r"(?:reconnect|recon[eé]ct\w*|log\s*(?:me\s+)?out|sign\s+(?:me\s+)?out|cierra\s+(?:mi|la|tu)\s+sesi[oó]n)"
    r"(?:\W+(?:please|now|again|yourself|por\s+favor|ahora|otra\s+vez))?\W*$", re.IGNORECASE)
# Entries of her menus whose own names mention a file, and model names with a slash.
_PANEL_NAMES = re.compile(
    r"\bset\s+(?:directory|file)\s+as\s+context\b|\bview\s+context\s+director\w+(?:\s+in\s+canvas)?|"
    r"\b(?:set\s+)?file\s+type\s+omissions\b|"
    r"\b(?:directorio|carpeta|archivo)\s+como\s+contexto\b|\bver\s+(?:el\s+)?directorio\s+de\s+contexto\b|"
    r"\bomisiones?\s+(?:de|por)\s+tipos?\s+de\s+archivo\b|"
    r"\b[\w.-]{2,}(?:/[\w.-]+)?:[\w.-]+", re.IGNORECASE)
_BEYOND_PANEL = re.compile(
    r"[\\/]|\.[a-z][a-z0-9]{1,4}\b|"
    r"\b(?:files?|folders?|director(?:y|ies)|paths?|disks?|drives?|logs?|documents?|downloads?|desktop|"
    r"scripts?|commands?|delete|remove|erase|execute|run|install|"
    r"archivos?|ficheros?|carpetas?|directorios?|rutas?|discos?|documentos?|descargas?|escritorio|registros?|"
    r"comandos?|borra\w*|elimina\w*|ejecuta\w*|corre|instala\w*)\b", re.IGNORECASE)
# She is called by name, or the user says yes to what she just offered.
_ADDRESSED = re.compile(
    r"^\W*(?:(?:hey|hi|hello|ok|okay|please|oye|hola|por\s+favor)\W+)?(?:t?lamatini|llamatini)\b|"
    r"^\W*(?:yes|yeah|yep|sure|ok|okay|go\s+(?:ahead|on)|do\s+it|please\s+do|continue|no|not\s+(?:now|yet)|"
    r"s[ií]|claro|dale|adelante|hazlo|contin[uú]a|de\s+acuerdo)\b.{0,80}$", re.IGNORECASE | re.DOTALL)

# "ACPX off", "Internet on": a box and its state, with no verb at all.
_BOX_STATE = re.compile(
    r"\b(?:acpx|internet|paso\s+a\s+paso|step[- ]by[- ]step)\W+(?:\w+\s+)?"
    r"(?:on|off|encendid[oa]|apagad[oa]|activad[oa]|desactivad[oa])\W*$", re.IGNORECASE)
# "Now please ..." before the verb of an order.
_LEAD_IN = re.compile(
    r"^\W*(?:(?:please|now|then|and|also|again|so|ok|okay|just|i|we|let(?:'|’)?s|next|first|finally|"
    r"por|favor|ahora|luego|despu[eé]s|y|tambi[eé]n|otra|vez|entonces|ya|primero|vuelve|a)\b\W*)*", re.IGNORECASE)

# "Close it", "turn that off again", "ciérralo": a short order that points at what is on the page.
_POINTS_AT_IT = re.compile(
    r"^\W*(?:(?:close|open|hide|dismiss|cancel|save|undo|reset|(?:un)?tick|(?:un)?check|(?:de|re)?activate|enable|disable|"
    r"toggle|switch|turn|put|set|press|click|leave|move|show)\s+(?:(?:on|off|up|down)\s+)?"
    r"(?:it|that|this|them|those|these|both|everything|all|the\s+(?:window|same|other|last))\b|"
    r"(?:c[ií]?[eé]?rr|[aá]br|ap[aá]g|enci[eé]nd|m[aá]rqu|m[aá]rc|desm[aá]rc|act[ií]v|desact[ií]v|gu[aá]rd|canc[eé]l|"
    r"oc[uú]lt|qu[ií]t|mu[eé]str|c[aá]mbi|p[oó]n|p[uú]ls)\w{0,3}l[oa]s?\b).{0,40}$", re.IGNORECASE | re.DOTALL)

# Orders whose first verb only asks for information: an answer in words may be all they need.
_ONLY_TELLS = re.compile(
    r"(?:tell|read|give|get|look|see|need|want|make|use|run|call|type|send|add|try|bring|leave|"
    r"dime|l[eé]e\w*|m[ií]r\w*|rev[ií]s\w*|consult\w*|us[ae]\w*|quier\w*|necesit\w*|escr[ií]b\w*|env[ií]\w*|llam\w*)\b",
    re.IGNORECASE)

_CANNOT = re.compile(
    r"\b(?:can(?:'|’)?t|cannot|can\s+not|unable|not\s+able|don(?:'|’)?t\s+have|do\s+not\s+have|have\s+no|"
    r"no\s+(?:tools?|hands|access|way)|(?:needs?|has|have|must)\s+(?:to\s+)?be\s+(?:on|ticked|checked|enabled|switched|"
    r"turned|active)|(?:only|once)\s+(?:when|if|after)?\s*(?:the\s+)?multi|"
    r"no\s+(?:puedo|tengo|me\s+es\s+posible)|(?:debe|tiene\s+que|necesita)\s+estar)\b", re.IGNORECASE)
_DO_IT_YOURSELF = re.compile(
    r"\b(?:you\s+(?:can|need\s+to|should|have\s+to|must)|please|just)\s+(?:\w+\s+)?"
    r"(?:click|tick|untick|check|uncheck|open|press|select|turn|switch|go\s+to|enable|activate)\b|"
    r"\b(?:puedes|debes|tienes\s+que)\s+(?:hacer\s+clic|marcar|desmarcar|abrir|pulsar|elegir|activar|ir\s+a)\b",
    re.IGNORECASE)
_CLAIMS_DONE = re.compile(
    r"\b(?:i(?:'|’)ve|i\s+have|i\s+just|i)\s+(?:just\s+|now\s+|already\s+)?(?:turned|switched|ticked|unticked|checked|"
    r"unchecked|opened|closed|set|changed|activated|deactivated|enabled|disabled|pressed|clicked|selected)\b|"
    r"^\W*(?:done|all\s+done|all\s+set|listo|hecho|closed|opened|ticked|unticked|changed|saved|activated|deactivated|"
    r"enabled|disabled|turned|switched|cerrad[oa]|abiert[oa]|marcad[oa]|desmarcad[oa]|cambiad[oa]|guardad[oa]|"
    r"(?:des)?activad[oa]|encendid[oa]|apagad[oa])\b|"
    r"\b(?:is|are)\s+(?:now\s+|already\s+)?(?:on|off|open|closed|shut|ticked|unticked|enabled|disabled|gone|hidden|shown|visible|cleared|empty|saved|changed|reset|back)\b|"
    r"\best[aá]n?\s+(?:ya\s+|ahora\s+)?(?:abiert|cerrad|marcad|desmarcad|activad|desactivad|encendid|apagad|ocult|borrad|limpi|guardad|cambiad)[oa]s?\b|"
    r"\b(?:ya\s+)?(?:activ|desactiv|marqu|desmarqu|encend|apagu|abr|cerr|cambi|pulsé|presion|seleccion)(?:é|í|ié)\b|"
    r"\bhe\s+(?:activado|desactivado|marcado|desmarcado|encendido|apagado|abierto|cerrado|cambiado|pulsado)\b",
    re.IGNORECASE)
# "Listo, the dialog is closed": her own answer names the page, whatever the request looked like.
_SAYS_DONE = re.compile(
    r"(?:^|[.!:\n])\W*(?:(?:okay|ok|vale|claro)\W+)?(?:done|all\s+(?:done|set)|listo|lista|hecho)\b"
    r"[^.!?\n]{0,200}?\b(?:canvas|lienzo|chat|history|historial|context|contexto|check\s?box|box|casilla|toolbar|barra|"
    r"menus?|men[uú]s?|dialogs?|dialogues?|di[aá]logos?|windows?|ventanas?|panels?|paneles|avatar|terminals?|terminales|"
    r"models?|modelos?|usage|uso|config|multi-?\s?turn|acpx|compact|self-?\s?modify|step[- ]by[- ]step|"
    r"paso\s+a\s+paso|exec\s+report|ask\s+execs|agents?|agentes?|settings?|ajustes?)\b", re.IGNORECASE)
_ASKS_HOW = re.compile(
    r"^\W*(?:(?:l?tlamatini|llamatini)\W+)?(?:how|what|why|where|when|which|who|explain|describe|"
    r"c[oó]mo|qu[eé]|por\s+qu[eé]|d[oó]nde|cu[aá]ndo|cu[aá]l|explica\w*|describe)\b", re.IGNORECASE)


def _unaccented(text: str) -> str:
    """The text without accents: "Reconéctate" must match the same verb as "reconectar"."""
    return "".join(c for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c))


def is_panel_request(question: Any) -> bool:
    """Recognize a request about the controls of Tlamatini's own chat page."""
    return isinstance(question, str) and bool(_PANEL_ACTION.search(_unaccented(question)) and _PANEL_PLACE.search(question))


def touches_only_the_panel(question: Any) -> bool:
    """True when a panel request names nothing outside the chat page, such as a file or a command."""
    return is_panel_request(question) and not _BEYOND_PANEL.search(_PANEL_NAMES.sub(' ', question))


def speaks_to_her(question: Any) -> bool:
    """True for "Tlamatini, ..." and for a short yes or no to what she just offered."""
    return isinstance(question, str) and bool(_ADDRESSED.search(question))


def is_an_order(question: Any) -> bool:
    """True for anything she can be told to do to her page: it names a control, or starts with the verb.

    The one-shot check of a prompt's shape lets these through; without it "Tick ESPHomer again"
    was answered "Please rephrase your input" and never reached her.
    """
    if not isinstance(question, str):
        return False
    text = _unaccented(question)
    lead = _LEAD_IN.match(text)
    return bool(speaks_to_her(question) or _PANEL_PLACE.search(question) or _BOX_STATE.search(question)
                or _PANEL_ACTION.match(text, lead.end() if lead else 0))


def _without_lead_in(question: str) -> str:
    """The request from its first real word: no "Tlamatini", "please" or "now" in front."""
    text = re.sub(r"^\W*(?:t?lamatini|llamatini)\W+", "", question, flags=re.IGNORECASE)
    lead = _LEAD_IN.match(text)
    return text[lead.end() if lead else 0:]


def concerns_the_page(question: Any) -> bool:
    """A request that names a part of her page, or a short "close it" that points at one.

    No verb is needed: a transcript can spoil it ("Hyde your canvas").
    """
    return isinstance(question, str) and bool(
        _PANEL_PLACE.search(question) or _POINTS_AT_IT.search(_without_lead_in(question)))


def _orders_a_change(question: str) -> bool:
    text = _without_lead_in(question)
    return bool((_PANEL_ACTION.match(_unaccented(text)) or _POINTS_AT_IT.search(text)) and not _ONLY_TELLS.match(text))


def correction(answer: Any, question: Any, again: bool = False) -> str:
    """What to tell a model that answered a request about the page WITHOUT calling the tool.

    "" = the answer is fine.  Three wrong answers exist: "I can't, Multi-Turn must be on",
    "Done, it is on" when nothing ran, and any other reply to an ORDER that ran nothing: spoken
    "Close that dialog" was once answered "Closed, Angela" with the dialog still open.  The
    caller asks while no tool has run; ``again`` = it already asked, so only a reply that is
    plainly untrue counts.
    """
    text = str(answer or "")
    if not text.strip():
        return ""           # the caller handles an empty reply
    # "My controller can't reach that", said without trying it, is wrong whatever the words were.
    blames_the_tool = bool(_CANNOT.search(text) and re.search(r"\bcontrol(?:ler|ador)\b", text, re.IGNORECASE))
    how = isinstance(question, str) and bool(_ASKS_HOW.search(question))
    # Speech recognition writes "Sierra ese diálogo" for "Cierra ese diálogo", so the request may not
    # look like one about the page; "Done, the dialog is closed" with no tool call is untrue anyway.
    invents_it = bool(not how and _SAYS_DONE.search(text))
    if not (blames_the_tool or invents_it or concerns_the_page(question)):
        return ""
    if _CANNOT.search(text) or (not how and _DO_IT_YOURSELF.search(text)):
        problem = "Your last answer is wrong: you CAN do this now, with Multi-Turn on or off."
    elif invents_it or (not how and _CLAIMS_DONE.search(text)):
        problem = "Nothing has happened on the page yet: you said it was done without calling the tool."
    elif (not how and not again and _orders_a_change(question)
          and not text.rstrip(" *_)\"'»\n").endswith("?")):
        problem = "You have not called the tool, so nothing has happened on the page."
    else:
        return ""
    return (f"{problem} Call the tool {TOOL_NAME} now, with one step per line in 'steps', to do what the user "
            "asked. If you are not sure which control it is, use the step 'list controls' first. Do not ask the "
            "user to click anything. Then say in the user's language only what the "
            "result says was done. If the user only asked a question that needs no action, just answer it.")


# Steps that only look at the page.  (Reading Usage opens its window, so it is not one of them.)
_LOOKS = {"get_checkbox", "get_model", "read_dialog", "get_state", "list_controls", "wait_idle"}


def only_looks(args: Any) -> bool:
    """True when every step of this call only reads the page and changes nothing."""
    try:
        steps = prepare(tidy_input(dict(args or {}))).steps
    except Exception:  # noqa: BLE001 - a call that cannot be read is not judged
        return False
    return bool(steps) and all(step.get("do") in _LOOKS for step in steps)


def look_correction(answer: Any, question: Any) -> str:
    """She was told to change something, only looked at the page, and answers as if that were all.

    Spoken "show your canvas again" once ran only 'list controls', and she then said the canvas was
    back while it was still hidden.  A question back to the user is fine.
    """
    text = str(answer or "").rstrip(" *_)\"'»\n")
    if not text or text.endswith("?") or not _orders_a_change(question):
        return ""
    return (f"So far you only looked at the page; nothing has been changed. Call the tool {TOOL_NAME} now with the "
            "step that does what the user asked, even if you think it is already so: the result tells you. Then say "
            "in the user's language only what the result says. If the user asked for no change, just answer.")


_steps_module: Any = None


class ArgError(ValueError):
    """The request cannot run as written."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass
class Prepared:
    cfg: Dict[str, Any]
    request_text: str
    steps: List[Dict[str, Any]] = field(default_factory=list)


def steps_module() -> Any:
    """The agent's own step parser, loaded from the agents tree (source and frozen alike)."""
    global _steps_module
    if _steps_module is None:
        from .services.agent_paths import get_agents_root
        path = os.path.join(str(get_agents_root()), TEMPLATE, "controller_steps.py")
        module_spec = importlib.util.spec_from_file_location("tlamatini_controller_steps", path)
        if module_spec is None or module_spec.loader is None:
            raise ImportError(f"cannot load {path}")
        module = importlib.util.module_from_spec(module_spec)
        module_spec.loader.exec_module(module)
        _steps_module = module
    return _steps_module


def build_args_model() -> Any:
    from pydantic import ConfigDict, Field, create_model
    fields = {name: (kind, Field(default=default, description=text))
              for name, kind, default, text in _FIELDS}
    return create_model("TlamatiniControllerArgs", __config__=ConfigDict(extra="forbid"), **fields)


def _plain(value: Any) -> str:
    """Models send numbers, booleans and lists where a text is asked; read them for what they mean."""
    if isinstance(value, bool):
        return "on" if value else "off"
    if isinstance(value, (list, tuple)):
        if all(isinstance(item, str) for item in value):
            return "\n".join(value)
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, dict):
        return json.dumps(value, ensure_ascii=False)
    return str(value)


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
    action = module.slug(raw.get("action") or "")
    cfg: Dict[str, Any] = {"stop_on_error": bool(raw.get("stop_on_error", True))}
    if script:
        cfg.update(steps=script, action="run", name="", value="")
    elif action and action != "run":
        cfg.update(steps="", action=action, name=str(raw.get("name") or ""),
                   value=str(raw.get("value") or ""))
    else:
        raise ArgError("no_steps", "Say what to do in 'steps', one step per line. " + _STEPS_HELP)
    try:
        steps = module.plan(cfg)
    except (module.StepError, module.ConditionError) as exc:
        raise ArgError("bad_step", f"{exc} Nothing was changed. {_STEPS_HELP}") from None
    return Prepared(cfg, "\n".join(module.describe(step) for step in steps), steps)


def refusal(code: str, message: str, wrap_output: Callable[[Any], str]) -> str:
    """The standard JSON reply for a request that was refused before anything ran."""
    return wrap_output({
        "tool": TOOL_NAME, "status": "refused", "agent_status": "refused", "success": False,
        "code": code, "message": message, "retryable": True, "error_kind": "request",
    })


def tool_description(spec: Any) -> str:
    return f"{spec.purpose}\n\nExample: {spec.example_request}"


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
        try:
            prepared = prepare(kwargs)
        except ArgError as exc:
            return refusal(exc.code, exc.message, wrap_output)
        except Exception as exc:  # noqa: BLE001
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
        return refusal("bad_argument", "These arguments are not valid - " + "; ".join(problems[:6])
                       + ". " + _STEPS_HELP, wrap_output)

    return ControllerTool.from_function(
        func=_run,
        name=spec.tool_name,
        description=tool_description(spec),
        args_schema=build_args_model(),
        handle_validation_error=_on_validation_error,
    )
