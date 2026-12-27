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
