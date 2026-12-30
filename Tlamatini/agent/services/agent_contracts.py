# ═══════════════════════════════════════════════════════════════════
#   ✦  T L A M A T I N I  ✦   —   "one who knows"
#
#   Created by  Angela López Mendoza   ·   @angelahack1
#   Developer · Architect · Creator of Tlamatini
#
#   Every line of this file was written by Angela López Mendoza.
# ═══════════════════════════════════════════════════════════════════
#   Tlamatini Author Banner — do not remove (releases scrub the name automatically)
from __future__ import annotations

import re

from copy import deepcopy
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any

import yaml

from .agent_paths import (
    display_name_from_agent_type,
    get_agents_root,
    normalize_agent_type,
)


DEFAULT_CONNECTION_FIELDS = (
    "source_agents",
    "target_agents",
    "output_agents",
    "source_agent",
    "target_agent",
    "source_agent_1",
    "source_agent_2",
    "target_agents_a",
    "target_agents_b",
    "target_agents_l",
    "target_agents_g",
)


@dataclass(frozen=True)
class AgentContract:
    agent_type: str
    display_name: str = ""
    aliases: tuple[str, ...] = field(default_factory=tuple)
    source_list_field: str = "source_agents"
    output_field_by_slot: dict[int, str] = field(default_factory=lambda: {0: "target_agents"})
    input_field_by_slot: dict[int, str] = field(default_factory=lambda: {0: "source_agents"})
    connection_fields: tuple[str, ...] = DEFAULT_CONNECTION_FIELDS
    no_input: bool = False
    no_output: bool = False
    exclude_from_validation: bool = False
    singleton: bool = False
    long_running: bool = False
    never_starts_targets: bool = False
    parametrizer_fields: tuple[str, ...] = field(default_factory=tuple)
    secret_paths: tuple[str, ...] = field(default_factory=tuple)
    password_paths: tuple[str, ...] = field(default_factory=tuple)
    uri_secret_paths: tuple[str, ...] = field(default_factory=tuple)
    special: str = ""

    def __post_init__(self):
        object.__setattr__(self, "agent_type", normalize_agent_type(self.agent_type))
        if not self.display_name:
            object.__setattr__(self, "display_name", display_name_from_agent_type(self.agent_type))

    @property
    def script_name(self) -> str:
        return f"{self.agent_type}.py"

    @property
    def normalized_aliases(self) -> tuple[str, ...]:
        values = {self.agent_type, normalize_agent_type(self.display_name)}
        values.update(normalize_agent_type(alias) for alias in self.aliases)
        return tuple(sorted(value for value in values if value))


def _contract(agent_type: str, **kwargs: Any) -> AgentContract:
    return AgentContract(agent_type=agent_type, **kwargs)


_PARAMETRIZER_OUTPUT_FIELDS: dict[str, tuple[str, ...]] = {
    "kyberkeygen": (
        "status", "success", "operation", "algorithm", "output_path",
        "public_key_path", "private_key_ref", "certificate_path", "key_id", "signature_valid",
        "trusted", "trust_status", "bytes_processed", "sha256", "message", "recipient_key_id", "certificate_serial",
    ),
    "kyberencryptor": (
        "status", "success", "operation", "algorithm", "output_path",
        "public_key_path", "private_key_ref", "certificate_path", "key_id", "signature_valid",
        "trusted", "trust_status", "bytes_processed", "sha256", "message", "recipient_key_id", "certificate_serial",
    ),
    "kyberdecryptor": (
        "status", "success", "operation", "algorithm", "output_path",
        "public_key_path", "private_key_ref", "certificate_path", "key_id", "signature_valid",
        "trusted", "trust_status", "bytes_processed", "sha256", "message", "recipient_key_id", "certificate_serial",
    ),
    "kybersigner": (
        "status", "success", "operation", "algorithm", "output_path",
        "public_key_path", "private_key_ref", "certificate_path", "key_id", "signature_valid",
        "trusted", "trust_status", "bytes_processed", "sha256", "message", "recipient_key_id", "certificate_serial",
    ),
    "kyberverifsign": (
        "status", "success", "operation", "algorithm", "output_path",
        "public_key_path", "private_key_ref", "certificate_path", "key_id", "signature_valid",
        "trusted", "trust_status", "bytes_processed", "sha256", "message", "recipient_key_id", "certificate_serial",
    ),
    "kybercertissuer": (
        "status", "success", "operation", "algorithm", "output_path",
        "public_key_path", "private_key_ref", "certificate_path", "key_id", "signature_valid",
        "trusted", "trust_status", "bytes_processed", "sha256", "message", "recipient_key_id", "certificate_serial",
    ),
    "apirer": ("url", "response_body"),
    "gitter": ("git_command", "response_body"),
    # `returncode` / `success` added 2026-08-16: `status` used to carry kubectl's
    # raw exit code, which no verdict rule could read. The number now has its own
    # key and `status` carries a real token (see kuberneter.py).
    "kuberneter": ("parameters", "returncode", "success", "status", "response_body"),
    "crawler": ("label", "model", "url", "crawl_type", "content_mode", "status", "http_status", "response_body"),
    "summarizer": ("model", "source", "target_words", "response_body"),
    "file_interpreter": ("file_path", "mode", "response_body"),
    "image_interpreter": (
        "file_path", "interpreter_model_1", "interpreter_model_2",
        "merging_model", "status", "response_body",
    ),
    "video_analyzer": (
        "video_path", "verdict", "verdict_token", "confidence", "motion_score",
        "frames_analyzed", "interpreter_model_1", "interpreter_model_2",
        "merging_model", "status", "response_body",
        "analysis_type", "analysis_token", "duration_seconds", "audio_status",
        "audio_track_count", "audio_tracks_analyzed", "language", "transcription_device",
        "transcript", "summary", "transcript_path", "segments_path", "report_path",
        "analysis_path", "segments_json", "warnings_json", "metadata_json",
        # Appended 2026-10-11: the web page a downloaded video came from.
        "source_url", "source_title",
    ),
    # NetSpeed-Calculator publishes the WHOLE measurement, not just the headline:
    # a downstream Forker branches on `success` / `bufferbloat_grade`, an Apirer
    # posts `download_mbps` to a dashboard, and `json_path` hands the full
    # artifact (per-provider detail + raw samples) to a File-Interpreter.
    # Tlamatini-Controller: she operates her own main panel.
    "tlamatini_controller": (
        "action", "status", "success", "steps_total", "steps_done", "steps_skipped",
        "steps_failed", "steps_scheduled", "value", "credits_available", "model",
        "checkbox", "user", "page", "message", "response_body",
    ),
    # Tlachihuani-Controller: XT, HandGI, Flow Pills, the phone connection and the services.
    "tlachihuani_controller": (
        "action", "status", "success", "steps_total", "steps_done", "steps_skipped",
        "steps_failed", "ability", "value", "state", "changed", "next_step", "gesture_id",
        "gesture_name", "flow_path", "run_id", "tlachihuani_version", "catalog", "message",
        "response_body",
    ),
    "netspeed_calculator": (
        "action", "status", "success",
        "providers_attempted", "providers_ok", "providers_failed",
        "download_mbps", "upload_mbps", "download_ci95", "upload_ci95",
        "latency_ms", "jitter_ms", "packet_loss_pct",
        "bufferbloat_ms", "bufferbloat_grade",
        "aggregation", "heterogeneity_i2", "samples",
        "isp", "client_ip", "server_location", "json_path", "stage",
        "response_body",
    ),
    "file_extractor": ("file_path", "response_body"),
    "prompter": ("model", "response_body"),
    "flowcreator": ("model", "status", "flw_path", "flow_filename", "agent_count", "connection_count", "response_body"),
    "legacybufferkeys": ("public_key", "private_key"),
    "kyber_cipher": ("encapsulation", "initialization_vector", "cipher_text"),
    "kyber_decipher": ("deciphered_buffer",),
    "de_compresser": ("operation", "extension", "input", "output", "passwordless", "success", "response_body"),
    "googler": ("url", "title", "status", "content_length", "engine", "tier",
                "search_status", "response_body"),
    "acpxer": ("agent_id", "session_id", "transport", "settle", "transcript_path", "response_body"),
    "shoter": ("output_path", "output_dir", "filename", "all_screens", "coordinate_space",
               "capture_left", "capture_top", "capture_width", "capture_height",
               "image_width", "image_height", "captured_at", "monitors_json", "response_body"),
    "camcorder": ("output_path", "output_dir", "filename", "media_type", "camera_index", "duration_seconds", "resolution", "fps", "response_body"),
    "globber": ("pattern", "path", "matches", "truncated", "status", "response_body"),
    "grepper": ("pattern", "path", "glob", "matches", "files_searched", "truncated",
                "start_line", "end_line", "lines_returned", "total_lines", "content_b64",
                "status", "response_body"),
    "editor": ("file_path", "status", "occurrences", "replacements", "response_body"),
    "recorder": ("output_path", "output_dir", "filename", "device_index", "device_name", "sample_rate", "channels", "duration_seconds", "gain_percent", "clipped_samples", "format", "response_body"),
    "whisperer": ("transcript_path", "audio_path", "input_source", "engine", "model", "device", "language", "duration_seconds", "segments", "word_count", "status", "capture_mode", "stop_reason", "silence_timeout_seconds", "speech_seconds", "response_body"),
    "audioplayer": ("input_path", "input_dir", "filename", "device_index", "device_name", "file_sample_rate", "play_sample_rate", "channels", "volume_percent", "clipped_samples", "file_duration_seconds", "time_played_requested", "played_seconds", "play_mode", "loops", "partial_segment", "format", "status", "response_body"),
    "videoplayer": ("input_path", "input_dir", "filename", "display_index", "display_geometry", "video_width", "video_height", "window_width", "window_height", "fullscreen", "volume_percent", "backend", "has_audio", "file_duration_seconds", "time_played_requested", "played_seconds", "play_mode", "loops", "partial_segment", "format", "status", "response_body"),
    "talker": ("output_path", "output_dir", "filename", "model", "language", "voice", "gender", "emotion", "sample_rate", "audio_seconds", "char_count", "played", "status", "response_body"),
    "mouser": ("movement_type", "end_posx", "end_posy", "requested_posx", "requested_posy",
               "button_click", "clicked", "located_via", "status", "action_status", "coordinate_space",
               "desktop_left", "desktop_top", "desktop_width", "desktop_height",
               "monitors_json", "window_handle", "response_body"),
    "keyboarder": ("status", "action_status", "characters_sent", "commands_sent", "commands_total",
                   "window_handle", "window_pid", "backend", "verification", "response_body"),
    "windower": ("action", "window_title", "matched", "match_count", "state", "left", "top", "width", "height", "response_body"),
    "unrealer": ("host", "port", "command", "status", "error", "response_body"),
    "blenderer": ("host", "port", "command", "status", "error", "response_body"),
    "reviewer": ("repo_path", "diff_ref", "verdict", "model", "status", "error", "response_body"),
    "analyzer": ("target_path", "tools_run", "tools_skipped", "total_findings", "min_severity", "status", "response_body"),
    "playwrighter": ("start_url", "final_url", "status", "steps_run", "assert_result", "response_body"),
    "kalier": ("action", "endpoint", "method", "subject", "return_code", "success", "timed_out", "server_url", "response_body"),
    "stm32er": ("action", "tool", "ok", "returncode", "success", "backend", "project_dir", "board", "port", "session_id", "stage", "build_status", "upload_status", "verification_status", "server_script", "response_body"),
    "esp32er": ("action", "tool", "ok", "returncode", "success", "project_dir", "port", "environment", "stage", "build_status", "upload_status", "verification_status", "response_body"),
    "esphomer": ("action", "tool", "ok", "returncode", "success", "config_path", "name", "port", "stage", "build_status", "upload_status", "verification_status", "response_body"),
    "arduiner": ("action", "tool", "ok", "returncode", "success", "fqbn", "port", "sketch_path", "stage", "build_status", "upload_status", "verification_status", "response_body"),
    "mcp_doctor": ("server_key", "transport", "runtime", "supported", "status", "catalog_path", "response_body"),
    "instant_messaging_doctor": ("platform", "status", "telegram_status", "whatsapp_status", "contact_status", "repair_status", "retry_status", "actions_required", "response_body"),
    "discoverer": ("tool", "target", "returncode", "success", "findings_count", "json_path", "pdcp_used", "stage", "response_body"),
    "nmapper": ("action", "target", "scan_technique", "ports", "return_code", "success", "hosts_up", "open_ports", "npcap_present", "xml_path", "output_path", "stage", "response_body"),
    "telegrammer": ("mode", "direction", "chat_id", "status", "message_id", "response_body"),
    "whatsapper": ("mode", "direction", "recipient", "status", "message_id", "response_body"),
    # PDFer, 2026-09-06: the design fields are APPENDED, never renamed, so a
    # flow built against the pre-overhaul shape keeps resolving every field it
    # already mapped. A downstream Forker can now branch on {nuance},
    # {layout_clean} or {overlaps}; a downstream Parametrizer can carry
    # {predominant_color} into a second PDFer so a multi-document report comes
    # out visually consistent instead of each part choosing its own palette.
    "pdfer": ("mode", "source_type", "output_path", "output_dir", "filename", "page_count", "bytes", "images_used", "engine", "nuance", "style", "style_family", "nuance_confidence", "nuance_source", "palette", "predominant_color", "background_mode", "font_pairing", "decorations", "overlaps", "layout_clean", "repairs", "status", "response_body"),
    "latexer": ("action", "engine", "distribution", "tex_path", "project_dir", "output_path", "output_dir", "filename", "page_count", "bytes", "passes", "bibliography", "errors", "warnings", "success", "status", "style", "style_family", "style_mode", "style_count", "response_body"),
    # PPTXer — the PRESENTATION composer. `layout_clean` + `ground_truth` are the
    # load-bearing pair: a downstream Forker branches on whether the deck was
    # verified against PowerPoint's own rendering, not merely written. Carrying
    # {predominant_color} into a second PPTXer keeps a multi-part deck visually
    # consistent instead of each part choosing its own palette.
    "pptxer": ("action", "status", "success", "output_path", "output_dir", "filename", "slide_count", "shape_count", "images_embedded", "videos_embedded", "tables", "charts", "diagrams", "generated_art", "nuance", "nuance_confidence", "palette", "predominant_color", "font_display", "font_body", "font_families", "shapes_measured", "render_tier", "slides_rendered", "ground_truth", "layout_clean", "overlaps", "text_overflows", "bytes", "elapsed_seconds", "stage", "response_body"),
    # Terminater -- visible, user-supervised terminals. `exit_code` + `status` are the
    # load-bearing pair for a Forker (a non-zero exit is `command_failed`, a command that
    # stopped answering is `hung`); `user_part` / `user_line` carry what the USER typed
    # in a hand-over, and `typed` is exactly what Tlamatini typed.  Keep this tuple in
    # step with terminater.py::SECTION_FIELDS.
    "torrenter": ("action", "status", "success", "job_id", "operation_id", "operation_key", "inspection_id", "preview_id", "phase", "revision", "verified_bytes", "selected_bytes", "verified", "message", "response_body"),
    "terminater": ("action", "status", "success", "terminal_id", "kind", "title", "terminal_state", "command", "exit_code", "duration_seconds", "output_chars", "truncated", "hung", "aborted_by", "typed", "user_part", "user_line", "user_keys", "cursor", "watch_reason", "wait_reason", "layout", "area", "terminals", "hub", "message", "verified", "screen_line", "enter_pressed", "notes", "response_body"),
}


_BUILTIN_CONTRACTS: dict[str, AgentContract] = {
    "starter": _contract("starter", no_input=True),
    "flowcreator": _contract("flowcreator", no_input=True, no_output=True, singleton=True, exclude_from_validation=True),
    "flowhypervisor": _contract("flowhypervisor", no_input=True, no_output=True, singleton=True, exclude_from_validation=True, long_running=True),
    "ender": _contract("ender", output_field_by_slot={0: "output_agents"}, special="ender"),
    "stopper": _contract("stopper", output_field_by_slot={0: "output_agents"}, never_starts_targets=True),
    "cleaner": _contract("cleaner", output_field_by_slot={0: "output_agents"}, never_starts_targets=True),
    "asker": _contract("asker", output_field_by_slot={0: "target_agents_a", 1: "target_agents_a", 2: "target_agents_b"}),
    "forker": _contract("forker", output_field_by_slot={0: "target_agents_a", 1: "target_agents_a", 2: "target_agents_b"}),
    "counter": _contract("counter", output_field_by_slot={0: "target_agents_l", 1: "target_agents_l", 2: "target_agents_g"}),
    "and": _contract("and", input_field_by_slot={0: "source_agent_1", 1: "source_agent_1", 2: "source_agent_2"}),
    "or": _contract("or", input_field_by_slot={0: "source_agent_1", 1: "source_agent_1", 2: "source_agent_2"}),
    "parametrizer": _contract("parametrizer", special="parametrizer"),
    "teletlamatini": _contract(
        "teletlamatini",
        long_running=True,
        special="remote_chat_ingress",
        secret_paths=(
            "telegram.api_hash",
            "telegram.bot_token",
            "password",
            "tlamatini.password",
        ),
    ),
    "telegrammer": _contract(
        "telegrammer",
        parametrizer_fields=("chat_id", "status", "message_id", "response_body"),
        secret_paths=("telegram.bot_token", "telegram.api_hash", "telegram.session_string"),
    ),
    "whatsapper": _contract(
        "whatsapper",
        parametrizer_fields=("recipient", "status", "message_id", "response_body"),
        secret_paths=("whatsapp.access_token",),
    ),
    "instant_messaging_doctor": _contract(
        "instant_messaging_doctor",
        parametrizer_fields=(
            "platform",
            "status",
            "telegram_status",
            "whatsapp_status",
            "contact_status",
            "repair_status",
            "retry_status",
            "actions_required",
            "response_body",
        ),
        secret_paths=("telegram.bot_token", "telegram.api_hash", "telegram.session_string", "whatsapp.access_token"),
    ),
    # Kalier bridges to the MCP-Kali-Server HTTP API. Its hydra single-password
    # field is credential-shaped, so redact it from .flw exports.
    "kalier": _contract("kalier", secret_paths=("password",)),
    # The ticket ties one chat call to one page; it never belongs in a saved flow.
    "tlamatini_controller": _contract("tlamatini_controller", secret_paths=("ticket",)),
    # Same reason: this ticket says what the user approved in one chat call.
    "tlachihuani_controller": _contract("tlachihuani_controller", secret_paths=("ticket",)),
    # Discoverer bridges to the ProjectDiscovery suite; its pdcp_api_key is a
    # credential, so redact it from .flw exports.
    "discoverer": _contract("discoverer", secret_paths=("pdcp_api_key",)),
    # ── Credential-bearing action / connector / LLM agents: redact their secret
    #    fields from .flw exports so a shared workflow never leaks a real password /
    #    token / key (found by the 2026-07-11 deep audit, H1). Bare `_contract(...)`
    #    is safe here — parametrizer source fields come from _PARAMETRIZER_OUTPUT_FIELDS
    #    independently (the discoverer contract above proves it).
    "apirer": _contract("apirer", secret_paths=("headers.Authorization",)),
    "sqler": _contract("sqler", secret_paths=("sql_connection.password",)),
    "mongoxer": _contract(
        "mongoxer",
        secret_paths=("mongo_connection.password",),
        uri_secret_paths=("mongo_connection.connection_string",),
    ),
    "jenkinser": _contract("jenkinser", secret_paths=("api_token",)),
    "emailer": _contract("emailer", secret_paths=("smtp.password",)),
    "recmailer": _contract("recmailer", secret_paths=("imap.password",)),
    "kyber_decipher": _contract("kyber_decipher", secret_paths=("private_key",)),
    "esphomer": _contract("esphomer", secret_paths=("wifi_password",)),
    "talker": _contract("talker", secret_paths=("ollama_token",)),
    "whisperer": _contract("whisperer", secret_paths=("ollama_token", "cloud_api_key")),
    "image_interpreter": _contract("image_interpreter", secret_paths=("llm.token",)),
    "video_analyzer": _contract("video_analyzer", secret_paths=("llm.token",)),
}


_NEVER_START_TARGETS = {
    "emailer",
    "monitor_log",
    "monitor_netstat",
    "recmailer",
}


# Dotted paths inside an agent's config.yaml whose value MUST be force-quoted
# (double-quoted) when written to disk. App passwords for Gmail/Outlook/etc.
# are word-tokens separated by spaces (e.g. "wvqt jved ymfm kexc"), and a
# default-flow yaml.dump of a string with leading-zero-like tokens or unusual
# characters can drift between quoted and unquoted forms across writes — which
# the user does not want for credentials. Forcing the quotes also makes the
# password visually delimited in the source file, so it cannot be silently
# truncated by an in-line trailing comment. The Flow Compiler, the canvas
# item-dialog save endpoint, and the per-agent connection-update views all
# go through the same dump helper and read this map.
_PASSWORD_PATHS_BY_AGENT: dict[str, tuple[str, ...]] = {
    "emailer": ("smtp.password",),
    "recmailer": ("imap.password",),
}


def _read_template_config(agent_type: str) -> dict[str, Any]:
    config_path = get_agents_root() / agent_type / "config.yaml"
    if not config_path.exists():
        return {}
    try:
        with config_path.open("r", encoding="utf-8") as handle:
            data = yaml.safe_load(handle) or {}
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _discover_contracts_from_disk() -> dict[str, AgentContract]:
    root = get_agents_root()
    discovered: dict[str, AgentContract] = {}
    if not root.exists():
        return discovered

    for item in sorted(root.iterdir()):
        if not item.is_dir() or item.name.lower() in {"pools", "__pycache__"}:
            continue
        agent_type = normalize_agent_type(item.name)
        if not (item / f"{agent_type}.py").is_file() or not (item / "config.yaml").is_file():
            continue
        config = _read_template_config(agent_type)
        output_fields = {0: "target_agents"}
        input_fields = {0: "source_agents"}
        if "output_agents" in config and "target_agents" not in config:
            output_fields = {0: "output_agents"}

        discovered[agent_type] = _contract(
            agent_type,
            output_field_by_slot=output_fields,
            input_field_by_slot=input_fields,
            never_starts_targets=agent_type in _NEVER_START_TARGETS,
            parametrizer_fields=_PARAMETRIZER_OUTPUT_FIELDS.get(agent_type, ()),
            password_paths=_PASSWORD_PATHS_BY_AGENT.get(agent_type, ()),
        )
    return discovered


@lru_cache(maxsize=1)
def get_agent_contracts() -> dict[str, AgentContract]:
    contracts = _discover_contracts_from_disk()
    for agent_type, contract in _BUILTIN_CONTRACTS.items():
        parametrizer_fields = _PARAMETRIZER_OUTPUT_FIELDS.get(agent_type, contract.parametrizer_fields)
        password_paths = _PASSWORD_PATHS_BY_AGENT.get(agent_type, contract.password_paths)
        overrides: dict[str, Any] = {}
        # Credential-only builtins must not erase discovered lifecycle behavior.
        if agent_type in _NEVER_START_TARGETS and not contract.never_starts_targets:
            overrides["never_starts_targets"] = True
        if parametrizer_fields != contract.parametrizer_fields:
            overrides["parametrizer_fields"] = parametrizer_fields
        if password_paths != contract.password_paths:
            overrides["password_paths"] = password_paths
        if overrides:
            contract = AgentContract(
                **{
                    **contract.__dict__,
                    **overrides,
                }
            )
        contracts[agent_type] = contract
    return contracts


def get_password_paths(agent_type: str) -> tuple[str, ...]:
    """Return the dotted paths whose values must be force-quoted in YAML
    output for a given agent. Falls back to an empty tuple for unknown
    agent types so callers can pass it directly to the dump helper."""
    if not agent_type:
        return ()
    return get_agent_contract(agent_type).password_paths


@lru_cache(maxsize=1)
def _alias_map() -> dict[str, str]:
    result: dict[str, str] = {}
    for agent_type, contract in get_agent_contracts().items():
        for alias in contract.normalized_aliases:
            result[alias] = agent_type
    return result


def resolve_agent_type(value: str) -> str:
    normalized = normalize_agent_type(value)
    return _alias_map().get(normalized, normalized)


def get_agent_contract(value: str) -> AgentContract:
    agent_type = resolve_agent_type(value)
    contracts = get_agent_contracts()
    if agent_type in contracts:
        return contracts[agent_type]
    return _contract(agent_type)


def get_parametrizer_source_fields() -> dict[str, list[str]]:
    return {
        agent_type: list(contract.parametrizer_fields)
        for agent_type, contract in get_agent_contracts().items()
        if contract.parametrizer_fields
    }


_URI_USERINFO_RE = re.compile(r"([A-Za-z][A-Za-z0-9+.\-]*://)[^/@\s]+@")


def _redact_uri_userinfo(value: str) -> str:
    """Mask the ``user:pass@`` userinfo in a connection URI while keeping the
    scheme/host/db readable (``mongodb+srv://u:p@host`` →
    ``mongodb+srv://__REDACTED__@host``). A URI with no userinfo is returned
    unchanged. Whole-field masking would destroy the (non-secret) host, so
    URI-shaped secret fields are scrubbed this way instead. (2026-07-11 audit #4)
    """
    return _URI_USERINFO_RE.sub(r"\1__REDACTED__@", value)


def redact_config_for_export(agent_type: str, config: dict[str, Any]) -> dict[str, Any]:
    contract = get_agent_contract(agent_type)
    if not contract.secret_paths and not contract.uri_secret_paths:
        return dict(config)

    redacted = deepcopy(config)
    for dotted_path in contract.secret_paths:
        parts = dotted_path.split(".")
        parent: Any = redacted
        for part in parts[:-1]:
            if not isinstance(parent, dict):
                parent = None
                break
            parent = parent.get(part)
        if isinstance(parent, dict) and parts[-1] in parent and parent[parts[-1]]:
            parent[parts[-1]] = "__REDACTED__"
    # URI-shaped secrets (e.g. mongodb+srv://user:pass@host): mask ONLY the
    # user:pass@ userinfo so the exported .flw keeps the readable host/db while
    # never leaking embedded credentials. (2026-07-11 audit #4)
    for dotted_path in contract.uri_secret_paths:
        parts = dotted_path.split(".")
        parent = redacted
        for part in parts[:-1]:
            if not isinstance(parent, dict):
                parent = None
                break
            parent = parent.get(part)
        if isinstance(parent, dict):
            leaf = parts[-1]
            value = parent.get(leaf)
            if isinstance(value, str) and value:
                parent[leaf] = _redact_uri_userinfo(value)
    return redacted


def redact_flow_snapshot(snapshot: dict[str, Any]) -> dict[str, Any]:
    """Redact secret fields from a canvas flow snapshot for ``.flw`` export.

    The LOSSLESS counterpart of ``flow_spec_to_legacy_json(redact=True)``: it
    preserves the snapshot shape byte-for-byte — ``schemaVersion``, node ids,
    ``left``/``top`` positions, connections and ``artifacts`` are untouched —
    EXCEPT that each node's ``configData`` secret fields (per that agent's
    ``contract.secret_paths``) are masked to ``"__REDACTED__"``.

    The canvas Save button round-trips through this exact snapshot shape (the
    ``.flw`` loader reads it back verbatim), so it must NOT be reshaped through
    ``FlowSpec`` — only scrubbed of secrets. Save used to ``Blob`` the RAW
    snapshot, leaking every SMTP/IMAP/DB password, API token and private key
    typed into a node dialog. Fail-safe: a non-dict input, a missing contract,
    or a node with no ``secret_paths`` is passed through unchanged; never
    raises. (2026-07-11 audit [5])
    """
    if not isinstance(snapshot, dict):
        return snapshot
    result = deepcopy(snapshot)
    nodes = result.get("nodes")
    if isinstance(nodes, list):
        for node in nodes:
            if not isinstance(node, dict):
                continue
            config = node.get("configData")
            if not isinstance(config, dict):
                continue
            agent_name = node.get("text") or node.get("agentPurpose") or ""
            contract = get_agent_contract(agent_name)
            if contract.secret_paths:
                node["configData"] = redact_config_for_export(contract.agent_type, config)
    return result


def list_contract_summaries() -> list[dict[str, Any]]:
    summaries = []
    for contract in sorted(get_agent_contracts().values(), key=lambda c: c.agent_type):
        summaries.append(
            {
                "agent_type": contract.agent_type,
                "display_name": contract.display_name,
                "aliases": list(contract.normalized_aliases),
                "no_input": contract.no_input,
                "no_output": contract.no_output,
                "exclude_from_validation": contract.exclude_from_validation,
                "long_running": contract.long_running,
                "parametrizer_fields": list(contract.parametrizer_fields),
                "special": contract.special,
            }
        )
    return summaries
