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
import uuid
from asgiref.sync import sync_to_async
from django.contrib.auth.models import User
from ..models import LLMProgram, LLMSnippet, AgentMessage
from .. import constants
from .filesystem import get_time_stamp

# Full-answer debug dumps (the ENTIRE LLM response used to be printed up to
# 3x per turn below) are expensive and noisy on long answers. They stay
# available for parser debugging behind TLAMATINI_LOG_FULL_ANSWERS=1 (or
# TLAMATINI_LOG_LEVEL=DEBUG); default runtime logs a short always-on summary
# line instead (speed batch, 2026-07-02). Error and per-step summary logs in
# this module are NOT gated.
_LOG_FULL_ANSWERS = (
    (os.environ.get('TLAMATINI_LOG_LEVEL') or '').strip().upper() == 'DEBUG'
    or (os.environ.get('TLAMATINI_LOG_FULL_ANSWERS') or '').strip().lower() in {'1', 'true', 'yes', 'on'}
)

# Database operations wrapped for async
@sync_to_async
def save_message(user, message, conversation_user=None, response_files=None):
    artifacts = []
    if response_files:
        # Attachments only serve Remote-Controller downloads. A failure to
        # snapshot them must never lose the answer itself.
        try:
            from ..remote_response_files import record_artifacts
            artifacts = record_artifacts(response_files)
        except Exception as exc:
            print(f"--- [RC-FILES] attachment snapshot skipped ({type(exc).__name__}); "
                  "saving the answer without it")
            artifacts = []
    return AgentMessage.objects.create(user=user, conversation_user=conversation_user, message=message, response_files=artifacts).pk  # message_id for the Drop button

# ── NAME-COLLISION GUARD (Angela, 2026-09-06) ────────────────────────────────
# Program / snippet names are built as `<UTC timestamp to the SECOND>_<name>`
# (services/filesystem.get_time_stamp), so TWO code blocks in the SAME answer
# get the SAME name - while EVERY reader in the codebase looks a file up by
# NAME with `.get()`. The result was a permanently BROKEN pair of files:
# clicking "Load in canvas" raised MultipleObjectsReturned (an unhandled 500 -
# the `except LLMProgram.DoesNotExist` does NOT catch it), and "save files from
# DB" logged `!!! ERROR while saving file: get() returned more than one
# LLMProgram`. The user's code was never lost, only unreachable by its own name.
#
# The fix is at BOTH ends and neither half may be dropped:
#   (1) the name is made UNIQUE here, at save time, so a second block gets its
#       own row AND its own working canvas link, and
#   (2) every reader was made collision-proof (filter(...).first()) so a
#       database that ALREADY carries duplicates loads instead of erroring.
_NAME_COLLISION_SUFFIX_LIMIT = 999


def _uniquify_name(model, field, name):
    """Return `name`, or the first free `name_2` / `name_3` / ... variant.

    FAIL-OPEN: any database error resolves to the ORIGINAL name, because a
    failure to uniquify must never stop the user's code from being saved.
    """
    try:
        if not model.objects.filter(**{field: name}).exists():
            return name
        for n in range(2, _NAME_COLLISION_SUFFIX_LIMIT + 1):
            candidate = f"{name}_{n}"
            if not model.objects.filter(**{field: candidate}).exists():
                return candidate
        return f"{name}_{uuid.uuid4().hex[:8]}"
    except Exception as exc:
        print(f"--- [NAME-GUARD] could not uniquify '{name}': {exc}")
        return name


def _resolved_name(requested, returned):
    """Use the name the DB actually stored, falling back to the requested one.

    Defensive on purpose: `save_program` / `save_snippet` are patched in tests,
    and a mock returns a non-string that must never be spliced into a link.
    """
    return returned if isinstance(returned, str) and returned else requested


@sync_to_async
def save_program(programName, programLanguage, programContent):
    """Save a program row and RETURN the name it was actually stored under.

    The caller MUST use the returned name for the canvas link and for
    `setLastProgramName` - otherwise a second block written in the same second
    would link back to the FIRST block's row.
    """
    finalName = _uniquify_name(LLMProgram, 'programName', programName)
    if finalName != programName:
        print(f"--- [NAME-GUARD] program '{programName}' already exists - saved as '{finalName}'")
    LLMProgram.objects.create(programName=finalName, programLanguage=programLanguage, programContent=programContent)
    return finalName

@sync_to_async
def save_snippet(snippetName, snippetLanguage, snippetContent):
    """Save a snippet row and RETURN the name it was actually stored under."""
    finalName = _uniquify_name(LLMSnippet, 'snippetName', snippetName)
    if finalName != snippetName:
        print(f"--- [NAME-GUARD] snippet '{snippetName}' already exists - saved as '{finalName}'")
    LLMSnippet.objects.create(snippetName=finalName, snippetLanguage=snippetLanguage, snippetContent=snippetContent)
    return finalName

@sync_to_async
def get_or_create_bot_user():
    return User.objects.get_or_create(username='Tlamatini')

# Sentinel string inserted between the answer prose and the system-appended
# Execution Report / Ask-Execs denial banner. The frontend
# (agent_page_chat.js::buildAutomatedMessageElement) splits the saved message on
# this marker and renders each half in its OWN innerHTML parse, so a malformed /
# unclosed HTML table in the answer body (prompt.pmt rule 6) can NEVER absorb the
# execution tables via the browser's HTML-parser foster-parenting. It is an HTML
# comment so that an old / cached frontend that doesn't know to split degrades
# gracefully (the marker renders invisibly instead of as literal text). Keep this
# value byte-for-byte in sync with the constant in agent_page_chat.js.
EXEC_REPORT_BOUNDARY = "<!--TLAMATINI_EXEC_REPORT_BOUNDARY-->"


def _html_escape(text):
    if text is None:
        return ""
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&#39;")
    )


# --- ASCII / box-drawing diagram rendering ----------------------------------
# Diagrams produced by the LLM (rule 13 in prompt.pmt) need a fixed-width font
# and preserved whitespace, otherwise the columns drift in the chat's default
# proportional font. Two pipelines feed the same renderer:
#   1. Explicit BEGIN-DIAGRAM / END-DIAGRAM blocks (when the LLM cooperates).
#   2. Auto-detection of consecutive lines that look like ASCII art (safety
#      net for older messages and uncooperative outputs).
# Both replace the matched region with a placeholder of the form
#   \x00DGRM_<idx>\x00
# so the bold/inline-code/lang-marker substitutions that run later cannot
# touch the diagram contents. Placeholders are restored last, expanding into
# <pre class="ascii-diagram">HTML-escaped diagram</pre>.

# U+2500..U+257F = the full Unicode "Box Drawing" block (─, │, ┌, ┐, ┼, etc.)
_BOX_DRAWING_RE = re.compile('[─-╿]')
# Common arrow / triangle glyphs used in flowcharts: ▲ ▼ ▶ ◀ → ← ↑ ↓ and the
# 8 directional arrows in U+2190..U+2199.
_FLOWCHART_ARROW_RE = re.compile('[▲▼▶◀←-↙]')
_ASCII_ART_RUN_RE = re.compile(r'[+\-=|]{3,}')
_PIPED_BOX_LINE_RE = re.compile(r'^\s*\|.*\|\s*$')
_DIAGRAM_PLACEHOLDER_RE = re.compile(r'\x00DGRM_\d+\x00')

# The placeholder sentinel, built from chr(0) so no source-level escape can
# be mangled in transit. Tokens are  <NUL>DGRM_<idx><NUL>.
_NUL = chr(0)
_PLACEHOLDER_PREFIX = _NUL + "DGRM_"
# Same token as _DIAGRAM_PLACEHOLDER_RE, but CAPTURING the index so a
# placeholder that got absorbed into a LATER placeholder can be expanded back
# to its RAW body instead of leaking into the chat as the literal text
# "DGRM_<n>" (the 2026-08-15 diagram data-loss bug).
_DIAGRAM_PLACEHOLDER_CAPTURE_RE = re.compile(_NUL + r"DGRM_(\d+)" + _NUL)
# A markdown thematic break: a line made of NOTHING but 3+ of - = _ * (plus
# whitespace). It is prose punctuation, not diagram content - but it also
# matches _ASCII_ART_RUN_RE, which is exactly how a `---` separator sitting
# after an END-DIAGRAM block used to swallow the diagram before it.
_THEMATIC_BREAK_RE = re.compile(r"^\s*[-=_*][-=_*\s]{2,}$")
# A genuine ASCII / box-drawing diagram is PLAIN TEXT. A line carrying a real
# HTML tag must NEVER be auto-detected as a diagram row — otherwise
# _html_escape() turns it into unclickable raw source text. This is the root of
# two reported bugs that fire only when >= 2 such lines are consecutive (the
# auto-detector's minimum run):
#   1. The injected "Load in canvas" anchors — `<a ... onclick="loadCanvas(..)">
#      ---Load in canvas: NAME---</a>` — whose `---` label matches the ASCII-art
#      run, so a multi-program answer renders its anchors as escaped text and the
#      user cannot click them to load the code into the canvas.
#   2. An LLM-emitted HTML list whose <li> lines contain a `->`/arrow glyph that
#      matches the flowchart-arrow heuristic, so the list shows as raw source.
# The pattern matches an actual tag open/close (`<a `, `<li>`, `<code…`, `<br>`,
# `</a>`, `<h2>`, …) WITHOUT tripping on ASCII art like `<--->`, `<==`, or
# `a < b` (a `<` not immediately followed by a letter is left alone).
_HTML_TAG_RE = re.compile(r'</?[A-Za-z][A-Za-z0-9]*(?:\s|/?>)')


def _is_diagram_line(line):
    """Heuristic: does this single line look like part of an ASCII diagram?"""
    if not line.strip():
        return False
    if _HTML_TAG_RE.search(line):
        # Carries real HTML markup (anchor / list / inline code / break) — this
        # is rendered prose, not a fixed-width diagram. Never auto-wrap it.
        return False
    if _DIAGRAM_PLACEHOLDER_RE.search(line):
        # Lines that already collapsed into a placeholder count as diagram
        # rows so adjacent diagram-like lines extend the same block.
        return True
    if _BOX_DRAWING_RE.search(line):
        return True
    if _FLOWCHART_ARROW_RE.search(line):
        return True
    if _ASCII_ART_RUN_RE.search(line):
        return True
    if _PIPED_BOX_LINE_RE.match(line):
        return True
    return False


def _is_soft_diagram_line(line):
    """Diagram-ish lines that must never be annexed ACROSS a blank line.

    Two kinds qualify: an already-collapsed placeholder (a COMPLETE block of
    its own) and a markdown thematic break, which is prose punctuation rather
    than a box border once an empty line separates it from the art. Letting a
    blank line bridge to either one is what destroyed the diagram that
    preceded a `---` separator - see _wrap_diagram_blocks.
    """
    if _DIAGRAM_PLACEHOLDER_RE.search(line):
        return True
    return bool(_THEMATIC_BREAK_RE.match(line))


def _wrap_diagram_blocks(llm_response):
    """Replace explicit BEGIN-DIAGRAM blocks AND auto-detected ASCII-art runs
    with NUL-wrapped DGRM_<idx> placeholders. Returns
    (transformed_text, placeholder_html_list). Pure text-in / text-out - no
    side effects, so the caller can run later HTML substitutions safely.
    """
    placeholders = []
    bodies = []  # index-aligned RAW (un-escaped) diagram text

    def _expand_embedded(body):
        """Inline any placeholder token already inside `body` back to its RAW
        diagram text.

        CRITICAL - 2026-08-15 data-loss fix. Pass 2 counts a pass-1 placeholder
        line as diagram-like so adjacent art extends the same block, which
        means a run can SWALLOW an earlier placeholder into a NEW one. Without
        this expansion the swallowed token ends up buried inside another
        placeholder HTML string, where _restore_diagram_placeholders can no
        longer see it - and the ENTIRE diagram reached the browser as the bare
        text "DGRM_0" between two invisible NUL bytes. Expanding here keeps a
        merged block lossless and leaves exactly ONE level of placeholders.
        """
        if _PLACEHOLDER_PREFIX not in body:
            return body

        def _sub(match):
            idx = int(match.group(1))
            return bodies[idx] if 0 <= idx < len(bodies) else ""

        return _DIAGRAM_PLACEHOLDER_CAPTURE_RE.sub(_sub, body)

    def _make_placeholder(body):
        body = _expand_embedded(body).strip('\r\n')
        idx = len(placeholders)
        bodies.append(body)
        placeholders.append(
            f'<pre class="ascii-diagram">{_html_escape(body)}</pre>'
        )
        return _PLACEHOLDER_PREFIX + str(idx) + _NUL

    # Pass 1 - explicit BEGIN-DIAGRAM / END-DIAGRAM blocks (the cooperative
    # path; mirrors the BEGIN-CODE / END-CODE convention).
    llm_response = re.sub(
        constants.REGEX_DIAGRAM_BLOCK,
        lambda m: _make_placeholder(m.group(1)),
        llm_response,
        flags=re.IGNORECASE,
    )

    # Pass 2 - auto-detect runs of >= 2 consecutive diagram-like lines, with
    # at most one blank line allowed inside the run. Trims trailing blanks.
    lines = llm_response.split("\n")
    out_lines = []
    i = 0
    n = len(lines)
    while i < n:
        if _is_diagram_line(lines[i]):
            j = i + 1
            saw_blank = False
            while j < n:
                if _is_diagram_line(lines[j]):
                    # A blank line may bridge two halves of ONE diagram, but it
                    # must NOT reach across and annex a separate block - a bare
                    # `---` separator, or another already-finished diagram.
                    if saw_blank and _is_soft_diagram_line(lines[j]):
                        break
                    saw_blank = False
                    j += 1
                elif not lines[j].strip() and not saw_blank:
                    saw_blank = True
                    j += 1
                else:
                    break
            while j > i and not lines[j - 1].strip():
                j -= 1
            if j - i >= 2:
                out_lines.append(_make_placeholder("\n".join(lines[i:j])))
                i = j
                continue
        out_lines.append(lines[i])
        i += 1
    llm_response = "\n".join(out_lines)

    return llm_response, placeholders


def _restore_diagram_placeholders(text, placeholders):
    """Swap every NUL-wrapped DGRM_<idx> token back to its
    <pre class="ascii-diagram">...</pre> HTML.

    Substitution repeats to a FIXED POINT so a token that (re)appears inside
    another placeholder HTML string still expands, and any token that STILL
    survives is deleted rather than shipped to the browser - a leaked
    placeholder is how a whole diagram once rendered as the bare text
    "DGRM_0". The closing NUL sweep guarantees no sentinel byte reaches the
    chat either.
    """
    for _pass in range(len(placeholders) + 1):
        if _PLACEHOLDER_PREFIX not in text:
            break
        for idx, html in enumerate(placeholders):
            text = text.replace(_PLACEHOLDER_PREFIX + str(idx) + _NUL, html)
    text = _DIAGRAM_PLACEHOLDER_RE.sub("", text)
    if _NUL in text:
        text = text.replace(_NUL, "")
    return text


def _render_exec_report_html(exec_report_entries):
    """Build the HTML rendered at the tail of a multi-turn answer when the
    user enabled the Exec report toggle. Entries are grouped by
    ``agent_key`` and each group becomes a separate table with a caption
    like "List of <Agent> Operations". Each table uses the CSS class
    ``exec-report-<agent_key>`` / ``exec-report-caption-<agent_key>`` so
    its colours mirror the matching canvas-item gradient. Returns an empty
    string when no state-changing tool calls were captured, letting the
    caller skip appending anything.
    """
    entries = [row for row in (exec_report_entries or []) if (row or {}).get("command")]
    if not entries:
        return ""

    # Preserve first-appearance order of agent_keys so the tables stack in
    # execution order rather than alphabetical order.
    ordered_keys: list[str] = []
    buckets: dict[str, list[dict]] = {}
    display_names: dict[str, str] = {}
    for row in entries:
        agent_key = str(row.get("agent_key") or "").strip() or "other"
        if agent_key not in buckets:
            ordered_keys.append(agent_key)
            buckets[agent_key] = []
            display_names[agent_key] = str(row.get("agent_display") or agent_key.title())
        buckets[agent_key].append(row)

    # Wrap the whole report in a self-contained FRAME so the execution tables
    # can never visually blend into the answer body (or the answer's own HTML
    # tables — prompt.pmt rule 6). The frame opens with a divider + a labelled
    # header bar, then the per-agent tables, so the boundary is unmistakable.
    parts = [
        '<div class="exec-report-frame">',
        '<div class="exec-report-divider" aria-hidden="true"></div>',
        '<div class="exec-report-header">',
        '<span class="exec-report-header-icon" aria-hidden="true">&#9881;</span>',
        '<span class="exec-report-header-title">Last Executions</span>',
        '<span class="exec-report-header-sub">A standalone card of the tools that '
        'actually ran &mdash; kept completely separate from the answer above.</span>',
        '</div>',
        '<div class="exec-report-block">',
    ]
    for agent_key in ordered_keys:
        rows = buckets[agent_key]
        display = display_names[agent_key]
        parts.append(
            f'<table class="exec-report-table exec-report-{_html_escape(agent_key)}">'
        )
        parts.append(
            f'<caption class="exec-report-caption exec-report-caption-{_html_escape(agent_key)}">'
            f'List of {_html_escape(display)} Operations</caption>'
        )
        parts.append(
            '<thead><tr>'
            '<th class="exec-report-col-cmd">Command</th>'
            '<th class="exec-report-col-status">Status</th>'
            '</tr></thead><tbody>'
        )
        for row in rows:
            success = bool(row.get("success"))
            status_cls = "exec-report-success" if success else "exec-report-failure"
            status_txt = "SUCCESS" if success else "FAILURE"
            # A run without a result yet is neither: never paint it green.
            outcome = str(row.get("outcome") or "")
            if success and outcome in ("running", "stopped"):
                status_cls, status_txt = "exec-report-unfinished", outcome.upper()
            parts.append(
                '<tr>'
                '<td class="exec-report-col-cmd"><pre class="exec-report-cmd">'
                f'{_html_escape(row.get("command", ""))}</pre></td>'
                f'<td class="exec-report-col-status {status_cls}">{status_txt}</td>'
                '</tr>'
            )
        parts.append('</tbody></table>')
    parts.append('</div>')   # .exec-report-block
    parts.append('</div>')   # .exec-report-frame
    return "".join(parts)


def _render_exec_denied_banner(exec_report_denied):
    """Build the big red "Execution interrupted" banner shown when the user
    DENIED a tool under Ask Execs. Surfaces what was denied (kind, agent/tool,
    program/command, and shell). Returns an empty string when nothing was
    denied. Independent of the Exec report toggle — the banner always shows on
    a denial so the user can see exactly which step was stopped."""
    denied = exec_report_denied or {}
    if not denied:
        return ""
    kind = _html_escape(denied.get("kind") or "Tool")
    agent = _html_escape(denied.get("agent_display") or denied.get("tool_name") or "operation")
    command = _html_escape(denied.get("command") or "")
    shell = _html_escape(denied.get("shell") or "")
    parameters = _html_escape(denied.get("parameters") or "")

    parts = ['<div class="exec-denied-banner">']
    parts.append('<div class="exec-denied-icon" aria-hidden="true">&#9940;</div>')
    parts.append('<div class="exec-denied-body">')
    parts.append('<div class="exec-denied-title">Execution interrupted</div>')
    parts.append(
        '<div class="exec-denied-sub">You denied the '
        f'{kind} <strong>{agent}</strong>, so I stopped right there. I halted '
        'my Multi-Turn chain at this step and didn\'t run any more tools.</div>'
    )
    if command:
        parts.append(
            '<div class="exec-denied-detail">'
            '<span class="exec-denied-label">Denied program / command</span>'
            f'<pre class="exec-denied-cmd">{command}</pre></div>'
        )
    if shell:
        parts.append(
            '<div class="exec-denied-detail">'
            '<span class="exec-denied-label">Shell</span>'
            f'<pre class="exec-denied-cmd">{shell}</pre></div>'
        )
    if parameters:
        parts.append(
            '<div class="exec-denied-detail">'
            '<span class="exec-denied-label">Parameters</span>'
            f'<pre class="exec-denied-cmd">{parameters}</pre></div>'
        )
    parts.append('</div></div>')
    return "".join(parts)


async def process_llm_response(llm_response, rag_chain, channel_layer, room_group_name, conversation_user=None, tool_calls_log=None, multi_turn_used=None, exec_report_enabled=False, exec_report_entries=None, exec_report_denied=None, persist_artifacts=True, on_saved=None):
    """
    Process the LLM response: extract snippets/programs, save to DB, clean response, and broadcast.
    """
    source_response = llm_response
    generated_artifacts = []
    if _LOG_FULL_ANSWERS:
        print("\n--- The Original LLM response is: <<<<<\n"+llm_response+"\n>>>>>")
    else:
        print(f"\n--- Original LLM response received ({len(llm_response)} chars; "
              "set TLAMATINI_LOG_FULL_ANSWERS=1 for full dumps)")

    # Extract and save snippets
    snippets = re.findall(constants.REGEX_SNIPPET_WITH_LANG, llm_response, flags=re.IGNORECASE)
    for snippet in snippets:
        snippetLanguage = snippet[0]
        snippetContent = snippet[1]
        extension = constants.EXTENSION_MAP.get(snippetLanguage, '.txt')
        snippetName = get_time_stamp() + "_" + snippetLanguage + extension
        if persist_artifacts:
            snippetName = _resolved_name(snippetName, await save_snippet(snippetName, snippetLanguage, snippetContent))
            generated_artifacts.append({"kind": "snippet", "name": snippetName, "content": snippetContent})
            print("\n--- Saved snippet: "+snippetName)

        # ALWAYS escape HTML entities for display to prevent browser rendering of tags
        # This fixes the issue where XML/HTML content was invisible
        htmlToRenderAsText = re.sub("<", "&lt;", snippetContent, flags=re.IGNORECASE)
        htmlToRenderAsText = re.sub(">", "&gt;", htmlToRenderAsText, flags=re.IGNORECASE)
        llm_response = llm_response.replace(snippetContent, htmlToRenderAsText)
        
        if (snippetLanguage == 'html' or snippetLanguage == 'xml'):
             print(f"\n--- {snippetLanguage} snippet re-rendered as text for visibility")

    # Extract and save programs
    programs = re.findall(constants.REGEX_NAMED_CODE_BLOCK, llm_response, flags=re.IGNORECASE) if persist_artifacts else []
    _seen_code_blocks = set()
    for program in programs:
        programName = program[1]
        programContent = program[2]
        # GUARD (2026-07-19) - do NOT let an EMPTY / whitespace-only block reach
        # the str.replace() below: replacing an EMPTY needle makes Python insert
        # the canvas link between EVERY SINGLE CHARACTER of the answer, which
        # shreds the whole reply into one link per letter.
        if not (programContent or '').strip():
            print("--- Skipped an EMPTY code block named '%s' (nothing to save)" % programName)
            continue
        # GUARD - the model sometimes emits the SAME block many times over. Save
        # and link it ONCE instead of writing N identical files and spamming N
        # "File ... saved!" notifications into the chat.
        _block_key = (programName, programContent)
        if _block_key in _seen_code_blocks:
            continue
        _seen_code_blocks.add(_block_key)
        programCodeInAposLang = re.match(constants.REGEX_SNIPPET_WITH_LANG, programContent, flags=re.IGNORECASE)
        
        program2Save = ""
        finalProgramName = ""
        lang = ""
        
        if programCodeInAposLang:
            programContent = programCodeInAposLang.group(2)
            program2Save = programContent.replace('```', '')
            lang = programCodeInAposLang.group(1)
            
            # Sanitize name
            programName = re.sub(r'[\\]+', '(backslash)', programName)
            programName = re.sub(r'[/]+', '(slash)', programName)
            programName = re.sub(r'[\s]+', '(space)', programName)
            finalProgramName = get_time_stamp() + "_" + programName
            
            finalProgramName = _resolved_name(finalProgramName, await save_program(finalProgramName, lang, program2Save))
            generated_artifacts.append({"kind": "program", "name": finalProgramName, "content": program2Save})
            if rag_chain:
                rag_chain.setLastProgramName(finalProgramName)
            print("\n--- Saved program: "+finalProgramName)
            llm_response = llm_response.replace(programCodeInAposLang.group(0), "<a href='#' style='font-weight: 600; color: white !important;' onclick='loadCanvas(" + '"' + finalProgramName + '"' + ");'>---Load in canvas: "+finalProgramName+"---</a><br>")
        else:
            program2Save = programContent.replace('```', '')
            
            # Sanitize name
            programName = re.sub(r'[\\]+', '(backslash)', programName)
            programName = re.sub(r'[/]+', '(slash)', programName)
            programName = re.sub(r'[\s]+', '(space)', programName)
            finalProgramName = get_time_stamp() + "_" + programName
            
            finalProgramName = _resolved_name(finalProgramName, await save_program(finalProgramName, 'by-extension', program2Save))
            generated_artifacts.append({"kind": "program", "name": finalProgramName, "content": program2Save})
            if rag_chain:
                rag_chain.setLastProgramName(finalProgramName)
            print("\n--- Saved program: "+finalProgramName)
            # NEVER replace an empty needle (see the GUARD above) - str.replace('', x)
            # would splice the link between every character of the answer.
            if programContent:
                llm_response = llm_response.replace(programContent, "<a href='#' style='font-weight: 600; color: white !important;' onclick='loadCanvas(" + '"' + finalProgramName + '"' + ");'>---Load in canvas: "+finalProgramName+"---</a><br>")

    # Handle unnamed code blocks
    _seen_unnamed_blocks = set()
    for m in (re.finditer(constants.REGEX_UNNAMED_CODE_BLOCK, llm_response, flags=re.IGNORECASE) if persist_artifacts else []):
        programContent = m.group(1)
        # Same two guards as the named blocks above: never save/link an empty
        # block, and never write the identical block twice.
        if not (programContent or '').strip():
            continue
        if programContent in _seen_unnamed_blocks:
            continue
        _seen_unnamed_blocks.add(programContent)
        baseName = 'Without_Name'
        programName = get_time_stamp() + "_" + baseName
        programCodeInAposLang = re.match(constants.REGEX_SNIPPET_WITH_LANG, programContent, flags=re.IGNORECASE)
        
        if programCodeInAposLang:
            contentInner = programCodeInAposLang.group(2)
            program2Save = contentInner.replace('```', '')
            programName = _resolved_name(programName, await save_program(programName, programCodeInAposLang.group(1), program2Save))
            generated_artifacts.append({"kind": "program", "name": programName, "content": program2Save})
            if rag_chain:
                rag_chain.setLastProgramName(programName)
            print("\n--- Saved program: "+programName)
            llm_response = llm_response.replace(m.group(0), "<a href='#' style='font-weight: 600; color: white !important;' onclick='loadCanvas(" + '"' + programName + '"' + ");'>---Load in canvas: "+programName+"---</a><br>")
        else:
            program2Save = programContent.replace('```', '')
            programName = _resolved_name(programName, await save_program(programName, 'by-extension', program2Save))
            generated_artifacts.append({"kind": "program", "name": programName, "content": program2Save})
            if rag_chain:
                rag_chain.setLastProgramName(programName)
            print("\n--- Saved program: "+programName)
            llm_response = llm_response.replace(m.group(0), "<a href='#' style='font-weight: 600; color: white !important;' onclick='loadCanvas(" + '"' + programName + '"' + ");'>---Load in canvas: "+programName+"---</a><br>")
    
    # Clean up response
    llm_response = re.sub(constants.REGEX_CODE_BEGIN, "", llm_response)
    llm_response = re.sub(constants.REGEX_CODE_END, "", llm_response)
    llm_response = re.sub(constants.REGEX_CODE_APOS, "", llm_response)

    # ASCII / box-drawing diagram capture — must run BEFORE the bold / inline
    # code / lang-marker / END-RESPONSE substitutions below, otherwise those
    # regex passes can mangle box-drawing characters and inline `*` / `` ` ``
    # glyphs that legitimately appear inside a diagram. Placeholders are
    # restored after every substitution has finished.
    llm_response, _diagram_placeholders = _wrap_diagram_blocks(llm_response)

    langs = re.findall(constants.REGEX_LANG_MARKER, llm_response)
    for lang in langs:
        llm_response = re.sub(r'\r?\n[ \t]*' + re.escape(lang) + r'\r?\n', f'\n  {lang}:\n', llm_response)

    llm_response = re.sub(constants.REGEX_DOUBLE_BR, '<br>', llm_response)
    llm_response = re.sub(r'\*\*(.*?)\*\*', r'<strong>\1</strong>', llm_response)

    llm_response = re.sub(
        r'`([^`]+)`',
        lambda m: '<code>' + m.group(1).replace('<', '&lt;').replace('>', '&gt;') + '</code>',
        llm_response
    )

    llm_response = re.sub(
        r'\r?\n?END-RESPONSE\r?\n?',
        lambda m: '<br>',
        llm_response
    )

    # Swap diagram placeholders back to their <pre class="ascii-diagram">…
    # </pre> HTML now that no further regex passes will run over the answer.
    llm_response = _restore_diagram_placeholders(llm_response, _diagram_placeholders)

    if _LOG_FULL_ANSWERS:
        print("\n--- The LLM response after cleaning is: <<<<<\n"+llm_response+"\n>>>>>")
        print("\n--- The final parsed/cleaned LLM response is: "+llm_response)
    else:
        print(f"\n--- LLM response cleaned; final length {len(llm_response)} chars")

    # NOTE (2026-07-06): the LLM-based SUCCESS/FAILURE answer classifier was
    # dropped entirely. The "Create Flow" button no longer depends on a verdict
    # for the whole answer — it is shown whenever Multi-Turn ran and at least one
    # agent executed SUCCESSFULLY, and the generated flow is built from ONLY the
    # successfully-executed agents (failed executions are dropped at build time).
    # No answer_success flag is computed or broadcast anymore.

    # Build the system-appended section (Exec report tables + Ask-Execs denial
    # banner) SEPARATELY from the answer prose, then join it on with the
    # EXEC_REPORT_BOUNDARY sentinel. The sentinel — not bare concatenation — is
    # what guarantees the execution tables can never visually merge into the
    # answer body: the frontend splits on it and parses each half as its own
    # innerHTML, so an unclosed HTML table in the prose (prompt.pmt rule 6)
    # cannot foster-parent the exec tables into itself. The frame markup +
    # boundary together are belt-and-suspenders.
    system_section_parts = []

    # Exec report HTML (one per-agent table per state-changing tool that fired),
    # but only when the user enabled the Exec report checkbox AND at least one
    # capture was recorded.
    entries_count = len(exec_report_entries) if exec_report_entries else 0
    print(
        f"--- process_llm_response: exec_report_enabled={exec_report_enabled} "
        f"exec_report_entries_count={entries_count}"
    )
    if exec_report_enabled:
        exec_report_html = _render_exec_report_html(exec_report_entries)
        if exec_report_html:
            system_section_parts.append(exec_report_html)
            print(f"--- process_llm_response: appended exec_report HTML ({len(exec_report_html)} chars)")
        else:
            print("--- process_llm_response: exec_report HTML empty (no state-changing tool rows captured)")

    # The red "Execution interrupted" banner when the user DENIED a tool under
    # Ask Execs. It goes AFTER the exec report tables (so the user first sees
    # what DID execute, then the big stop indicating where the chain was halted)
    # but is NOT gated on exec_report_enabled — a denial always shows the banner.
    if exec_report_denied:
        denied_banner = _render_exec_denied_banner(exec_report_denied)
        if denied_banner:
            system_section_parts.append(denied_banner)
            print("--- process_llm_response: appended Ask-Execs denial banner")

    # Join the isolated system section onto the answer with the boundary
    # sentinel — only when there is something to append, so a plain answer is
    # never followed by a stray marker. Persisted into the saved message verbatim
    # so a chat reload splits and re-isolates it identically.
    if system_section_parts:
        llm_response = llm_response + EXEC_REPORT_BOUNDARY + "".join(system_section_parts)

    # Persist the final message — including any appended exec report tables —
    # so reloading the chat history restores the exec report HTML verbatim,
    # independently of the SUCCESS/FAILURE verdict above.
    print("\n--- We take the parsed/processed response by the LLM and save it to the DB")
    bot_user, _ = await get_or_create_bot_user()
    # Only executor-captured successful outputs can grant file download access.
    for tool_call in tool_calls_log or []:
        if isinstance(tool_call, dict) and tool_call.get("success") is True:
            generated_artifacts.extend(tool_call.get("response_files") or [])
    answer_message_id = await save_message(bot_user, llm_response, conversation_user=conversation_user,
                                           response_files=generated_artifacts)
    # Voice Mode: a spoken answer the user talks over is shortened to what was heard.
    if on_saved is not None:
        try:
            on_saved(answer_message_id)
        except Exception as saved_err:  # noqa: BLE001 - a listener must never cost the answer
            print(f"--- [VOICE-MODE] saved-answer listener skipped: {saved_err}")

    if channel_layer:
        # The owned RC transport displays inert text. Give it the original
        # answer before HTML rendering can consume literal angle brackets.
        # Normal channels and the stored rich answer keep their existing path.
        capture_source = getattr(channel_layer, 'capture_source_answer', None)
        if callable(capture_source):
            capture_source(room_group_name, source_response, ''.join(system_section_parts))
        broadcast_msg = {'type': 'agent_message', 'message': llm_response, 'username': 'Tlamatini', 'message_id': answer_message_id}
        if tool_calls_log:
            broadcast_msg['tool_calls_log'] = tool_calls_log
        if multi_turn_used:
            broadcast_msg['multi_turn_used'] = True
        await channel_layer.group_send(room_group_name, broadcast_msg)
    print("--- Bot message broadcast to room.")
    return llm_response
