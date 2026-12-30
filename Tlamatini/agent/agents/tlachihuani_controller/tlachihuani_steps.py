# ═══════════════════════════════════════════════════════════════════════════════
#   ✦  T L A M A T I N I  ✦   —   "one who knows"
#
#   Created by  Angela López Mendoza   ·   @angelahack1
#   Developer · Architect · Creator of Tlamatini
# ═══════════════════════════════════════════════════════════════════════════════
#   Tlamatini Author Banner — do not remove (releases scrub the name automatically)
"""The step language of Tlachihuani-Controller: parsing, conditions and variables.

Pure and stdlib-only.  The pool agent imports it as a flat sibling, and the chat door
(``agent/tlachihuani_controller_tool.py``) loads the same file by path, so a request is
understood the same way in both places.  Nothing here touches Tlachihuani.

Every line becomes one *ability* with its settings::

    start handgi                         -> handgi.start {}
    set sign Peace and love = Mute       -> handgi.sign.set {"sign": ..., "action": ...}
    do handgi.anything_new {"a": 1}      -> handgi.anything_new {"a": 1}

The last form is how an ability this file has never heard of is used.
"""

import base64
import hashlib
import json
import re

MAX_STEPS = 60
MAX_TEXT_CHARS = 20000

AREAS = ("phone", "handgi", "flows", "services", "xt", "downloads")
PARTS = ("tlachihuani", "jobs", "remote-controller", "handgi", "flow pills", "xt", "everything")
TOPICS = ("start", "phone", "signs", "gestures", "windows", "teach", "camera", "flows",
          "downloads", "services", "new")
HANDGI_PAGES = ("signs", "camera", "try", "expert")
XT_PAGES = ("panel", "services", "xaiht.org", "connect", "accounts", "remote-controller",
            "flow pills", "log", "file erasure")

_TOPIC_ALIASES = {
    "inicio": "start", "tlachihuani": "start", "xt": "start", "help": "start", "ayuda": "start", "basics": "start",
    "telefono": "phone", "teléfono": "phone", "celular": "phone", "movil": "phone", "móvil": "phone",
    "cellphone": "phone", "tlamatini-rc": "phone", "rc": "phone", "xaiht.org": "phone", "remote-controller": "phone",
    "remote controller": "phone", "key": "phone", "accounts": "phone",
    "sign": "signs", "señas": "signs", "senas": "signs", "signos": "signs", "seña": "signs", "statics": "signs",
    "gesture": "gestures", "gestos": "gestures", "gesto": "gestures", "dynamics": "gestures", "handgi": "gestures",
    "practice": "gestures", "window": "windows", "ventanas": "windows", "ventana": "windows", "alt+tab": "windows",
    "move window": "windows", "tabs": "windows", "enseñar": "teach", "ensenar": "teach", "teaching": "teach",
    "learn": "teach", "own signs": "teach", "camara": "camera", "cámara": "camera", "light": "camera", "noise": "camera",
    "flow": "flows", "flujos": "flows", "flujo": "flows", "flow pills": "flows", "flowpills": "flows", "pills": "flows",
    "pill": "flows", "pildoras": "flows", "píldoras": "flows", "descargas": "downloads", "download": "downloads",
    "torrenter": "downloads", "jobs": "downloads", "torrents": "downloads", "servicios": "services",
    "service": "services", "log": "services", "nuevo": "new", "news": "new", "whats new": "new", "novedades": "new",
}
_PART_ALIASES = {
    "tlachihuani service": "tlachihuani", "the service": "tlachihuani", "service": "tlachihuani", "primary": "tlachihuani",
    "torrenter": "jobs", "downloads": "jobs", "jobs host": "jobs", "tlachihuani.jobs": "jobs", "descargas": "jobs",
    "remote controller": "remote-controller", "remotecontroller": "remote-controller", "rc": "remote-controller",
    "tlamatini-rc": "remote-controller", "tlachihuani.remotecontroller": "remote-controller", "phone": "remote-controller",
    "hand gi": "handgi", "hand-gi": "handgi", "camera": "handgi", "hands": "handgi",
    "flowpills": "flow pills", "flow-pills": "flow pills", "flows": "flow pills", "pills": "flow pills",
    "tray": "xt", "xt tray": "xt", "panel": "xt", "all": "everything", "todo": "everything", "all services": "everything",
    "services": "everything", "servicios": "everything", "everything": "everything",
}
_AREA_ALIASES = {
    "remote-controller": "phone", "remote controller": "phone", "rc": "phone", "tlamatini-rc": "phone", "telefono": "phone",
    "teléfono": "phone", "xaiht.org": "phone", "accounts": "phone", "hand control": "handgi", "gestures": "handgi",
    "signs": "handgi", "camera": "handgi", "hand gi": "handgi", "flow pills": "flows", "flowpills": "flows",
    "pills": "flows", "runs": "flows", "service": "services", "servicios": "services", "jobs": "downloads",
    "torrenter": "downloads", "descargas": "downloads", "tray": "xt",
}
_HANDGI_PAGE_ALIASES = {"": "signs", "gestures": "signs", "statics": "signs", "dynamics": "signs", "settings": "signs",
                        "try it": "try", "test": "try", "last signs": "try", "expert view": "expert", "trainer": "expert",
                        "camara": "camera", "cámara": "camera"}
_XT_PAGE_ALIASES = {"": "panel", "show panel": "panel", "overview": "panel", "main": "panel", "service overview": "panel",
                    "xaiht": "xaiht.org", "link": "xaiht.org", "key": "connect", "connect…": "connect", "connect...": "connect",
                    "accounts…": "accounts", "accounts...": "accounts", "rc": "remote-controller", "runtime": "services",
                    "remote controller": "remote-controller", "flowpills": "flow pills", "flow-pills": "flow pills",
                    "see log": "log", "erasure": "file erasure"}

ON_WORDS = {"on", "true", "yes", "1", "enable", "enabled", "activate", "active", "resume", "si", "sí", "encender", "activar"}
OFF_WORDS = {"off", "false", "no", "0", "disable", "disabled", "deactivate", "inactive", "pause", "paused", "apagar", "desactivar"}

# A computer key, a password or a token never enters a step: it would stay in the chat and in the log.
_KEY = re.compile(r"xrc_[A-Za-z0-9_\-]{4,}")
_SECRET_NAME = re.compile(
    r"\bpass(?:word|wd|phrase)\b|\bsecret\b|\bapi[\s_-]*key\b|\bprivate[\s_-]*key\b|\btoken\b|\bcontraseña\b", re.IGNORECASE)
KEY_REFUSED = ("A computer key is private, so I never read, type or keep one. Paste it yourself in "
               "XT → Show panel → Services… → xaiht.org → Connect…. If it was written in a chat, create a new one.")


class StepError(ValueError):
    """The request cannot be understood or accepted; the message says what to change."""


class ConditionError(ValueError):
    """A condition names something that was never read, so it is neither true nor false."""


def mask(text):
    """The same text with every computer key hidden."""
    return _KEY.sub("xrc_…", str(text))


def clean(text):
    """Trim, and drop ONE pair of matching quotes around the whole text."""
    text = str(text if text is not None else "").strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "\"'`":
        return text[1:-1].strip()
    if len(text) >= 2 and text[0] in "“‘«" and text[-1] in "”’»":
        return text[1:-1].strip()
    return text


def slug(text):
    return re.sub(r"[^a-z0-9]+", "_", str(text or "").lower()).strip("_")


def switch_word(value):
    """'on' / 'off', or None when the word is not a clear answer."""
    if isinstance(value, bool):
        return "on" if value else "off"
    word = clean(value).lower()
    return "on" if word in ON_WORDS else "off" if word in OFF_WORDS else None


def _pick(text, known, aliases, what, where):
    text = reveal(text)
    word = re.sub(r"\s+", " ", clean(text).lower().rstrip(".")).strip()
    word = re.sub(r"^(?:the|el|la|los|las)\s+", "", word)
    word = aliases.get(word, word)
    if word not in known:
        raise StepError(f"{where}I don't know the {what} '{clean(text)}'. Use one of: {', '.join(known)}.")
    return word


# ── conditions ─────────────────────────────────────────────────────────────────

_OPERATORS = (
    (r"is\s+at\s+least|at\s+least|>=|≥", ">="), (r"is\s+at\s+most|at\s+most|<=|≤", "<="),
    (r"is\s+(?:greater|more|higher)\s+than|(?:greater|more|higher)\s+than|>", ">"),
    (r"is\s+(?:less|lower|fewer)\s+than|(?:less|lower|fewer)\s+than|<", "<"),
    (r"is\s+not|!=|<>|not\s+equals?", "!="), (r"contains|includes", "contains"), (r"==|=|equals|is", "=="),
)
_CONDITION = re.compile(
    r"^\s*(?P<var>[A-Za-z][\w .\-]*?)(?:\s+|(?=[<>=!≥≤]))(?P<op>"
    + "|".join(f"(?:{pattern})" for pattern, _ in _OPERATORS)
    + r")(?:(?<=[<>=≥≤])\s*|\s+)(?P<value>.+?)\s*$", re.IGNORECASE)


def _operator(text):
    for pattern, operator in _OPERATORS:
        if re.fullmatch(pattern, str(text).strip(), re.IGNORECASE):
            return operator
    raise StepError(f"I don't know the comparison '{text}'. Use >, >=, <, <=, ==, != or contains.")


def variable_name(name):
    """'the phone status' and 'phone.status' are one variable."""
    words = clean(name).strip("{} ").lower().replace("-", "_").split()
    while len(words) > 1 and words[0] in {"the", "your", "my"}:
        words.pop(0)
    key = "_".join(words)
    match = re.match(rf"^({'|'.join(AREAS)})_(.+)$", key)
    return f"{match[1]}.{match[2]}" if match and "." not in key else key


def parse_condition(raw):
    """Return a list of {'var','op','value'} that must ALL hold."""
    if raw in (None, "", [], {}):
        return []
    if isinstance(raw, dict):
        name = raw.get("var") or raw.get("variable") or raw.get("name")
        if not name or "value" not in raw:
            raise StepError("A condition object needs 'var', 'op' and 'value'.")
        return [{"var": variable_name(name), "op": _operator(raw.get("op") or "=="), "value": raw["value"],
                 "negate": bool(raw.get("negate", False))}]
    if isinstance(raw, (list, tuple)):
        return [part for item in raw for part in parse_condition(item)]
    parts = []
    for piece in re.split(r"\s+(?:and|&&)\s+", str(raw).strip(), flags=re.IGNORECASE):
        match = _CONDITION.match(piece)
        if not match:
            raise StepError(f"I could not read the condition '{piece}'. Write it like: handgi.state == stopped")
        parts.append({"var": variable_name(match["var"]), "op": _operator(match["op"]),
                      "value": reveal(clean(match["value"])), "negate": False})
    return parts


def _number(value):
    if isinstance(value, bool) or value is None:
        return None
    try:
        return float(str(value).replace(",", "").strip())
    except ValueError:
        return None


def _plain(value):
    return switch_word(value) or str(value).strip().lower()


def _holds(actual, operator, expected):
    left, right = _number(actual), _number(expected)
    if operator in (">", ">=", "<", "<="):
        if left is None or right is None:
            raise ConditionError(f"'{actual}' and '{expected}' cannot be compared as numbers.")
        return {">": left > right, ">=": left >= right, "<": left < right, "<=": left <= right}[operator]
    if operator == "contains":
        return str(expected).strip().lower() in str(actual).lower()
    same = left == right if left is not None and right is not None else _plain(actual) == _plain(expected)
    return same if operator == "==" else not same


def evaluate(condition, variables):
    """(holds, explanation). Raises ConditionError when a variable has no value yet."""
    notes, result = [], True
    for part in condition:
        name = part["var"]
        if name not in variables or variables[name] is None:
            known = ", ".join(sorted(variables)) or "nothing yet"
            raise ConditionError(f"'{name}' has no value. Read it in an earlier step (known: {known}).")
        holds = _holds(variables[name], part["op"], part["value"])
        if part.get("negate"):
            holds = not holds
        text = f"{name} ({variables[name]}) {part['op']} {part['value']}"
        notes.append(("not " if part.get("negate") else "") + text + (" is true" if holds else " is false"))
        result = result and holds
    return result, "; ".join(notes)


def variables_used(condition):
    return [part["var"] for part in condition]


# {{name}} is a variable of this run. {{~code}} is text that Parametrizer put at a {marker}: it is
# always plain text, so it can never become a step, a condition or a variable. A flow pill also uses
# {{last_output}}, which belongs to Flow Pills and is left alone.
_PLACEHOLDER = re.compile(r"\{\{\s*(?:~([\w\-]*)|([\w .\-]+?))\s*\}\}")


def _literal(code):
    try:
        return base64.urlsafe_b64decode(code + "=" * (-len(code) % 4)).decode("utf-8")
    except ValueError:
        raise StepError("The text that came from the other agent cannot be read.") from None


def reveal(text):
    """The same text with every {{~code}} readable; {{variables}} stay as they are."""
    if not isinstance(text, str) or "{{" not in text:
        return text
    return _PLACEHOLDER.sub(lambda m: m.group(0) if m.group(1) is None else _literal(m.group(1)), text)


def substitute(value, variables):
    """Fill {{variable}} in a value, a list or a dict; an unknown one is an error."""
    if isinstance(value, dict):
        return {key: substitute(item, variables) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [substitute(item, variables) for item in value]
    if not isinstance(value, str) or "{{" not in value:
        return value

    def fill(match):
        if match.group(1) is not None:
            return _literal(match.group(1))
        name = variable_name(match.group(2))
        if name == "last_output":
            return match.group(0)
        if name not in variables or variables[name] is None:
            raise ConditionError(f"'{{{{{match.group(2)}}}}}' has no value yet.")
        return str(variables[name])
    return _PLACEHOLDER.sub(fill, value)


# ── one plain line -> one ability ──────────────────────────────────────────────

def step(ability, **args):
    return {"ability": ability, "args": {key: value for key, value in args.items() if value not in (None, "")}, "if": []}


def _assignment(text, example, where):
    if "=" not in text:
        raise StepError(f"{where}write it as: {example}")
    left, right = text.split("=", 1)
    if not left.strip() or not right.strip():
        raise StepError(f"{where}write it as: {example}")
    return clean(left), clean(right)


def _json_args(text, where):
    text = text.strip()
    if not text:
        return {}
    try:
        value = json.loads(text)
    except ValueError as exc:
        raise StepError(f"{where}the settings after the ability must be JSON: {exc}.") from None
    if not isinstance(value, dict):
        raise StepError(f"{where}the settings after the ability must be a JSON object.")
    return value


def _run_id(text, where):
    """The number that 'list runs' shows, the whole id of a run, or 'last'."""
    match = re.match(r"^(?:number\s+|#)?(\d{8}-\d{6}-[0-9a-f]{6}|\d+|last)\b", clean(text), re.IGNORECASE)
    if not match:
        raise StepError(f"{where}say the number of the run, for example: stop run 3")
    return match[1].lower()


_START = r"(?:start|run|launch|turn\s+on|switch\s+on)"
_STOP = r"(?:stop|end|turn\s+off|switch\s+off)"


def _service_step(verb, part, where):
    part = _pick(part, PARTS, _PART_ALIASES, "part of Tlachihuani", where)
    if part == "handgi":
        return step(f"handgi.{verb}")
    if part == "flow pills":
        return step({"start": "flows.start", "stop": "flows.close", "restart": "flows.restart"}[verb])
    if part == "xt":
        if verb == "start":
            return step("xt.open", page="panel")
        raise StepError(f"{where}XT stays open so you can always reach it. Close it with XT → Exit Tray….")
    if part == "everything":
        if verb == "restart":
            raise StepError(f"{where}restart one part at a time, for example: restart jobs")
        return step(f"services.{verb}_all")
    return step(f"services.{verb}", part=part)


def parse_line(line, where=""):
    """One plain step (no 'if') -> {'ability', 'args', 'if'}."""
    text = re.sub(r"[ \t]+", " ", line).strip()
    text = re.sub(r"^(?:\d+[.)]|[-*•])\s+", "", text)
    low = text.lower().rstrip(".")
    where = f"{where}: " if where else ""

    def take(pattern, flags=re.IGNORECASE):
        return re.match(pattern, text.rstrip("."), flags)

    match = re.match(r"^do\s+([A-Za-z][\w.\-]*)\s*(\{.*\})?\s*$", text, re.IGNORECASE | re.DOTALL)
    if match:
        return {"ability": match[1].lower(), "args": _json_args(match[2] or "", where), "if": []}

    match = take(r"^(?:wait|sleep)\s+(?P<s>[\d.]+)\s*(?:s|seconds?)?$")
    if match:
        seconds = _number(match["s"])
        if seconds is None or not 0 <= seconds <= 3600:
            raise StepError(f"{where}'wait' accepts 0 to 3600 seconds.")
        return step("wait", seconds=str(match["s"]))

    # what she can read
    match = take(r"^(?:status|state|estado)(?:\s+(?:of\s+)?(?:the\s+)?(?P<a>.+))?$")
    if match:
        area = _pick(match["a"], AREAS, _AREA_ALIASES, "area", where) if match["a"] else ""
        return step("tlachihuani.status", area=area)
    match = take(r"^(?:read\s+)?(?:the\s+)?(?:guide|gu[ií]a|explain|read\s+guide)\s+(?:to\s+|about\s+)?(?P<t>.+)$")
    if match:
        return step("guide.read", topic=_pick(match["t"], TOPICS, _TOPIC_ALIASES, "guide", where))
    match = take(r"^(?:find|search|buscar)\s+(?P<w>.+)$")
    if match:
        return step("guide.find", words=clean(match["w"]))
    match = take(r"^(?:list|show|read)\s+(?:all\s+|the\s+)?(?P<k>signs|gestures|abilities|flows|runs|topics|guides|settings|"
                 r"actions|accounts|devices|links|last\s+signs|events|limits)(?:\s+(?:of|for|in)?\s*(?P<a>.+))?$")
    if match:
        kind, rest = re.sub(r"\s+", " ", match["k"].lower()), clean(match["a"] or "")
        ability = {"signs": "handgi.signs.list", "gestures": "handgi.gestures.list", "abilities": "abilities.list",
                   "flows": "flows.list", "runs": "flows.runs.list", "topics": "guide.topics", "guides": "guide.topics",
                   "settings": "handgi.settings.list", "actions": "handgi.actions.list", "accounts": "phone.accounts",
                   "devices": "phone.devices", "links": "phone.links", "last signs": "handgi.last_signs",
                   "events": "services.events", "limits": "flows.limits"}[kind]
        if kind == "abilities" and rest:
            return step(ability, area=_pick(rest, AREAS, _AREA_ALIASES, "area", where))
        return step(ability)
    if low in ("last signs", "read signs seen"):
        return step("handgi.last_signs")
    match = take(r"^read\s+(?:the\s+)?log(?:\s+(?P<n>\d+))?(?:\s+(?:lines\s+)?(?:for|with|containing)\s+(?P<w>.+))?$")
    if match:
        return step("xt.log", lines=match["n"], find=clean(match["w"] or ""))
    match = take(r"^read\s+gesture\s+(?P<g>.+)$")
    if match:
        return step("handgi.gesture.read", gesture=clean(match["g"]))
    match = take(r"^read\s+(?:the\s+)?network(?:\s+settings)?$")
    if match:
        return step("phone.network")
    match = take(r"^read\s+run\s+(?P<r>.+?)(?:\s+(?P<n>\d+)\s+lines)?$")
    if match:
        return step("flows.run.read", run=_run_id(match["r"], where), lines=match["n"])

    # the phone
    if re.fullmatch(r"check\s+(?:the\s+|my\s+)?(?:phone|connection|tlamatini-rc|rc|tel[eé]fono)", low):
        return step("phone.check")
    if re.fullmatch(r"(?:connect|set\s+up|setup|conectar)\s+(?:the\s+|my\s+)?(?:phone|cell\s?phone|tlamatini-rc|rc|tel[eé]fono)", low):
        return step("phone.connect")
    match = take(r"^(?:disconnect)\s+(?:the\s+)?account\s+(?P<a>.+)$")
    if match:
        return step("phone.account.disconnect", account=clean(match["a"]))
    match = take(r"^(?:remove|revoke)\s+(?:the\s+)?device\s+(?P<a>.+)$")
    if match:
        return step("phone.device.remove", device=clean(match["a"]))
    if re.fullmatch(r"erase\s+(?:the\s+)?old\s+accounts", low):
        return step("phone.accounts.erase")
    if re.match(r"^(?:create|make|paste|enter|type)\s+(?:a\s+|the\s+)?(?:new\s+)?(?:computer\s+)?key\b", low):
        return step("phone.key")
    if re.match(r"^(?:allow|give|save|grant)\b.*\b(?:account|access)\b", low):
        return step("phone.account.allow")
    if re.match(r"^(?:approve|decline|accept|reject)\b.*\bdevice\b", low):
        return step("phone.device.approve")
    if re.match(r"^(?:set|change)\s+(?:the\s+)?network\b", low):
        return step("phone.network.change")

    # gestures and signs
    match = take(r"^(?:hand\s*control|control)\s+(?P<v>\S+)$") or take(r"^(?P<v>pause|resume)\s+hand\s*(?:control|gi)$")
    if match:
        word = switch_word(match["v"])
        if word is None:
            raise StepError(f"{where}hand control can be on or off.")
        return step("handgi.control", on=word == "on")
    match = take(r"^tune\s+sign\s+(?P<s>[^:]+):\s*(?P<r>.+)$")
    if match:
        setting, value = _assignment(match["r"], "tune sign Thumb up: Confirmation = 3", where)
        return step("handgi.sign.tune", sign=clean(match["s"]), setting=setting, value=value)
    match = take(r"^set\s+(?:the\s+)?sign\s+(?P<r>.+)$")
    if match:
        sign, action = _assignment(match["r"], "set sign Peace and love = Mute", where)
        return step("handgi.sign.set", sign=sign, action=action)
    match = (take(r"^(?:switch\s+|turn\s+)?(?:the\s+)?(?P<k>sign|gesture)\s+(?P<n>.+?)\s+(?P<v>on|off)$")
             or take(r"^(?:switch|turn)\s+(?P<v>on|off)\s+(?:the\s+)?(?P<k>sign|gesture)\s+(?P<n>.+)$"))
    if match:
        kind = match["k"].lower()
        return step(f"handgi.{kind}.switch", **{kind: clean(match["n"])}, on=match["v"].lower() == "on")
    match = take(r"^practice\s+(?:the\s+)?(?:gesture\s+)?(?P<g>.+)$")
    if match:
        return step("handgi.practice", gesture=clean(match["g"]))
    match = take(r"^rename\s+gesture\s+(?P<r>.+)$")
    if match:
        gesture, name = _assignment(match["r"], "rename gesture Old name = New name", where)
        return step("handgi.gesture.rename", gesture=gesture, new_name=name)
    match = take(r"^(?P<v>duplicate|delete|import)\s+(?:the\s+)?gesture\s+(?P<g>.+)$")
    if match:
        verb = match["v"].lower()
        return step(f"handgi.gesture.{verb}", **{"path" if verb == "import" else "gesture": clean(match["g"])})
    match = take(r"^export\s+gesture\s+(?P<r>.+)$")
    if match:
        gesture, path = _assignment(match["r"], "export gesture NAME = C:/folder/name.handgi.json", where)
        return step("handgi.gesture.export", gesture=gesture, path=path)
    match = take(r"^add\s+preset\s+(?P<p>.+)$")
    if match:
        preset = "resize" if re.search(r"resize|both|two", match["p"], re.IGNORECASE) else "close"
        return step("handgi.gesture.preset", preset=preset)
    match = take(r"^(?:set|tune)\s+motion\s+(?P<g>.+?)\s+stage\s+(?P<n>\d+)\s+(?P<h>left|right)\s*:\s*(?P<r>.+)$")
    if match:
        setting, value = _assignment(match["r"], "set motion Move Window stage 3 right: Inertia = 20", where)
        return step("handgi.gesture.motion", gesture=clean(match["g"]), stage=int(match["n"]), hand=match["h"].lower(),
                    setting=setting, value=value)
    match = take(r"^set\s+gesture\s+(?P<g>[^:=]+):\s*(?P<r>.+)$")
    if match:
        setting, value = _assignment(match["r"], "set gesture Close: Confidence = 60", where)
        return step("handgi.gesture.change", gesture=clean(match["g"]), setting=setting, value=value)
    match = take(r"^set\s+(?:hand\s*gi|camera)\s+(?P<r>.+)$")
    if match:
        setting, value = _assignment(match["r"], "set handgi Mirror = off", where)
        return step("handgi.setting.set", setting=setting, value=value)
    if re.match(r"^teach\b", low):
        return step("handgi.sign.teach")

    # flows
    match = take(r"^(?P<v>pause|resume|stop)\s+run\s+(?P<r>.+)$")
    if match:
        return step(f"flows.run.{match['v'].lower()}", run=_run_id(match["r"], where))
    match = re.match(r"^answer\s+run\s+(?P<n>[\w-]+)\s*[=:]\s*(?P<t>.+)$", text, re.IGNORECASE | re.DOTALL)
    if match:
        return step("flows.run.answer", run=match["n"], text=clean(match["t"]))
    match = take(r"^(?P<v>open|check|run)\s+(?:the\s+)?(?:flow|pill)\s+(?P<p>.+)$")
    if match and clean(match["p"]).lower() != "pills":
        verb = match["v"].lower()
        return step(f"flows.{verb}", **{"flow" if verb == "run" else "path": clean(match["p"])})
    match = take(r"^set\s+flows?\s+(?P<r>.+)$")
    if match:
        setting, value = _assignment(match["r"], "set flows max_runs = 64", where)
        return step("flows.limit.set", setting=slug(setting), value=value)

    # windows and parts
    match = take(r"^(?:open|show|go\s+to)\s+hand\s*gi(?:\s+(?P<p>.+))?$")
    if match:
        return step("handgi.show", page=_pick(match["p"] or "", HANDGI_PAGES, _HANDGI_PAGE_ALIASES, "HandGI page", where))
    match = take(r"^(?:open|show|go\s+to)\s+xt(?:\s+(?P<p>.+))?$")
    if match:
        return step("xt.open", page=_pick(match["p"] or "", XT_PAGES, _XT_PAGE_ALIASES, "XT page", where))
    if re.fullmatch(r"(?:open|show)\s+flow\s*-?pills", low):
        return step("flows.start")
    if re.fullmatch(r"(?:open|show)\s+remote-?\s?controller", low):
        return step("xt.open", page="remote-controller")
    match = take(rf"^(?P<v>{_START}|{_STOP}|restart)\s+(?P<p>.+)$")
    if match:
        verb = match["v"].lower()
        verb = "restart" if verb == "restart" else "start" if re.fullmatch(_START, verb) else "stop"
        return _service_step(verb, match["p"], where)
    raise StepError(f"{where}I could not read '{mask(text)[:200]}'. Examples: status · guide phone · start handgi · "
                    "check phone · set sign Peace and love = Mute · open handgi try")


# ── gestures: new gesture … stage … save gesture ───────────────────────────────

_STAGE = re.compile(r"^stage\s+(?P<n>\d+)(?:\s+after\s+(?P<a>\d+(?:\s*(?:,|and)\s*\d+)*))?\s*:\s*(?P<rest>.+)$", re.IGNORECASE)
_HOLD = re.compile(r"\s+(?P<ms>\d+)\s*ms$", re.IGNORECASE)


def parse_stage(text, where=""):
    """'stage 2 after 1: left Closed fist 300 ms, right Indifferent, finish, left lock' -> dict."""
    match = _STAGE.match(text.strip().rstrip("."))
    prefix = f"{where}: " if where else ""
    if not match:
        raise StepError(f"{prefix}write a stage as: stage 1: left Open hand, right Indifferent")
    stage = {"number": int(match["n"])}
    if match["a"]:
        stage["after"] = [int(number) for number in re.findall(r"\d+", match["a"])]
    for piece in (part.strip() for part in match["rest"].split(",")):
        low = piece.lower()
        if not piece:
            continue
        if low in ("finish", "final", "end", "finish stage"):
            stage["finish"] = True
        elif low in ("start", "start stage"):
            stage["start"] = True
        elif re.fullmatch(r"(?:left|right)\s+lock|lock\s+(?:left|right)", low):
            stage["left_lock" if "left" in low else "right_lock"] = True
        elif re.fullmatch(r"(?:left|right)\s+(?:hold\s+)?(?:alt|ctrl)", low):
            stage["left_key" if low.startswith("left") else "right_key"] = "Alt" if low.endswith("alt") else "Ctrl"
        elif re.match(r"^(?:left|right)\b", low):
            hand, sign = piece.split(None, 1) if " " in piece else (piece, "")
            sign = clean(re.sub(r"^(?:hand\s*)?[:=]?\s*", "", sign, count=1, flags=re.IGNORECASE))
            hold = _HOLD.search(sign)
            if hold:
                stage[f"{hand.lower()}_hold_ms"] = int(hold["ms"])
                sign = sign[:hold.start()].strip()
            if not sign:
                raise StepError(f"{prefix}say which sign the {hand.lower()} hand shows, or Indifferent.")
            stage[hand.lower()] = sign
        else:
            raise StepError(f"{prefix}I could not read '{piece}' in the stage. Use left SIGN, right SIGN, finish, "
                            "left lock, right lock, left Alt or left Ctrl.")
    if "left" not in stage and "right" not in stage:
        raise StepError(f"{prefix}a stage needs a sign for at least one hand.")
    stage.setdefault("left", "Indifferent")
    stage.setdefault("right", "Indifferent")
    return stage


def _gesture_setting(text, args, where):
    """confidence 60 | time 3 | lock 150 | allowing only the settings of the whole gesture."""
    match = re.match(r"^(?P<k>confidence|time(?:\s+limit)?|lock(?:\s+time)?)\s*[=:]?\s*(?P<v>[\d.]+)\s*(?:%|s|ms|seconds?)?$",
                     text.strip().rstrip("."), re.IGNORECASE)
    if not match:
        return False
    key = {"c": "confidence", "t": "time_seconds", "l": "lock_ms"}[match["k"][0].lower()]
    args[key] = _number(match["v"])
    if args[key] is None:
        raise StepError(f"{where}: '{match['v']}' is not a number.")
    return True


# ── pills: new pill … N prompt: … save pill ─────────────────────────────────────

_PILL = re.compile(r"^(?:step\s+)?(?P<n>\d+)\s*[:.)]?\s+(?P<kind>prompt|wait|at|decision|if|ask(?:\s+(?:the\s+)?person)?|comment|"
                   r"feed\s+embeddings|flush\s+embeddings|clean\s+history|terminal|terminater)\b(?P<rest>.*)$", re.IGNORECASE | re.DOTALL)
_BRANCH = re.compile(r"\byes\s*(?:->|→|:|=)?\s*(?P<y>\d+|end)\s*[,;]?\s*no\s*(?:->|→|:|=)?\s*(?P<n>\d+|end)\s*$", re.IGNORECASE)
_NEXT = re.compile(r"\s*(?:->|→)\s*(?P<n>\d+|end)\s*$", re.IGNORECASE)


def parse_pill_line(text, where="", number=1):
    """One operation of a flow pill: '2 decision contains DOWN: yes 3, no 1'. Without a number it is the next one."""
    prefix = f"{where}: " if where else ""
    text = re.sub(r"^step\s+", "", text.strip(), flags=re.IGNORECASE)
    if not text[:1].isdigit():
        text = f"{number} {text}"
    match = _PILL.match(text)
    if not match:
        raise StepError(f"{prefix}write a pill step as: 1 prompt: TEXT · 2 decision contains WORD: yes 3, no 1 · "
                        "3 ask person: QUESTION · 4 wait 60 prompt: TEXT · 5 terminal run: COMMAND · 6 comment: TEXT")
    kind = re.sub(r"\s+", " ", match["kind"].lower())
    rest = match["rest"].strip()
    item = {"number": int(match["n"])}
    if kind in ("decision", "if"):
        branch = _BRANCH.search(rest)
        if not branch:
            raise StepError(f"{prefix}a decision needs both ways, for example: decision contains YES: yes 3, no 5")
        test = rest[:branch.start()].strip().rstrip(":,").strip()
        how = re.match(r"^(?P<c>contains|not\s+contains|does\s+not\s+contain|equals|is|is\s+empty|empty|person|user|ask\s+person)\b\s*(?P<v>.*)$",
                       test, re.IGNORECASE)
        if not how:
            raise StepError(f"{prefix}a decision is one of: contains WORD, not contains WORD, equals WORD, is empty, person.")
        compare = re.sub(r"\s+", " ", how["c"].lower())
        value = clean(how["v"])
        if compare == "is" and value.lower() == "empty":
            compare, value = "empty", ""
        item.update(type="decision", value=value, comparison={
            "contains": "contains", "not contains": "not_contains", "does not contain": "not_contains", "equals": "equals",
            "is": "equals", "is empty": "is_empty", "empty": "is_empty"}.get(compare, "user"),
            yes=branch["y"].lower(), no=branch["n"].lower())
        return item
    following = _NEXT.search(rest)
    if following:
        item["next"] = following["n"].lower()
        rest = rest[:following.start()].rstrip()
    if kind in ("wait", "at"):
        timed = re.match(r"^(?P<when>\S+)\s*(?:s|seconds?)?\s+prompt\s*:?\s*(?P<t>.+)$", rest, re.IGNORECASE | re.DOTALL)
        if not timed:
            raise StepError(f"{prefix}write it as: 1 wait 3600 prompt: TEXT, or 1 at 2027-01-05T09:00:00-06:00 prompt: TEXT")
        item.update(type="programmed_prompt", text=timed["t"].strip())
        if kind == "at":
            item["scheduled_at"] = timed["when"]
        else:
            item["delay_seconds"] = _number(timed["when"])
            if item["delay_seconds"] is None:
                raise StepError(f"{prefix}say how many seconds to wait.")
        return item
    if kind in ("terminal", "terminater"):
        command = re.match(r"^(?:run\s*)?:?\s*(?P<t>.+)$", rest, re.IGNORECASE | re.DOTALL)
        if not command:
            raise StepError(f"{prefix}write it as: 5 terminal run: COMMAND")
        item.update(type="terminater", text=command["t"].strip())
        return item
    text = rest.lstrip(":").strip()
    item["type"] = {"prompt": "prompt", "comment": "user_commentary", "feed embeddings": "feed_embeddings",
                    "flush embeddings": "flush_embeddings", "clean history": "clean_history"}.get(kind, "user_input")
    if item["type"] in ("prompt", "user_input", "user_commentary") and not text:
        raise StepError(f"{prefix}this step needs its text.")
    if text:
        item["text"] = text
    return item


# ── the whole script ───────────────────────────────────────────────────────────

def _negated(condition):
    if len(condition) != 1:
        raise StepError("'else' works after an 'if' with one comparison.")
    part = dict(condition[0])
    part["negate"] = not part.get("negate")
    return [part]


def _parse_lines(text):
    filled = [line for line in text.replace("\r\n", "\n").split("\n")
              if line.strip() and not line.strip().startswith("#")]
    if len(filled) == 1 and ";" in filled[0] and not re.match(r"^\s*do\s", filled[0], re.IGNORECASE):
        filled = [part for part in filled[0].split(";") if part.strip()]
    steps, last, draft = [], None, None
    for number, raw in enumerate(filled, 1):
        where = f"line {number}"
        body = raw.strip()
        if draft is not None:
            if re.fullmatch(rf"(?:save|finish|end)\s+(?:the\s+)?{draft['kind']}\.?", body, re.IGNORECASE):
                if not draft["items"]:
                    raise StepError(f"{where}: this {draft['kind']} has no {'stages' if draft['kind'] == 'gesture' else 'steps'} yet.")
                steps.append(draft["step"])
                draft = None
                continue
            if draft["kind"] == "gesture" and _gesture_setting(body, draft["step"]["args"], where):
                continue
            if draft["kind"] == "pill":
                # "wait 5" on its own line is the pause before the next prompt.
                pause = re.fullmatch(r"(?:\d+[.):]?\s+)?wait\s+(\d+(?:\.\d+)?)\s*(?:s|seconds?)?", body, re.IGNORECASE)
                if pause:
                    draft["pause"] = pause[1]
                    continue
                if draft.get("pause"):
                    body, changed = re.subn(r"^((?:step\s+)?(?:\d+[.):]?\s+)?)prompt\b", rf"\g<1>wait {draft.pop('pause')} prompt", body,
                                            flags=re.IGNORECASE)
                    if not changed:
                        raise StepError(f"{where}: a wait must be followed by a prompt.")
            draft["items"].append(parse_stage(body, where) if draft["kind"] == "gesture"
                                  else parse_pill_line(body, where, max((one["number"] for one in draft["items"]), default=0) + 1))
            continue
        body = re.sub(r"^(?:\d+[.)]|[-*•])\s+", "", body)
        body = re.sub(r"^(?:and\s+)?then\s+", "", body, flags=re.IGNORECASE)
        condition = []
        match = re.match(r"^if\s+(?P<cond>.+?)\s*(?:,?\s+then\b\s*:?|:(?=\s|$)|,)\s*(?P<rest>.+)$", body, re.IGNORECASE)
        if match:
            condition = last = parse_condition(match["cond"])
            body = match["rest"]
        else:
            match = re.match(r"^(?:else|otherwise)\s*[:,]?\s*(?P<rest>.+)$", body, re.IGNORECASE)
            if match:
                if last is None:
                    raise StepError(f"{where}: 'else' has no 'if' before it.")
                condition, body = _negated(last), match["rest"]
        match = re.match(r"^(?P<v>new|create|edit|replace)\s+(?:a\s+)?(?P<k>gesture|pill)\s*:?\s+(?P<r>.+?)\s*:?$", body, re.IGNORECASE)
        if match:
            kind, rest = match["k"].lower(), match["r"]
            if kind == "gesture":
                name, action = _assignment(rest, "new gesture NAME = Close window", f"{where}: ")
                args = {"name": name, "action": action, "stages": []}
                if match["v"].lower() in ("edit", "replace"):
                    args["replace"] = True
                started = {"ability": "handgi.gesture.save", "args": args, "if": condition}
                items = args["stages"]
            else:
                name, _, path = (part.strip() for part in rest.partition("="))
                args = {"name": clean(name), "steps": []}
                if path:
                    args["path"] = clean(path)
                started = {"ability": "flows.pill.save", "args": args, "if": condition}
                items = args["steps"]
            draft = {"kind": kind, "step": started, "items": items}
            continue
        parsed = parse_line(body, where)
        parsed["if"] = condition
        steps.append(parsed)
    if draft is not None:
        if not draft["items"]:
            raise StepError(f"The {draft['kind']} has no {'stages' if draft['kind'] == 'gesture' else 'steps'}.")
        steps.append(draft["step"])  # a forgotten "save gesture" at the very end is still a save
    return steps


def _from_object(item, where):
    if isinstance(item, str):
        parsed = _parse_lines(item)
        if len(parsed) != 1:
            raise StepError(f"{where}: one item must hold one step.")
        return parsed[0]
    if not isinstance(item, dict):
        raise StepError(f"{where}: a step must be a line of text or an object.")
    condition = parse_condition(item.get("if") if "if" in item else item.get("when"))
    ability = str(item.get("ability") or item.get("do") or item.get("action") or "").strip()
    if not ability:
        raise StepError(f"{where}: this step has no ability.")
    args = item.get("args", item.get("settings"))
    if args is None:
        args = {key: value for key, value in item.items() if key not in ("ability", "do", "action", "if", "when")}
    if not isinstance(args, dict):
        raise StepError(f"{where}: 'args' must be an object.")
    if "." in ability and " " not in ability:
        return {"ability": ability.lower(), "args": args, "if": condition}
    words = " ".join(str(args[key]) for key in ("area", "part", "topic", "name", "page", "path") if args.get(key))
    line = f"{ability} {words}".strip()
    if args.get("value") not in (None, ""):
        line += f" = {args['value']}"
    parsed = parse_line(line, where)
    parsed["if"] = condition
    return parsed


def parse_steps(raw):
    """Text lines, a JSON string, or a list -> validated steps."""
    # First of all, so that no error message can repeat a key.
    if _KEY.search(raw if isinstance(raw, str) else json.dumps(raw, ensure_ascii=False, default=str)):
        raise StepError(KEY_REFUSED)
    if isinstance(raw, str):
        text = raw.strip()
        if text[:1] in ("[", "{"):
            try:
                raw = json.loads(text)
            except ValueError as exc:
                raise StepError(f"The steps look like JSON but cannot be read: {exc}.") from None
        else:
            return _checked(_parse_lines(raw))
    if isinstance(raw, dict):
        raw = raw.get("steps", [raw])
    if not isinstance(raw, (list, tuple)):
        raise StepError("Write one step per line, or a JSON list of steps.")
    return _checked([_from_object(item, f"step {index}") for index, item in enumerate(raw, 1)])


def _checked(steps):
    if not steps:
        raise StepError("There are no steps to run.")
    if len(steps) > MAX_STEPS:
        raise StepError(f"{len(steps)} steps are too many; the limit is {MAX_STEPS}.")
    for item in steps:
        text = json.dumps(item["args"], ensure_ascii=False)
        if len(text) > MAX_TEXT_CHARS:
            raise StepError(f"One step is longer than {MAX_TEXT_CHARS} characters.")
        if _KEY.search(text) or _KEY.search(reveal(text)):
            raise StepError(KEY_REFUSED)
        # A pill may well talk about passwords in its text; a setting named like one may not exist.
        if any(_SECRET_NAME.search(str(item["args"].get(key, ""))) for key in ("setting", "field")):
            raise StepError("I don't type passwords, tokens or keys. Type it yourself in the window.")
    return steps


def _one_piece(value):
    """A setting of the single action. A line break or a ';' in it never starts another step."""
    text = "" if value is None else str(value).strip()
    if not re.search(r"[\r\n;]", text):
        return text
    return "{{~" + base64.urlsafe_b64encode(reveal(text).encode("utf-8")).decode("ascii").rstrip("=") + "}}"


def plan(config):
    """The steps of a config: the 'steps' script, or the single action/area/name/value."""
    script = config.get("steps")
    if script not in (None, "", [], {}):
        return parse_steps(script)
    action = str(config.get("action") or "").strip()
    area, name, value = (_one_piece(config.get(key)) for key in ("area", "name", "value"))
    if action.lower() in ("", "run"):
        if not (area or name):
            raise StepError("There are no steps to run. Fill 'steps', or set 'action' with 'area', 'name' and 'value'.")
        action = "status"
    if "." in action and " " not in action:
        return _checked([{"ability": action.lower(), "args": _json_args(reveal(value), ""), "if": []}])
    line = " ".join(part for part in (action, area, name) if part)
    if value:
        line += f" = {value}"
    return parse_steps(line)


# ── who may do what ────────────────────────────────────────────────────────────

_CUTS_THE_PHONE = {"services.stop_all", "phone.account.disconnect", "phone.device.remove"}
_CLOSES_FLOW_PILLS = {"services.stop_all", "flows.close", "flows.restart"}
_CAMERA_ON = {"handgi.start", "handgi.restart", "handgi.show", "handgi.practice", "services.start_all"}


def fingerprint(steps):
    """The same steps always give the same text, so an approval cannot be used for other steps."""
    return hashlib.sha256(json.dumps(steps, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def protection(origin, ability, entry):
    """R read, C change, A ask first, X only XT's window, U only the person. Unknown means ask."""
    letter = str((entry or {}).get("protection") or "A")
    letter = letter if letter in ("R", "C", "A", "X", "U") else "A"
    if origin == "phone" and letter == "C" and (ability in _CAMERA_ON or ability == "handgi.control"):
        return "A"
    return letter


def refused_for(origin, ability, args, entry):
    """Why this caller may not do this at all, or ''."""
    if origin == "phone":
        cuts = ability in _CUTS_THE_PHONE or (ability in ("services.stop", "services.restart") and args.get("part") == "remote-controller")
        if cuts:
            return "I don't do this from the phone, because it would cut this connection. Do it on the computer."
        if protection(origin, ability, entry) == "X":
            return "This cannot be undone, so it is only done on the computer, where XT asks you."
    if origin == "flow_pills" and ability in _CLOSES_FLOW_PILLS:
        return "This flow runs inside Flow Pills, so I don't close it from here."
    return ""


def needs_permission(steps, catalog, origin):
    """The steps that show Proceed / Deny while Ask Execs is on."""
    entries = {item.get("id"): item for item in catalog.get("abilities", [])}
    return [item for item in steps if item["ability"] != "wait"
            and protection(origin, item["ability"], entries.get(item["ability"])) == "A"
            and not refused_for(origin, item["ability"], item["args"], entries.get(item["ability"]))]


_TEXT = {
    "tlachihuani.status": "read the state of {area}", "guide.read": "read the guide {topic}", "guide.find": "look for: {words}",
    "guide.topics": "list the guides", "abilities.list": "list what I can do {area}", "wait": "wait {seconds} s",
    "phone.check": "check the phone connection", "phone.connect": "connect the phone, one part at a time", "handgi.start": "start HandGI, which turns the camera on",
    "handgi.stop": "stop HandGI", "handgi.restart": "restart HandGI", "handgi.show": "open HandGI at {page}",
    "handgi.sign.set": "give the sign {sign} the action {action}", "handgi.gesture.save": "save the gesture {name} ({action}), switched off",
    "handgi.practice": "open Practice for {gesture}", "handgi.gesture.delete": "delete the gesture {gesture}",
    "services.start": "start {part}", "services.stop": "stop {part}", "services.restart": "restart {part}",
    "services.start_all": "start every Tlachihuani service", "services.stop_all": "stop everything in Tlachihuani",
    "xt.open": "open XT at {page}", "xt.log": "read Tlachihuani's log", "flows.start": "open Flow Pills",
    "flows.close": "close Flow Pills and stop its flows", "flows.open": "open {path} in Flow Pills, without running it",
    "flows.run": "run the flow {flow}", "flows.pill.save": "create the flow pill {name}", "flows.check": "check the flow {path}",
}


def describe(item):
    """One readable line for the log and the permission preview."""
    args, ability = item["args"], item["ability"]
    if ability in ("handgi.control", "handgi.sign.switch", "handgi.gesture.switch"):
        what = args.get("sign") or args.get("gesture") or "hand control"
        text = f"switch {what} {'on' if switch_word(args.get('on')) == 'on' else 'off'}"
    elif ability in _TEXT:
        shown = {key: str(reveal(value)) for key, value in args.items() if isinstance(value, (str, int, float))}
        text = re.sub(r"\{(\w+)\}", lambda m: shown.get(m[1], "everything" if ability == "tlachihuani.status" else ""), _TEXT[ability])
    else:
        shown = ", ".join(f"{key} = {reveal(value) if isinstance(value, str) else json.dumps(value, ensure_ascii=False)}"
                          for key, value in args.items())
        text = ability + (f" ({shown})" if shown else "")
    text = mask(" ".join(text.split()))
    text = text if len(text) <= 300 else text[:297] + "…"
    if item["if"]:
        parts = [("not " if p.get("negate") else "") + f"{p['var']} {p['op']} {p['value']}" for p in item["if"]]
        text = f"if {' and '.join(parts)}: {text}"
    return text
