# ═══════════════════════════════════════════════════════════════════════════════
#   ✦  T L A M A T I N I  ✦   —   "one who knows"
#
#   Created by  Angela López Mendoza   ·   @angelahack1
#   Developer · Architect · Creator of Tlamatini
# ═══════════════════════════════════════════════════════════════════════════════
#   Tlamatini Author Banner — do not remove (releases scrub the name automatically)
"""The step language of Tlamatini-Controller: parsing, conditions and variables.

Pure and stdlib-only.  The pool agent imports it as a flat sibling, and the chat door
(``agent/tlamatini_controller_tool.py``) loads the same file by path, so a request is
understood the same way in both places.  Nothing here touches the network or the page.

One step per line::

    check Multi-Turn
    read usage
    if usage.credits_available > 100: set model Chained reasoning = kimi-k3.1:cloud
    else: open About > Usage

or the same steps as a JSON list of objects (``do``, ``name``, ``value``, ``if``).
"""

import base64
import json
import re

MAX_STEPS = 60
MAX_VALUE_CHARS = 20000

# verb -> (needs a name, needs a value)
VERBS = {
    "set_checkbox": (True, True),
    "get_checkbox": (True, False),
    "open_menu": (True, False),
    "set_model": (True, True),
    "get_model": (True, False),
    "read_usage": (False, False),
    "set_field": (True, True),
    "press": (True, False),
    "read_dialog": (False, False),
    "close_dialog": (False, False),
    "get_state": (False, False),
    "list_controls": (False, False),
    "set_context": (True, True),
    "send_message": (False, True),
    "wait_idle": (False, False),
    "wait": (False, True),
}

VERB_ALIASES = {
    "check": "set_checkbox", "checkbox": "set_checkbox", "toggle_checkbox": "set_checkbox",
    "read_checkbox": "get_checkbox", "click_menu": "open_menu", "menu": "open_menu",
    "open": "open_menu", "click": "press", "press_button": "press", "button": "press",
    "read_model": "get_model", "usage": "read_usage", "get_usage": "read_usage",
    "fill": "set_field", "fill_field": "set_field", "set_value": "set_field",
    "read": "read_dialog", "close": "close_dialog", "state": "get_state",
    "read_state": "get_state", "controls": "list_controls", "read_controls": "list_controls",
    "context": "set_context", "send": "send_message", "ask": "send_message",
    "sleep": "wait", "idle": "wait_idle",
}

ON_WORDS = {"on", "true", "yes", "1", "check", "checked", "tick", "ticked", "enable", "enabled",
            "activate", "activated", "active"}
OFF_WORDS = {"off", "false", "no", "0", "uncheck", "unchecked", "untick", "unticked", "disable",
             "disabled", "deactivate", "deactivated", "inactive"}
TOGGLE_WORDS = {"toggle", "switch", "flip"}

# A credential typed by a tool stays in the chat history and in the run's log, so it is
# refused here, before it can be sent or logged. The person types it on the page instead.
_SECRET_NAME = re.compile(
    r"pass(word|wd|phrase)|secret|api[\s_-]*key|access[\s_-]*key|private[\s_-]*key|token\b|credential",
    re.IGNORECASE)

VARIABLE_ALIASES = {
    "credits": "usage.credits_available", "credits_available": "usage.credits_available",
    "usage.credits": "usage.credits_available", "usage_credits": "usage.credits_available",
    "usage.available": "usage.credits_available",
    "usage_credits_available": "usage.credits_available",
    "available_credits": "usage.credits_available",
    "usage.available_credits": "usage.credits_available",
}

_OPERATORS = (
    (r"(?:is|are)\s+greater\s+than\s+or\s+equal\s+to|(?:is|are)\s+at\s+least|at\s+least|>=|≥", ">="),
    (r"(?:is|are)\s+less\s+than\s+or\s+equal\s+to|(?:is|are)\s+at\s+most|at\s+most|<=|≤", "<="),
    (r"(?:is|are)\s+(?:greater|more|higher)\s+than|(?:greater|more|higher)\s+than|>", ">"),
    (r"(?:is|are)\s+(?:less|lower|smaller|fewer)\s+than|(?:less|lower|smaller|fewer)\s+than|<", "<"),
    (r"(?:is|are)\s+not|!=|<>|not\s+equals?", "!="),
    (r"contains|includes", "contains"),
    (r"==|=|equals|is|are", "=="),
)
_CONDITION = re.compile(
    r"^\s*(?P<var>[A-Za-z][\w .\-]*?)(?:\s+|(?=[<>=!≥≤]))(?P<op>"
    + "|".join(f"(?:{p})" for p, _ in _OPERATORS)
    + r")(?:(?<=[<>=≥≤])\s*|\s+)(?P<value>.+?)\s*$", re.IGNORECASE)


class StepError(ValueError):
    """The request cannot be understood; the message says what to change."""


class ConditionError(ValueError):
    """A condition names something that was never read, so it is neither true nor false."""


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
    """'on' / 'off' / 'toggle', or None when the word is not a clear answer."""
    if isinstance(value, bool):
        return "on" if value else "off"
    word = clean(value).lower()
    if word in ON_WORDS:
        return "on"
    if word in OFF_WORDS:
        return "off"
    if word in TOGGLE_WORDS:
        return "toggle"
    return None


def looks_secret(name):
    return bool(_SECRET_NAME.search(str(name or "")))


# ── conditions ─────────────────────────────────────────────────────────────────

def _operator(text):
    for pattern, operator in _OPERATORS:
        if re.fullmatch(pattern, text.strip(), re.IGNORECASE):
            return operator
    raise StepError(f"I don't know the comparison '{text}'. Use >, >=, <, <=, ==, != or contains.")


def variable_name(name):
    """'the usage credits available are' and 'usage.credits_available' are one variable."""
    words = clean(name).strip().strip("{}").strip().lower().split()
    while len(words) > 1 and words[0] in {"the", "your", "my", "our", "these", "there", "are", "is"}:
        words.pop(0)
    while len(words) > 1 and words[-1] in {"is", "are"}:
        words.pop()
    key = "_".join(words)
    # "the checkbox Multi-turn", "Multi-turn checkbox" and "checkbox.multi_turn" are one variable.
    match = (re.match(r"^(?P<kind>checkbox|model)[._](?P<name>.+)$", key)
             or re.match(r"^(?P<name>.+)_(?P<kind>checkbox|model)$", key))
    if match:
        return match["kind"] + "." + re.sub(r"[^a-z0-9]+", "_", match["name"]).strip("_")
    return VARIABLE_ALIASES.get(key, key)


def parse_condition(raw):
    """Return a list of {'var','op','value'} that must ALL hold."""
    if raw in (None, "", [], {}):
        return []
    if isinstance(raw, dict):
        name = raw.get("var") or raw.get("variable") or raw.get("name")
        if not name or "value" not in raw:
            raise StepError("A condition object needs 'var', 'op' and 'value'.")
        operator = _operator(str(raw.get("op") or raw.get("operator") or "=="))
        return [{"var": variable_name(name), "op": operator, "value": raw["value"],
                 "negate": bool(raw.get("negate", False))}]
    if isinstance(raw, (list, tuple)):
        return [part for item in raw for part in parse_condition(item)]
    parts = []
    for piece in re.split(r"\s+(?:and|&&)\s+", str(raw).strip(), flags=re.IGNORECASE):
        match = _CONDITION.match(piece)
        if not match:
            raise StepError(f"I could not read the condition '{piece}'. "
                            "Write it like: usage.credits_available > 100")
        parts.append({"var": variable_name(match["var"]), "op": _operator(match["op"]),
                      "value": reveal(clean(match["value"])), "negate": False})
    return parts


def _number(value):
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = re.sub(r"[$\s,]|usd|credits?", "", str(value), flags=re.IGNORECASE)
    try:
        return float(text)
    except ValueError:
        return None


def _plain(value):
    word = switch_word(value)
    return word if word in ("on", "off") else str(value).strip().lower()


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
# always plain text, so it can never become a step, a condition or a variable.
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


def substitute(text, variables):
    """Fill {{variable}}; an unknown one is an error, never an empty string."""
    def fill(match):
        if match.group(1) is not None:
            return _literal(match.group(1))
        name = variable_name(match.group(2))
        if name not in variables or variables[name] is None:
            raise ConditionError(f"'{{{{{match.group(2)}}}}}' has no value yet.")
        return str(variables[name])
    return _PLACEHOLDER.sub(fill, str(text))


# ── steps ──────────────────────────────────────────────────────────────────────

def make_step(verb, name="", value="", condition=None, where=""):
    verb = slug(verb)
    verb = VERB_ALIASES.get(verb, verb)
    prefix = f"{where}: " if where else ""
    if verb not in VERBS:
        raise StepError(f"{prefix}I don't know the step '{verb or '(empty)'}'. "
                        f"Known steps: {', '.join(sorted(VERBS))}.")
    needs_name, needs_value = VERBS[verb]
    name = clean(name)
    if verb != "send_message" and not isinstance(value, bool):
        value = clean(value)
    shown_name, shown_value = reveal(name), reveal(value)
    if verb in ("set_checkbox", "wait", "wait_idle"):
        value = shown_value
    if verb == "set_checkbox":
        word = switch_word("on" if value == "" else value)
        if word is None:
            raise StepError(f"{prefix}a checkbox can be on, off or toggle, not '{value}'.")
        value = word
    if needs_name and not shown_name.strip():
        raise StepError(f"{prefix}'{verb}' needs the name of the control.")
    if needs_value and str(shown_value).strip() == "" and verb != "set_field":
        raise StepError(f"{prefix}'{verb}' needs a value.")
    if len(str(shown_value)) > MAX_VALUE_CHARS:
        raise StepError(f"{prefix}the value is longer than {MAX_VALUE_CHARS} characters.")
    if verb == "set_context":
        kind = slug(shown_name)
        name = {"dir": "directory", "folder": "directory", "directory": "directory",
                "file": "file"}.get(kind, "")
        if not name:
            raise StepError(f"{prefix}a context is a 'directory' or a 'file'.")
    if verb == "set_field" and looks_secret(shown_name):
        raise StepError(f"{prefix}'{name}' looks like a password or key. I don't type credentials, because "
                        "they would stay in the chat history. Open the dialog and type it on the page.")
    if verb in ("wait", "wait_idle") and value != "":
        try:
            seconds = float(value)
        except ValueError:
            raise StepError(f"{prefix}'{verb}' needs a number of seconds, not '{value}'.") from None
        if not 0 <= seconds <= 3600:
            raise StepError(f"{prefix}'{verb}' accepts 0 to 3600 seconds.")
        value = str(value)
    return {"do": verb, "name": name, "value": value, "if": condition or []}


def _strip_words(name):
    name = clean(name)
    name = re.sub(r"^(?:the|your|my)\s+", "", name, flags=re.IGNORECASE)
    name = re.sub(r"\s+(?:check\s*box|checkbox|box)$", "", name, flags=re.IGNORECASE)
    return clean(name)


def _split_assignment(text):
    """'A = B' or 'A to B' -> (A, B); the first '=' wins, else the last ' to '."""
    if "=" in text:
        left, right = text.split("=", 1)
        return clean(left), clean(right)
    match = re.match(r"^(.+)\s+to\s+(\S.*)$", text, re.IGNORECASE)
    if match:
        return clean(match.group(1)), clean(match.group(2))
    return clean(text), None


def parse_line(line, where=""):
    """One plain step (no 'if') -> step dict."""
    text = re.sub(r"\s+", " ", line).strip()
    text = re.sub(r"^(?:\d+[.)]|[-*•])\s+", "", text)
    low = text.lower().rstrip(".")
    prefix = f"{where}: " if where else ""

    if re.fullmatch(r"(?:read|check|get|show)\s+(?:the\s+|your\s+)?(?:usage|usage credits|credits)(?:\s+available)?", low):
        return make_step("read_usage", where=where)
    if low in ("read state", "get state", "state"):
        return make_step("get_state", where=where)
    if low in ("read controls", "list controls", "controls", "list all controls"):
        return make_step("list_controls", where=where)
    if low in ("read dialog", "read", "read the dialog"):
        return make_step("read_dialog", where=where)
    if low in ("close", "close dialog", "close the dialog"):
        return make_step("close_dialog", where=where)
    if low == "reconnect":
        return make_step("open_menu", "Reconnect", where=where)

    match = re.fullmatch(r"wait\s+(?:until\s+)?idle(?:\s+(?P<s>[\d.]+)\s*(?:s|seconds?)?)?", low)
    if match:
        return make_step("wait_idle", value=match["s"] or "", where=where)
    match = re.fullmatch(r"(?:wait|sleep)\s+(?P<s>[\d.]+)\s*(?:s|seconds?)?", low)
    if match:
        return make_step("wait", value=match["s"], where=where)

    match = re.match(r"^(?:read|get)\s+model\s+(.+)$", text, re.IGNORECASE)
    if match:
        return make_step("get_model", _strip_words(match.group(1)), where=where)
    match = re.match(r"^(?:read|get)\s+(?:checkbox\s+)(.+)$", text, re.IGNORECASE)
    if match:
        return make_step("get_checkbox", _strip_words(match.group(1)), where=where)

    match = re.match(r"^set\s+(?:the\s+)?model\s+(.+)$", text, re.IGNORECASE)
    if match:
        name, value = _split_assignment(match.group(1))
        if value is None:
            raise StepError(f"{prefix}write it as: set model Chained reasoning = the-model-name")
        return make_step("set_model", _strip_words(name), value, where=where)
    match = re.match(r"^set\s+(?:the\s+)?context\s+(.+)$", text, re.IGNORECASE)
    if match:
        name, value = _split_assignment(match.group(1))
        if value is None:
            raise StepError(f"{prefix}write it as: set context directory = C:/my/project")
        return make_step("set_context", name, value, where=where)
    match = re.match(r"^set\s+(?:the\s+)?checkbox\s+(.+)$", text, re.IGNORECASE)
    if match:
        name, value = _split_assignment(match.group(1))
        return make_step("set_checkbox", _strip_words(name), value if value is not None else "on", where=where)
    match = re.match(r"^(?:set|fill)\s+(?:the\s+)?(?:field\s+)?(.+)$", text, re.IGNORECASE)
    if match:
        name, value = _split_assignment(match.group(1))
        if value is None:
            raise StepError(f"{prefix}write it as: set field Name = value")
        return make_step("set_field", name, value, where=where)

    match = re.match(r"^(?:un\s?check|un\s?tick|deactivate|disable|turn\s+off|switch\s+off)\s+(.+)$",
                     text, re.IGNORECASE)
    if match:
        return make_step("set_checkbox", _strip_words(match.group(1)), "off", where=where)
    match = re.match(r"^(?:check|tick|activate|enable|turn\s+on|switch\s+on)\s+(.+)$", text, re.IGNORECASE)
    if match:
        return make_step("set_checkbox", _strip_words(match.group(1)), "on", where=where)
    match = re.match(r"^toggle\s+(.+)$", text, re.IGNORECASE)
    if match:
        return make_step("set_checkbox", _strip_words(match.group(1)), "toggle", where=where)

    match = re.match(r"^(hide|show)\s+(.+?)(?:\s+again)?\.?$", text, re.IGNORECASE)
    if match and re.search(r"canvas|terminal", match.group(2), re.IGNORECASE):
        return make_step("set_checkbox", _strip_words(match.group(2)),
                         "on" if match.group(1).lower() == "show" else "off", where=where)
    match = re.match(r"^(?:press|click)\s+(?:the\s+)?(?:button\s+)?(.+)$", text, re.IGNORECASE)
    if match and not (low.startswith("click") and re.search(r"\s*(?:>|▸|→|»)\s*", match.group(1))):
        return make_step("press", match.group(1), where=where)
    match = re.match(r"^(?:open|click|go\s+to)\s+(?:the\s+)?(?:menu\s+)?(.+)$", text, re.IGNORECASE)
    if match:
        return make_step("open_menu", match.group(1), where=where)
    match = re.match(r"^send(?:\s+(?:the\s+)?message)?\s*[:=]?\s+(.+)$", line.strip(), re.IGNORECASE | re.DOTALL)
    if match:
        return make_step("send_message", value=clean(match.group(1)), where=where)
    raise StepError(f"{prefix}I could not read '{text}'. Examples: check Multi-Turn · read usage · "
                    "open Config > Models · set model Chained reasoning = name · press Save · close dialog")


def _negated(condition):
    if len(condition) != 1:
        raise StepError("'else' works after an 'if' with one comparison.")
    part = dict(condition[0])
    part["negate"] = not part.get("negate")
    return [part]


# "… if credits > 100" may also close a step. Text the user dictates (a message, a field) keeps its own "if".
_TRAILING_IF = re.compile(r"^(?P<rest>.+?),?\s+(?:only\s+)?if\s+(?P<cond>.+?)\.?$", re.IGNORECASE)
_FREE_TEXT = re.compile(r"^(?:send|say|ask|tell|type|write|message|enter|fill|set\s+(?:the\s+)?field)\b", re.IGNORECASE)


def _parse_lines(text):
    lines = [line for line in text.replace("\r\n", "\n").split("\n")]
    filled = [line for line in lines if line.strip() and not line.strip().startswith("#")]
    if len(filled) == 1 and ";" in filled[0]:
        filled = [part for part in filled[0].split(";") if part.strip()]
    steps, last, block, number = [], None, None, 0
    for raw in filled:
        number += 1
        where = f"step {number}"
        indented = raw[:1] in (" ", "\t")
        body = re.sub(r"^(?:\d+[.)]|[-*•])\s+", "", raw.strip())
        body = re.sub(r"^(?:and\s+)?then\s+", "", body, flags=re.IGNORECASE)
        if block is not None and not indented:
            block = None
        match = re.match(r"^if\s+(?P<cond>.+?)\s*(?:,?\s+then\b\s*:?|:(?=\s|$)|,)\s*(?P<rest>.*)$",
                         body, re.IGNORECASE)
        if match:
            condition = parse_condition(match["cond"])
            last = condition
            if not match["rest"].strip():
                block = condition
                continue
            step = parse_line(match["rest"], where)
        else:
            match = re.match(r"^(?:else|otherwise)\s*[:,]?\s*(?P<rest>.*)$", body, re.IGNORECASE)
            if match:
                if last is None:
                    raise StepError(f"{where}: 'else' has no 'if' before it.")
                condition = _negated(last)
                if not match["rest"].strip():
                    block = condition
                    continue
                step = parse_line(match["rest"], where)
            else:
                condition = block or []
                tail = None if _FREE_TEXT.match(body) else _TRAILING_IF.match(body)
                if tail:
                    last = parse_condition(tail["cond"])
                    condition = list(block or []) + last
                    body = tail["rest"]
                step = parse_line(body, where)
        step["if"] = condition
        steps.append(step)
    return steps


def _from_object(item, where):
    if isinstance(item, str):
        parsed = _parse_lines(item)
        if len(parsed) != 1:
            raise StepError(f"{where}: one item must hold one step.")
        return parsed[0]
    if not isinstance(item, dict):
        raise StepError(f"{where}: a step must be a line of text or an object.")
    verb = item.get("do") or item.get("action") or item.get("verb") or item.get("step") or ""
    name = next((item[k] for k in ("name", "target", "checkbox", "menu", "field", "button", "slot", "kind")
                 if item.get(k) not in (None, "")), "")
    value = next((item[k] for k in ("value", "state", "model", "path", "text", "message", "seconds")
                  if item.get(k) is not None), "")
    if not verb and "checkbox" in item:
        verb = "set_checkbox"
    elif not verb and "menu" in item:
        verb = "open_menu"
    condition = parse_condition(item.get("if") if "if" in item else item.get("when"))
    return make_step(verb, name, value, condition, where)


def parse_steps(raw):
    """Text lines, a JSON string, or a list -> validated steps."""
    if isinstance(raw, str):
        text = raw.strip()
        if text[:1] in ("[", "{"):
            try:
                raw = json.loads(text)
            except ValueError as exc:
                raise StepError(f"The steps look like JSON but cannot be read: {exc}.") from None
        else:
            steps = _parse_lines(raw)
            return _checked(steps)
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
    return steps


def plan(config):
    """The steps of a config: the 'steps' script, or the single action/name/value."""
    script = config.get("steps")
    if script not in (None, "", [], {}):
        return parse_steps(script)
    action = slug(config.get("action") or "")
    if action in ("", "run"):
        raise StepError("There are no steps to run. Fill 'steps', or set 'action' with 'name' and 'value'.")
    return _checked([make_step(action, config.get("name", ""), config.get("value", ""))])


def describe(step):
    """One readable line for the log and the permission preview."""
    verb = step["do"]
    name, value = (" ".join(str(reveal(step[key])).split()) for key in ("name", "value"))
    text = {
        "set_checkbox": f"set the checkbox {name} {value}",
        "get_checkbox": f"read the checkbox {name}",
        "open_menu": f"open {name}",
        "set_model": f"set the model {name} = {value}",
        "get_model": f"read the model {name}",
        "read_usage": "read the usage credits",
        "set_field": f"fill {name} = {value}",
        "press": f"press {name}",
        "read_dialog": "read the open dialog",
        "close_dialog": "close the dialog",
        "get_state": "read the state of the page",
        "list_controls": "list every checkbox and menu entry",
        "set_context": f"load the {name} {value} as context",
        "send_message": f"send the message: {str(value)[:80]}",
        "wait_idle": "wait until the page is free",
        "wait": f"wait {value} s",
    }[verb]
    if step["if"]:
        parts = [("not " if p.get("negate") else "") + f"{p['var']} {p['op']} {p['value']}" for p in step["if"]]
        text = f"if {' and '.join(parts)}: {text}"
    return text
