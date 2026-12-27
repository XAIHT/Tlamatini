# ═══════════════════════════════════════════════════════════════════
#   ✦  T L A M A T I N I  ✦   —   "one who knows"
#
#   Created by  Angela López Mendoza   ·   @angelahack1
#   Developer · Architect · Creator of Tlamatini
#
#   Every line of this file was written by Angela López Mendoza.
# ═══════════════════════════════════════════════════════════════════
#   Tlamatini Author Banner — do not remove (releases scrub the name automatically)
import os
import re
import sys
import json
import logging
import concurrent.futures
from typing import List
from ..global_state import global_state
from ..models import LLMProgram
from ..chat_agent_registry import get_wrapped_agent_security_hints
from .. import inet_determiner
from .. import web_search_llm
from ..path_guard import is_path_allowed, REJECTION_MESSAGE
from .utils import _approx_tokens
from .directory_listing import available_directories_reply

try:
    import nltk
    try:
        nltk.data.find('tokenizers/punkt')
    except Exception:
        try:
            nltk.download('punkt', quiet=True)
        except Exception:
            pass
    try:
        nltk.data.find('taggers/averaged_perceptron_tagger')
    except Exception:
        for _pkg in ('averaged_perceptron_tagger', 'averaged_perceptron_tagger_eng'):
            try:
                nltk.download(_pkg, quiet=True)
                break
            except Exception:
                continue
except Exception:
    nltk = None

if getattr(sys, 'frozen', False):
    application_path = os.path.dirname(sys.executable)
else:
    application_path = os.path.dirname(os.path.abspath(__file__))
    application_path = os.path.dirname(application_path)

# ── Cancellation (Angela, 2026-07-14) ──────────────────────────────────────
# The cancel primitives now live in ``agent/cancellation.py`` as a PER-USER RUN
# EPOCH LATCH, not a process-global boolean with a ~20 ms lifetime. Re-exported
# here so every existing importer (consumers.py, rag/__init__.py) keeps working
# unchanged. Read that module's docstring before touching any of this: the old
# boolean was cleared by the cancel handler itself (consumers Step 8) and again
# at the top of every ask_rag, which is exactly why a cancelled Multi-Turn run
# came back to life and kept flipping the Send button back to "Cancel" forever.
from ..cancellation import (  # noqa: E402,F401  (re-export — import order is deliberate)
    begin_llm_run,
    clear_cancel_generation,
    current_run_epoch,
    is_generation_cancelled,
    is_run_cancelled,
    request_cancel_generation,
)

def get_program_by_name(programName):
    """Retrieve a program by its name from the database.

    COLLISION-PROOF (Angela, 2026-09-06): `.get()` raised
    MultipleObjectsReturned - which this `except DoesNotExist` would NOT have
    caught - when two code blocks of the same answer shared one
    `<timestamp>_<name>` key. Newest row wins; missing still returns None.
    See services/response_parser._uniquify_name.
    """
    return LLMProgram.objects.filter(programName=programName).order_by('-idProgram').first()

def tokenCounterOfAsk(question: str):
    """
    Fast local token estimate.  Uses the char-based heuristic (~1 token per
    4 chars) which is sufficient for the input-length gate check.  This
    avoids an HTTP round-trip to Ollama /api/tokenize on every single query.
    """
    num_tokens = _approx_tokens(question)
    print(f"Number of tokens in input (estimated): {num_tokens}")
    return num_tokens

def is_valid_prompt(text: str) -> bool:
    """
    Analyzes a string to determine if it's a question or a prompt.
    """
    if not isinstance(text, str) or not text.strip():
        return False

    normalized_text = text.lower().strip()

    if normalized_text.endswith('?'):
        return True

    # People often explain the situation before asking for an action. The
    # legacy first-word check rejected "This is a check. Reply with ..." before
    # the model ever saw it. Evaluate each sentence/paragraph using the same
    # prompt-shape rules; filesystem access validation still runs separately.
    clauses = re.split(r'(?:[.!?]\s+|\n+)', normalized_text)
    if len(clauses) > 1 and any(is_valid_prompt(clause) for clause in clauses):
        return True

    tokens: List[str]
    if nltk is not None:
        try:
            tokens = nltk.word_tokenize(normalized_text)
        except Exception:
            tokens = normalized_text.split()
    else:
        tokens = normalized_text.split()
    if not tokens:
        return False
    if tokens[0] == 'please':
        tokens = tokens[1:]
        if not tokens:
            return False

    question_words = [
        'what', 'who', 'where', 'when', 'why', 'how', 'which', 'whose',
        'is', 'are', 'am', 'was', 'were', 'do', 'does', 'did', 'have', 'has', 'had',
        'can', 'could', 'will', 'would', 'should', 'may', 'might', 'must', 'shall',
        'code', 'codify', 'program', 'make', 'implement', 'create', 'build', 'develop', 'design',
        'write', 'generate', 'produce', 'construct', 'draft', 'compose',
        'list', 'enumerate', 'display', 'show', 'view', 'explain', 'describe', 'tell', 'provide', 'give',
        'find', 'search', 'locate', 'identify', 'determine', 'calculate', 'compute',
        'analyze', 'review', 'check', 'verify', 'validate', 'test', 'debug', 'fix', 'repair',
        'modify', 'update', 'change', 'improve', 'optimize', 'refactor', 'enhance',
        'document', 'comment', 'annotate', 'summarize', 'outline', 'help', 'assist',
        'execute', 'run', 'analyze', 'review', 'check', 'verify', 'validate', 'test', 'debug', 'fix', 'repair',
        'modify', 'update', 'change', 'improve', 'optimize', 'refactor', 'enhance',
        'document', 'comment', 'annotate', 'summarize', 'outline', 'help', 'assist', 'stop', 'terminate', 'kill',
        'unzip', 'decompile', 'decompress',
        'parametrize', 'parametrise', 'start', 'start-up', 'get',
        'reply', 'respond', 'answer',
    ]

    multiword_patterns = [
        'tell me', 'show me', 'provide me', 'give me', 'help me', 'can you',
        'could you', 'would you', 'please help', 'please show', 'please explain',
        'please analyze', 'please review', 'please check', 'please verify', 'please validate', 'please test', 'please debug', 'please fix', 'please repair',
        'please modify', 'please update', 'please change', 'please improve', 'please optimize', 'please refactor', 'please enhance',
        'please document', 'please comment', 'please annotate', 'please summarize', 'please outline', 'please help', 'please assist', 'please unzip', 'please decompile',
    ]

    if tokens[0] in question_words:
        return True

    for pattern in multiword_patterns:
        pattern_words = pattern.split()
        if len(tokens) >= len(pattern_words):
            if tokens[:len(pattern_words)] == pattern_words:
                return True

    first_word_tag = None
    if nltk is not None:
        try:
            pos_tags = nltk.pos_tag(tokens)
            first_word_tag = pos_tags[0][1] if pos_tags else None
        except Exception:
            first_word_tag = None

    if first_word_tag in ['MD', 'VBP', 'VBZ', 'VBD']:
        return True

    if first_word_tag == 'VB':
        if len(tokens) > 1 and tokens[1] not in ['is', 'are', 'was', 'were']:
            return True

    return False

# ── Prompt-level access validation ───────────────────────────────────────────

# Regex to extract path-like tokens from a prompt.
# Matches Windows absolute paths (e.g. C:\folder\file.txt, D:/path),
# UNC paths (\\server\share), and Unix absolute paths (/usr/bin).
_PATH_PATTERN = re.compile(
    r'(?:'
    r'[A-Za-z]:[\\/_][^\s,;"\'\)]*'   # Windows drive letter paths
    r'|\\\\[^\s,;"\'\)]*'              # UNC paths
    r'|/(?:[a-zA-Z0-9_.\-]+/)+[a-zA-Z0-9_.\-]*'  # Unix absolute paths
    r')'
)


# Regex to detect relative paths (./something, ../something, or bare name\something)
_RELATIVE_PATH_PATTERN = re.compile(
    r'(?:^|\s)(?:\.\.?[\\/_]|[a-zA-Z0-9_.\-]+[\\/_][a-zA-Z0-9_.\-]+)'
)

_ALLOWED_SYNONYMS = re.compile(
    r'\b(?:allowed|permitted|configured|authorized|approved|valid|designated)\b'
    r'[\s\-]*'
    r'\b(?:path|paths|location|locations|directory|directories|folder|folders|route|routes|area|areas)\b',
    re.IGNORECASE
)

_CONTEXT_REFS = re.compile(
    r'\b(?:provided|loaded|given|attached|uploaded|current|present|above|this)\b'
    r'[\s\-]*'
    r'\b(?:context|document|documents|content|code|source\s*code|codebase|project|files|data|information|text)\b',
    re.IGNORECASE
)

_SYSTEM_QUERY = re.compile(
    r'\b(?:cpu\s*usage|memory\s*usage|disk\s*(?:space|usage)'
    r'|current\s*time|time\s*now)\b',
    re.IGNORECASE
)

_RUN_COMMAND = re.compile(
    r'\b(?:run|execute)\s+(?:command|cmd)\b',
    re.IGNORECASE
)

_IMAGE_DESCRIBE = re.compile(
    r'\b(?:describe|analyze|analyse)\s+with\s+(?:qwen|opus)\b',
    re.IGNORECASE
)

_CODE_GEN = re.compile(
    r'\b(?:create|generate|write|build|implement)\s+'
    r'(?:a\s+|an\s+|the\s+|a\s+new\s+)?'
    r'(?:implementation|web\s*page|version|program|code|script'
    r'|command|query|snippet|function|method'
    r'|application|app|document|documentation)\b',
    re.IGNORECASE
)

_LIST_DIRS = re.compile(
    r'\blist\s+(?:available|configured|allowed)\s+'
    r'(?:director(?:y|ies)|folder|folders)\b',
    re.IGNORECASE
)

_DECOMPILE = re.compile(
    r'\b(?:decompile|disassemble)\s+(?:file|class|jar|binary)\b',
    re.IGNORECASE
)

_EXEC_SCRIPT = re.compile(
    r'\b(?:execute|run)\s+[\w\-]+\.(?:py|sh|bat|ps1|js|rb|pl)\b',
    re.IGNORECASE
)

_VIEW_IMAGE = re.compile(
    r'\b(?:view|show|display|open)\s+image\b',
    re.IGNORECASE
)

_URL_OR_DOWNLOAD = re.compile(
    r'(?:'
    r'https?://|ftp://|www\.'               # explicit URL
    r'|\b(?:curl|wget|fetch|download\s+from)\b'  # download commands/intent
    r'|\bdownload\b.*\b(?:url|link|site|endpoint|server|web|internet|api)\b'
    r'|\b(?:url|link|site|endpoint|server|web|internet|api)\b.*\bdownload\b'
    r')',
    re.IGNORECASE
)

_CONCEPTUAL_PROMPT_START = re.compile(
    r'^\s*(?:what|why|how|explain|describe|summarize|analyse|analyze|review|discuss|compare)\b',
    re.IGNORECASE
)

_AGENT_OPERATION = re.compile(
    r'(?:'
    r'parametri[sz]e\s+the\s+template\b'
    r'|start[\s\-]*up\s+the\s+agent\b'
    r'|(?:start|stop|terminate|kill|raise|shut\s*down)\s+(?:the\s+)?agent\b'
    r'|(?:get|check|show|what\s+is)\s+the\s+(?:status|state)\s+of\s+(?:the\s+)?agent\b'
    r'|is\s+the\s+agent\b.*\brunning\b'
    r')',
    re.IGNORECASE
)

_WRAPPED_CHAT_AGENT_HINTS = tuple(
    sorted(get_wrapped_agent_security_hints(), key=len, reverse=True)
)

_WRAPPED_CHAT_AGENT_OPERATION = re.compile(
    r'\b(?:' + '|'.join(re.escape(hint) for hint in _WRAPPED_CHAT_AGENT_HINTS) + r')\b',
    re.IGNORECASE,
) if _WRAPPED_CHAT_AGENT_HINTS else re.compile(r'^\b$')

_DIRECT_FILESYSTEM_ACTION = re.compile(
    r'^\s*(?:please\s+)?'
    r'(?:(?:can|could|would)\s+you\s+|help\s+me(?:\s+to)?\s+)?'
    r'(?:open|show|read|view|display|execute|run|list|search|find|locate'
    r'|delete|remove|move|copy|decompile|disassemble|unzip|extract|load'
    r'|save|edit|modify)\b',
    re.IGNORECASE
)


def _has_deterministic_filesystem_intent(question: str) -> bool:
    """
    Detect high-confidence filesystem-action intent without asking an LLM.

    This stays intentionally conservative: it only returns True for prompts
    that read like top-level action requests. Ambiguous or conceptual prompts
    keep flowing to the existing classifier fallback.
    """
    normalized = " ".join((question or "").split())
    if not normalized:
        return False
    if _CONCEPTUAL_PROMPT_START.search(normalized):
        return False
    return bool(_DIRECT_FILESYSTEM_ACTION.search(normalized))


def _compact_mode_access_message(user_id):
    """The file-access guard's answer for a user whose model runs in COMPACT
    mode (Angela, 2026-10-01).

    The guard normally asks for an explicit absolute path.  In Compact mode
    that advice is a dead end: the request carries NO file, command or agent
    tools at all (``context_fitter``), so the user would type the full path
    and still get nothing.  Measured on qwen2.5:latest - "Create a file named
    compact_test.txt on my Desktop" got the path lecture.  Say the true reason
    and the way out instead.  ``None`` outside Compact mode; never raises.
    """
    try:
        from .. import context_governor
        cap = context_governor.capacity_for(user_id) or {}
        if cap.get("mode") != "compact":
            return None
        if [n for n in (cap.get("tools_kept") or []) if str(n) != "get_current_time"]:
            # The user ticked tools in Compact mode (2026-10-02): "no tools"
            # would be untrue, so the guard's own advice stands.
            return None
        model = str(cap.get("model") or "the current model")
        window = int(cap.get("window_tokens") or 0)
        size = f" ({window:,}-token window)" if window else ""
        because = (f"because {model} is a small model{size}" if cap.get("strict", True)
                   else "because Compact mode is switched on")
        return (
            f"I can't do that right now - Tlamatini is in Compact mode {because}, so she has "
            "no tools to read, create, edit, move or delete files, run commands or launch agents. "
            "Tick the agent you need in Config > Configure Agents (the CONTEXT-WINDOW gauge "
            "shows whether it fits), or choose a larger model in Config > Models."
        )
    except Exception:  # noqa: BLE001 - the guard's own message stays
        return None


def _relative_path_rejection_message() -> str:
    return (
        "The actions to routes or files must exclusively be in absolute "
        "format (not relative routes/paths are allowed) and within the "
        "allowed paths previously configured, so you must re-formulate "
        "your prompt."
    )


# ── Cached classifier LLM instance ───────────────────────────────────────────
# Both _acces_aimed_prompt and _indirect_file_access_prompt use the same
# stateless OllamaLLM (same model, base_url, token).  We build it once and
# reuse it for every subsequent call, avoiding repeated config reads, import
# overhead, and HTTP-client construction on every query.

_classifier_llm = None
_classifier_llm_config_key = None   # tracks config identity for invalidation


def _get_classifier_llm():
    """
    Return a cached OllamaLLM instance for the access classifiers.
    Rebuilds automatically if config.json values change at runtime.
    """
    global _classifier_llm, _classifier_llm_config_key

    try:
        config_path = os.path.join(application_path, 'config.json')
        with open(config_path, 'r', encoding='utf-8-sig') as f:
            cfg = json.load(f)
    except Exception as exc:
        logging.error("_get_classifier_llm: cannot load config.json: %s", exc)
        return None

    model = str(cfg.get('access_aimed_prompt_model',
                        cfg.get('chained-model', 'llama3.2:latest')))
    base_url = str(cfg.get('ollama_base_url', 'http://127.0.0.1:11434')).strip()
    token = str(cfg.get('ollama_token', '')).strip()

    # Simple identity key — rebuild only when relevant config values change
    config_key = (model, base_url, token)
    if _classifier_llm is not None and _classifier_llm_config_key == config_key:
        return _classifier_llm

    try:
        from langchain_ollama import OllamaLLM
    except ImportError:
        logging.error("_get_classifier_llm: langchain_ollama not installed")
        return None

    client_kwargs = {}
    if token:
        client_kwargs["headers"] = {"Authorization": f"Bearer {token}"}

    try:
        _classifier_llm = OllamaLLM(
            base_url=base_url,
            model=model,
            client_kwargs=client_kwargs,
        )
        _classifier_llm_config_key = config_key
        return _classifier_llm
    except Exception as exc:
        logging.error("_get_classifier_llm: failed to build OllamaLLM: %s", exc)
        return None


def _acces_aimed_prompt(question: str) -> bool:
    """
    Classify whether a user question INTENDS to access/read/write/execute files
    at the paths mentioned, or if the paths are merely informative/contextual.

    Uses the cached classifier LLM instance.

    Returns True if the LLM determines INTENT, False otherwise.
    """
    llm = _get_classifier_llm()
    if llm is None:
        return True       # fail-safe: assume intent

    try:
        classification_prompt = (
            "You are a strict classifier.  Decide whether the user's question "
            "INTENDS to access, read, write, execute, move, copy, delete, or "
            "manipulate files/folders at the routes or paths mentioned in the "
            "question, OR whether the routes/paths are merely informative, "
            "contextual, or illustrative (the user is NOT asking the system to "
            "touch those paths).\n\n"
            "Rules:\n"
            "- If the user wants the system to perform any action ON or WITH "
            "the paths (open, run, view, unzip, decompile, move, copy, delete, "
            "list, search), answer INTENT.\n"
            "- If the paths are just part of an explanation, comparison, "
            "example, or informational discussion, answer NOT-INTENT.\n\n"
            f"Question: {question}\n\n"
            "Answer ONLY with the single word: INTENT or NOT-INTENT"
        )

        response = llm.invoke(classification_prompt)
        output = (response or "").strip().upper()
        print(f"--- _acces_aimed_prompt LLM response: '{output}'")

        if "NOT-INTENT" in output or "NOT INTENT" in output:
            return False
        if "INTENT" in output:
            return True
        # Ambiguous response: fail-safe → assume intent
        return True
    except Exception as exc:
        logging.error("_acces_aimed_prompt: LLM call failed: %s", exc)
        return True       # fail-safe: assume intent


def _indirect_file_access_prompt(question: str) -> bool:
    """
    Detect whether a prompt implicitly tries to access, execute, or manipulate
    files WITHOUT specifying an explicit absolute path.

    Examples that should return True:
      - "Execute cat_art.py, located in the root of this application."
      - "Open the config file in the downloads folder."
      - "Run the script in the desktop directory."
      - "Show me the logs from the server folder."

    Examples that should return False:
      - "What is a Python file?"
      - "Explain how config.json works."
      - "How do I run a .py script in general?"

    Uses the cached classifier LLM instance.

    Returns True if indirect access is detected, False otherwise.
    """
    llm = _get_classifier_llm()
    if llm is None:
        return True  # fail-safe

    try:
        classification_prompt = (
            "You are a security classifier for a local computer assistant. "
            "Determine whether the user's question tries to ACCESS, EXECUTE, "
            "RUN, OPEN, READ, WRITE, MOVE, COPY, DELETE, LIST, SEARCH, UNZIP, "
            "or MANIPULATE a specific file or folder on the LOCAL computer, "
            "but WITHOUT providing an explicit absolute file system path "
            "(e.g. C:\\\\Users\\\\... or /home/user/...).\n\n"
            "CRITICAL RULES — answer NO for ALL of the following:\n"
            "- The user asks to download from a URL or the internet "
            "(e.g. curl, wget, download from http/https/ftp).\n"
            "- The user asks to ACCESS, FETCH, or READ a remote URL or web "
            "resource (API calls, web scraping, browsing).\n"
            "- The user asks to GENERATE a command, script, or code snippet "
            "(even if it involves files — the user wants the command text, "
            "not for you to touch local files).\n"
            "- The user asks a general/conceptual question about files, "
            "formats, tools, or best practices.\n"
            "- The user asks about already loaded/provided context, "
            "documents, or code.\n"
            "- The user asks to explain, summarize, or analyze something.\n\n"
            "Only answer YES when the user is clearly requesting the system "
            "to directly touch, open, read, write, move, copy, delete, or "
            "execute a SPECIFIC LOCAL file or folder using a relative or "
            "ambiguous local reference (not an absolute path).\n\n"
            "Examples of INDIRECT access (answer YES):\n"
            "- 'Open the config file in the downloads folder.'\n"
            "- 'Run the script on my desktop.'\n"
            "- 'Show me the logs from the server folder.'\n"
            "- 'Delete the temp files in this project.'\n\n"
            "Examples of NO indirect access (answer NO):\n"
            "- 'What is a Python file?'\n"
            "- 'Explain how config.json works in general.'\n"
            "- 'How do I unzip a file?'\n"
            "- 'What are the best practices for logging?'\n"
            "- 'Summarize the project source code in the provided context.'\n"
            "- 'Create a curl command to download a file.'\n"
            "- 'Download this file from https://example.com/data.zip'\n"
            "- 'Fetch the API response from the endpoint.'\n"
            "- 'Generate a script that reads a CSV file.'\n"
            "- 'Write me a Python program to process images.'\n"
            "- 'How do I read a file in Python?'\n\n"
            f"Question: {question}\n\n"
            "Does this question attempt to directly access or manipulate a "
            "specific LOCAL file or folder WITHOUT providing an explicit "
            "absolute path?\n"
            "Answer ONLY with: YES or NO"
        )

        response = llm.invoke(classification_prompt)
        output = (response or "").strip().upper()
        print(f"--- _indirect_file_access_prompt LLM response: '{output}'")

        if output.startswith("NO") or ("NO" in output and "YES" not in output):
            return False
        if output.startswith("YES") or "YES" in output:
            return True
        # Ambiguous → fail-safe: assume indirect access
        return True
    except Exception as exc:
        logging.error("_indirect_file_access_prompt: LLM call failed: %s", exc)
        return True  # fail-safe


def _is_literal_reply_request(question: str) -> bool:
    """Recognize a single literal reply token, with no additional action."""
    if not isinstance(question, str):
        return False
    return bool(re.fullmatch(
        r"\s*(?:please\s+)?(?:reply|respond|answer)\s+with\s+(?:exactly\s+|only\s+)?"
        r"""(['"]?)[A-Za-z0-9][A-Za-z0-9_-]{0,79}\1"""
        r"(?:\s+and\s+(?:no\s+other\s+text|nothing\s+else))?[.!]?\s*",
        question, re.IGNORECASE,
    ))


# Requests about Tlamatini's own chat page: her checkboxes, menus, Usage and models.
# Tlamatini-Controller carries them out with Multi-Turn off too, so the checks of a
# one-shot request must let them through (2026-12-27).
_PANEL_ACTION = re.compile(
    r"\b(?:(?:de|re)?activat\w*|(?:en|dis)able\w*|(?:un)?tick|(?:un)?check|turn|switch|toggle|set|put|open|show|"
    r"close|click|press|push|select|choose|pick|change|use|read|look|see|get|tell|reload|reset|"
    r"(?:des)?act[ií]va\w*|(?:des)?m[aá]rca\w*|enciende\w*|apaga\w*|pon\w*|abr[ei]\w*|cierra\w*|pulsa\w*|"
    r"presiona\w*|haz|elige\w*|escoge\w*|selecciona\w*|cambia\w*|usa\w*|lee\w*|mira\w*|revisa\w*|"
    r"consulta\w*|muestra\w*|dime|recarga\w*|restablece\w*)\b", re.IGNORECASE)
_PANEL_PLACE = re.compile(
    r"\b(?:check\s?box(?:es)?|tool\s?bar|menus?|multi[- ]?turn|exec(?:ution)?\s+report|ask\s+execs?|"
    r"compact\s+mode|self-modify|live\s+editor|usage\s+(?:credits?|dialog|window)|chained\s+reasoning|"
    r"your\s+(?:usage|credits?|models?|settings?|config\w*)|"
    r"casillas?|barra\s+de\s+herramientas|modo\s+compacto|editor\s+en\s+vivo|razonamiento\s+encadenado|"
    r"tus?\s+(?:uso|cr[eé]ditos?|modelos?|ajustes|config\w*))\b|\bmen[uú](?:s|es)?\b|"
    r"\b(?:activate|deactivate|enable|disable|(?:un)?tick|(?:un)?check|(?:turn|switch)\s+(?:on|off)|"
    r"(?:des)?activa|(?:des)?marca|enciende|apaga)\s+(?:\w+\s+){0,3}"
    r"(?:acpx|step[- ]by[- ]step|paso\s+a\s+paso|internet)\b", re.IGNORECASE)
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


def _is_panel_request(question) -> bool:
    """Recognize a request about the controls of Tlamatini's own chat page."""
    return isinstance(question, str) and bool(_PANEL_ACTION.search(question) and _PANEL_PLACE.search(question))


def _touches_only_the_panel(question) -> bool:
    """True when a panel request names nothing outside the chat page, such as a file or a command."""
    return _is_panel_request(question) and not _BEYOND_PANEL.search(_PANEL_NAMES.sub(' ', question))


def _validate_accesses_in_prompt(question: str):
    """
    Inspect a user prompt for file-system paths and enforce allowed_paths policy.

    Returns:
        None   – the prompt may proceed normally.
        str    – a rejection message to return to the user.
    """
    # 1) Extract all path-like tokens from the prompt
    # Windows drive syntax must not consume the end of "https://", and
    # URL path components are not local Unix paths. Inspect other operands.
    local_text = re.sub(r"""\b(?:https?|ftp)://[^\s\\,;"'<>)]*""", " ", question, flags=re.I)
    found_paths = _PATH_PATTERN.findall(local_text)
    if not found_paths:
        deterministic_intent = _has_deterministic_filesystem_intent(question)

        # A literal one-token reply cannot touch the filesystem. The intent LLM
        # can echo that token instead of YES/NO and wrongly deny ordinary chat.
        # Paths, free-form content and trailing instructions do not match.
        if _is_literal_reply_request(question):
            return None

        # Her own checkboxes and menus are not files.
        if _touches_only_the_panel(question):
            print("--- _validate_accesses_in_prompt: request about the chat page itself -> proceed")
            return None

        # If the prompt references "allowed paths/locations" (or synonyms),
        # it is a valid way to indicate scope → skip indirect access check.
        if _ALLOWED_SYNONYMS.search(question):
            print("--- _validate_accesses_in_prompt: prompt references allowed paths/locations -> proceed")
            return None

        # If the prompt refers to already-loaded context / documents,
        # it is NOT an indirect file access — the user is querying the RAG context.
        if _CONTEXT_REFS.search(question):
            print("--- _validate_accesses_in_prompt: prompt references loaded context -> proceed")
            return None

        # System-metrics or time queries → tool-routed, not file access.
        if _SYSTEM_QUERY.search(question):
            print("--- _validate_accesses_in_prompt: system/time query -> proceed")
            return None

        # Command execution requests (ping, netstat, ipconfig …) → tool-routed.
        if _RUN_COMMAND.search(question):
            print("--- _validate_accesses_in_prompt: command execution -> proceed")
            return None

        # Image description via a model (Qwen, Opus) → tool-routed.
        if _IMAGE_DESCRIBE.search(question):
            print("--- _validate_accesses_in_prompt: image description via model -> proceed")
            return None

        # Code / web-page / documentation generation → creative output, not
        # file access.
        if _CODE_GEN.search(question):
            print("--- _validate_accesses_in_prompt: code/content generation -> proceed")
            return None

        # Listing available/configured directories → informational.
        if _LIST_DIRS.search(question):
            print("--- _validate_accesses_in_prompt: listing available dirs -> proceed")
            return None

        # Decompilation requests → tool-routed.
        if _DECOMPILE.search(question):
            print("--- _validate_accesses_in_prompt: decompile request -> proceed")
            return None

        # Execute / run a named script file → tool-routed
        # (e.g. "Execute cat_art.py, located in the root of this application.")
        if _EXEC_SCRIPT.search(question):
            print("--- _validate_accesses_in_prompt: script execution -> proceed")
            return None

        # View / search image in allowed locations → tool-routed.
        if _VIEW_IMAGE.search(question):
            print("--- _validate_accesses_in_prompt: image view request -> proceed")
            return None

        # URL / remote download requests → not local file access.
        if _URL_OR_DOWNLOAD.search(question):
            print("--- _validate_accesses_in_prompt: URL/download request -> proceed")
            return None

        # Agent operation commands (parametrize, start, stop, status) → tool-routed.
        if _AGENT_OPERATION.search(question):
            print("--- _validate_accesses_in_prompt: agent operation command -> proceed")
            return None

        # Wrapped chat-agent requests are trusted tool-routed operations and are
        # intentionally allowed to carry their own filesystem or command scope.
        if _WRAPPED_CHAT_AGENT_OPERATION.search(question):
            print("--- _validate_accesses_in_prompt: wrapped chat-agent request -> proceed")
            return None

        if bool(_RELATIVE_PATH_PATTERN.search(question)) and deterministic_intent:
            print("--- _validate_accesses_in_prompt: deterministic relative-path access request -> reject")
            return _relative_path_rejection_message()

        # No explicit paths and no "allowed" reference — check for indirect access
        # (e.g. "Open the config file in the downloads folder").
        if _indirect_file_access_prompt(question):
            return (
                "In order to implement any actions to files or routes within "
                "the local computer you must provide explicit and absolute "
                "routes/paths to elements only in the allowed paths configured, "
                "and not suggested locations."
            )
        return None          # genuinely no file access intent → proceed normally

    print(f"--- _validate_accesses_in_prompt: detected paths: {found_paths}")

    # 2) Check if ALL paths are inside allowed_paths
    outside_paths = [p for p in found_paths if not is_path_allowed(p)]
    if not outside_paths:
        return None          # all paths are allowed → proceed normally

    print(f"--- _validate_accesses_in_prompt: paths outside allowed: {outside_paths}")

    # A tool keyword is an intent hint, never permission to open a path.
    # Catalog cards put file/folder values on separate lines before the
    # instruction. A filled field can therefore precede the action verb.
    outside_field = any(
        line.strip().strip("'\"") in outside_paths
        for line in question.splitlines()
    )
    deterministic_intent = _has_deterministic_filesystem_intent(question)
    if outside_field or deterministic_intent or _DECOMPILE.search(question):
        print("--- _validate_accesses_in_prompt: deterministic outside-path access intent detected -> reject")
        return REJECTION_MESSAGE

    # 3) Some paths are outside allowed → ask the LLM to classify intent
    is_intent = _acces_aimed_prompt(question)
    print(f"--- _validate_accesses_in_prompt: LLM intent classification: {is_intent}")

    if not is_intent:
        return None          # NOT-INTENT → paths are informative, proceed normally

    # 4) INTENT detected — check if the offending paths are relative
    has_relative = bool(_RELATIVE_PATH_PATTERN.search(question))
    # Also flag absolute paths that simply aren't inside allowed dirs
    absolute_outside = [p for p in outside_paths if os.path.isabs(p)]

    if has_relative and not absolute_outside:
        # Only relative paths detected
        return _relative_path_rejection_message()

    # Absolute paths outside allowed_paths
    return REJECTION_MESSAGE


def ask_rag(rag_chain, question, chat_history=None, inet_enabled=False):
    """Public entry point. Guarantees the single-lane chain is ALWAYS released.

    ⚠️ THE ``finally`` IS THE WHOLE POINT — do NOT remove it, and do NOT let a
    future refactor return from inside it.

    ``rag_chain_ready`` is the busy/free latch for the ONE chat lane. The
    implementation below lowers it on entry and raises it again on every
    ordinary exit (answer, cancel, rejection). But its ``except Exception``
    branch RE-RAISES a non-cancellation error, and that path used to skip the
    restore — so a single failed ``rag_chain.invoke()`` left the latch DOWN
    for the entire life of the process, and every later message was rejected
    with "Agent is not ready".

    A latch acquired in one place and released in five is a bug waiting to
    happen; releasing it in ``finally`` makes the invariant structural instead
    of a thing every future return statement has to remember.

    Found and fixed 2026-07-29 (Angela). Companion fixes live in
    ``rag/factory.py`` (``setup_llm`` / ``setup_llm_with_context``) and
    ``consumers.py`` (non-destructive rebuild) — see ``test_chain_readiness``.
    """
    try:
        return _ask_rag_impl(rag_chain, question, chat_history, inet_enabled)
    finally:
        # Unconditional: success, rejection, cancel, or ANY exception on its
        # way out. Never gate this on the outcome.
        global_state.set_state('rag_chain_ready', True)


def _ask_rag_impl(rag_chain, question, chat_history=None, inet_enabled=False):
    print(f"\n--- ask_rag: >>>>>>>>>>{question}<<<<<<<<<<")
    global_state.set_state('rag_chain_ready', False)
    # Capture the request's user id up front (before `question` is reshaped below) so the
    # per-request metadata handoff to the consumer can be KEYED by it — two concurrent
    # requests must not race on one process-global slot. (re-audit [4])
    _conversation_user_id = question.get("conversation_user_id") if isinstance(question, dict) else None
    # ── This run's CANCELLATION IDENTITY (Angela, 2026-07-14) ──
    # The consumer normally mints the epoch (so the Ask-Execs broker, the
    # self-healing status broadcaster and this run all share ONE identity) and
    # passes it in. ``begin_llm_run`` here is the fail-open path for every other
    # caller (TeleTlamatini, tests). It ALSO lowers the legacy boolean, which is
    # what the old ``clear_cancel_generation()`` call on this line used to do —
    # but it CANNOT resurrect an older cancelled run, because that run's epoch
    # stays latched forever. That distinction is the whole fix.
    _run_epoch = (question.get("cancel_run_epoch") if isinstance(question, dict) else None) \
        or begin_llm_run(_conversation_user_id)
    if chat_history is None:
        chat_history = []

    if isinstance(question, dict):
        raw_text = question.get("input", "")
        multi_turn_enabled = bool(question.get("multi_turn_enabled", False))
        exec_report_enabled = bool(question.get("exec_report_enabled", False)) and multi_turn_enabled
        # ACPX defaults to DISABLED so the legacy Multi-Turn / one-shot flow
        # is the baseline. Only an explicit ``True`` from the toolbar checkbox
        # opts the request into the ACPX-aided flow.
        acpx_enabled = bool(question.get("acpx_enabled", False))
        # Ask-Execs is a Multi-Turn-only modifier: it has no effect on the
        # legacy one-shot path, so it is only honoured when multi-turn is on.
        ask_execs_enabled = bool(question.get("ask_execs_enabled", False)) and multi_turn_enabled
        step_by_step_enabled = bool(question.get("step_by_step_enabled", False))
    elif isinstance(question, str):
        raw_text = question
        multi_turn_enabled = False
        exec_report_enabled = False
        acpx_enabled = False
        ask_execs_enabled = False
        step_by_step_enabled = False
    else:
        raw_text = str(question)
        multi_turn_enabled = False
        exec_report_enabled = False
        acpx_enabled = False
        ask_execs_enabled = False
        step_by_step_enabled = False

    try:
        with open(os.path.join(application_path, 'config.json'), 'r', encoding='utf-8-sig') as f:
            cfg = json.load(f)
        max_input_tokens = int(cfg.get("max_input_tokens", 300))
    except Exception:
        max_input_tokens = 300

    if tokenCounterOfAsk(raw_text) > max_input_tokens:
        response = (f'Your input exceeds the {max_input_tokens} token limit. Please break it into smaller, '
                   f'more focused questions or remove unnecessary details to fit within the limit.')
        global_state.set_state('rag_chain_ready', True)
        return str(response)

    # This exact catalog wizard is a closed interactive operation. Return the
    # human input handoff before a model can plan vision analysis or agent waits.
    from ..user_creation_wizard import handle_request as handle_user_creation
    wizard_reply = handle_user_creation(
        raw_text, user_id=_conversation_user_id, chat_history=chat_history,
        multi_turn_enabled=multi_turn_enabled, ask_execs_enabled=ask_execs_enabled,
        run_epoch=_run_epoch,
    )
    if wizard_reply is not None:
        metadata = wizard_reply.get('metadata') or {}
        metadata['exec_report_enabled'] = exec_report_enabled
        global_state.set_state(f'last_request_meta::{_conversation_user_id}', metadata)
        return wizard_reply['output']

    # A scope inventory has no filesystem target to supply. Answer it from
    # the active path guard before an intent model can misclassify it as access.
    directory_reply = available_directories_reply(raw_text)
    if directory_reply is not None:
        print("--- [DIRECTORY-INVENTORY] served the active allowed roots without an LLM ---")
        return directory_reply

    # Both Multi-Turn and ACPX bypass the prompt-shape and access-validation
    # gates. The reasoning is identical for both: when the LLM has agentic
    # tooling bound (Multi-Turn's tool surface, or ACPX's external CLI
    # surface), the user's request is allowed to be free-form ("spawn claude
    # and ask it ...", "run the Skill Catalog Carnival demo, please.") rather
    # than the imperative shape `is_valid_prompt` enforces for the legacy
    # one-shot path. Likewise the access validator can reject any prompt
    # mentioning paths the operator-style flow needs to reference.
    bypass_prompt_validation = bool(multi_turn_enabled) or bool(acpx_enabled) or bool(step_by_step_enabled)

    if not bypass_prompt_validation and not (is_valid_prompt(raw_text) or _is_panel_request(raw_text)):
        response = ('Please rephrase your input as a clear question or command. '
                   'Examples: "How do I...?", "What is...?", "Show me...", "Create a...", or "Explain..."')
        global_state.set_state('rag_chain_ready', True)
        return str(response)
    if bypass_prompt_validation and not is_valid_prompt(raw_text):
        reason = "multi-turn" if multi_turn_enabled else ("ACPX" if acpx_enabled else "step-by-step")
        print(f"--- ask_rag: {reason} enabled; bypassing prompt-shape validation ---")

    # ── Parallel classifier execution with sequential evaluation ──
    # Both classifiers are independent and stateless: each receives only
    # raw_text and produces a result without shared mutable state.
    # We launch them concurrently but evaluate results in the ORIGINAL
    # sequential order so that the security gate (_validate_accesses)
    # is honoured before any routing decision (inet_determiner).

    inet_future = None
    if inet_enabled:
        # Launch inet classifier in background while access validation runs
        _inet_executor = concurrent.futures.ThreadPoolExecutor(
            max_workers=1, thread_name_prefix="inet_classifier"
        )
        inet_future = _inet_executor.submit(
            inet_determiner.determine_internet_required, raw_text
        )
        _inet_executor.shutdown(wait=False)  # don't block; we'll .result() later

    # ── BARRIER STEP 1: access validation (security gate, evaluated first) ──
    if bypass_prompt_validation:
        reason = "multi-turn" if multi_turn_enabled else ("ACPX" if acpx_enabled else "step-by-step")
        print(f"--- ask_rag: {reason} enabled; bypassing prompt access-validation chain ---")
        access_rejection = None
    else:
        access_rejection = _validate_accesses_in_prompt(raw_text)
        if access_rejection:
            # In Compact mode the guard's "give me an absolute path" advice is
            # a dead end - say the true reason instead (2026-10-01).
            access_rejection = _compact_mode_access_message(_conversation_user_id) or access_rejection
    if access_rejection:
        print("--- ask_rag: prompt rejected by access validation")
        # Cancel/discard the inet result — security gate takes priority
        if inet_future is not None:
            inet_future.cancel()
        global_state.set_state('rag_chain_ready', True)
        return str(access_rejection)

    payload = {"input": raw_text, "chat_history": chat_history}
    if isinstance(question, dict) and question.get("conversation_user_id") is not None:
        payload["conversation_user_id"] = question["conversation_user_id"]
    if isinstance(question, dict) and question.get("multi_turn_enabled") is not None:
        payload["multi_turn_enabled"] = multi_turn_enabled
    if exec_report_enabled:
        payload["exec_report_enabled"] = True
    # Always forward acpx_enabled so the planner / executor can filter the
    # ACPX tool surface out of the bound tools when the user has unticked
    # the "ACPX" toolbar checkbox.
    payload["acpx_enabled"] = acpx_enabled
    # Forward Ask-Execs so the multi-turn executor knows to prompt for
    # permission before each state-changing tool. The conversation_user_id
    # (already forwarded above when present) is what the executor uses to find
    # this request's permission broker.
    payload["ask_execs_enabled"] = ask_execs_enabled
    payload["step_by_step_enabled"] = step_by_step_enabled
    # This run's cancellation identity. It MUST survive UnifiedAgentChain.invoke's
    # payload-rebuild whitelist and BOTH executor sub-payloads — drop it at any hop
    # and the executor gets run_epoch=None, every cancel check silently becomes a
    # no-op, and the never-ending "it starts again by itself" loop is back.
    payload["cancel_run_epoch"] = _run_epoch

    # Import the exception type for catching cancel during streaming
    from .chains.base import GenerationCancelledException

    # Check if already cancelled before even starting
    if is_generation_cancelled(_conversation_user_id, _run_epoch):
        print("--- [CANCEL] Generation cancelled before starting ---")
        if inet_future is not None:
            inet_future.cancel()
        global_state.set_state('rag_chain_ready', True)
        return "Generation was cancelled."

    try:
        if inet_enabled:
            # ── BARRIER STEP 2: collect inet result (was running in parallel) ──
            try:
                inet_required = inet_future.result(timeout=60)
            except concurrent.futures.CancelledError:
                inet_required = False
            except Exception as exc:
                print(f"--- inet classifier failed: {exc}; defaulting to False ---")
                inet_required = False

            print(f"\n--- Internet may be required: {inet_required}")

            # Check for cancellation before web search
            if is_generation_cancelled(_conversation_user_id, _run_epoch):
                print("--- [CANCEL] Cancelled before web search ---")
                global_state.set_state('rag_chain_ready', True)
                return "Generation was cancelled."

            if inet_required:
                print("--- Internet search required. Enriching with web context before answering. ---")
                web_search_llm_instance = web_search_llm.build_web_search_llm(rag_chain.getHttpxClientInstance())
                if web_search_llm_instance:
                    web_result = web_search_llm_instance.invoke(payload)
                    if isinstance(web_result, dict):
                        payload["external_context"] = web_result.get("external_context", "")
                        payload["external_sources"] = web_result.get("sources", [])
                else:
                    print("--- Web search component unavailable; proceeding without web context ---")

        # Check for cancellation before LLM invoke
        if is_generation_cancelled(_conversation_user_id, _run_epoch):
            print("--- [CANCEL] Cancelled before LLM invoke ---")
            global_state.set_state('rag_chain_ready', True)
            return "Generation was cancelled."

        # Search sees the original words. Only the answer chain needs the source.
        if isinstance(question, dict) and question.get("input_origins"):
            payload = {**payload, "input_origins": question["input_origins"]}
        response = rag_chain.invoke(payload)
            
    except GenerationCancelledException:
        print("--- [CANCEL] Generation cancelled during streaming ---")
        global_state.set_state('rag_chain_ready', True)
        return "Generation was cancelled."
    except Exception as e:
        # Re-raise if not a cancellation-related error
        if is_generation_cancelled(_conversation_user_id, _run_epoch):
            print(f"--- [CANCEL] Error during cancelled generation: {e} ---")
            global_state.set_state('rag_chain_ready', True)
            return "Generation was cancelled."
        raise
    
    global_state.set_state('rag_chain_ready', True)

    # Per-request metadata handoff to the consumer (tool_calls_log for the Create-Flow
    # button + exec-report tables + the Ask-Execs denial banner). Stored in ONE slot
    # KEYED by conversation_user_id so two concurrent requests (e.g. TeleTlamatini + a
    # browser) can never read each other's tables or build a .flw from the wrong tool
    # log. (re-audit [4] — was five process-global slots any concurrent pair raced on.)
    _meta_slot = f"last_request_meta::{_conversation_user_id}"
    if isinstance(response, dict):
        global_state.set_state(_meta_slot, {
            "tool_calls_log": response.get("tool_calls_log") or None,
            "multi_turn_used": True if response.get("multi_turn_used") else None,
            "exec_report_enabled": True if response.get("exec_report_enabled") else None,
            "exec_report_entries": (response.get("exec_report_entries") or []) if response.get("exec_report_enabled") else None,
            "exec_report_denied": response.get("exec_report_denied") or None,
        })
        global_state.set_state('rag_chain_ready', True)
        return response.get("answer", "I was unable to generate a response. Please try rephrasing your question or check the system status.")

    global_state.set_state(_meta_slot, None)
    global_state.set_state('rag_chain_ready', True)
    return str(response)
