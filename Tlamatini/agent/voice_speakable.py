# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""What Tlamatini says out loud (Voice Mode, Phase 2).

Standard library only. Two jobs:

* ``SpeechChunker`` turns the model's answer, while it is still being written, into
  the sentences she speaks. Each sentence is released the moment it is complete, so
  she starts talking at the first sentence instead of after the whole answer.
* The sanitizer says what is on the screen instead of reading it: code, tables and
  long lists stay on screen and she says what she put there; links, paths, Markdown
  marks, emojis and HTML are never read aloud; numbers with units are said the way a
  person says them. ``host_voice.plain_text`` delegates to ``markup_to_text``.

Design: "Start Voice Mode in Tlamatini", sections 7.3 (chunker) and 7.4 (sanitizer).
Every sentence carries two texts: ``text`` is the caption (her words, as written) and
``spoken`` is what the voice engine reads (the pronunciation lexicon applied).
"""
import re
import unicodedata
from dataclasses import dataclass
from html import unescape
from urllib.parse import urlsplit

EDITION_LANGUAGE = "en"
LANGUAGES = ("en", "es")
MAX_TEXT = 20000
SENTINEL = "END-RESPONSE"

FIRST_COMMA_CHARS = 30    # the first sentence may end at a comma once it is this long
MIN_UNIT_CHARS = 25       # a shorter piece is joined to the next one
MAX_UNIT_CHARS = 220      # a longer one is split at a comma, a conjunction or a space


@dataclass(frozen=True)
class Sentence:
    text: str      # the caption: what she says, as written words
    spoken: str    # what the voice engine reads


def language_of(language):
    """'en' or 'es'; anything else is the edition's language."""
    code = str(language or "").strip().lower()[:2]
    return code if code in LANGUAGES else EDITION_LANGUAGE


# ------------------------------------------------------------------ phrases
_PHRASES = {
    "en": {
        "code_named": "I've put the code for {name} on screen.",
        "code": "I've put some code on screen.",
        "table_rows": "There's a table with {rows} on screen.",
        "table": "There's a table on screen.",
        "row": "one row",
        "rows": "{count} rows",
        "more": "And {count} more on screen.",
        "link": "a link to {host}",
        "link_plain": "a link",
        "file": "the file {name}",
        "folder": "the folder {name}",
        "done": "done",
        "warning": "warning",
        "to": "to",
        "percent": "percent",
        "degrees": "degrees",
    },
    "es": {
        "code_named": "Puse el código de {name} en la pantalla.",
        "code": "Puse un código en la pantalla.",
        "table_rows": "Hay una tabla con {rows} en la pantalla.",
        "table": "Hay una tabla en la pantalla.",
        "row": "una fila",
        "rows": "{count} filas",
        "more": "Y {count} más en la pantalla.",
        "link": "un enlace a {host}",
        "link_plain": "un enlace",
        "file": "el archivo {name}",
        "folder": "la carpeta {name}",
        "done": "listo",
        "warning": "aviso",
        "to": "a",
        "percent": "por ciento",
        "degrees": "grados",
    },
}

_SMALL_NUMBERS = {
    "en": ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
           "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen",
           "eighteen", "nineteen", "twenty"),
    "es": ("cero", "uno", "dos", "tres", "cuatro", "cinco", "seis", "siete", "ocho", "nueve", "diez",
           "once", "doce", "trece", "catorce", "quince", "dieciséis", "diecisiete", "dieciocho",
           "diecinueve", "veinte"),
}

_UNIT_WORDS = {
    "en": {
        "ms": ("millisecond", "milliseconds"), "s": ("second", "seconds"), "min": ("minute", "minutes"),
        "KB": ("kilobyte", "kilobytes"), "MB": ("megabyte", "megabytes"),
        "GB": ("gigabyte", "gigabytes"), "TB": ("terabyte", "terabytes"),
        "KiB": ("kilobyte", "kilobytes"), "MiB": ("megabyte", "megabytes"),
        "GiB": ("gigabyte", "gigabytes"), "TiB": ("terabyte", "terabytes"),
        "GHz": ("gigahertz", "gigahertz"), "MHz": ("megahertz", "megahertz"),
        "kHz": ("kilohertz", "kilohertz"), "Hz": ("hertz", "hertz"),
        "°C": ("degree Celsius", "degrees Celsius"),
    },
    "es": {
        "ms": ("milisegundo", "milisegundos"), "s": ("segundo", "segundos"), "min": ("minuto", "minutos"),
        "KB": ("kilobyte", "kilobytes"), "MB": ("megabyte", "megabytes"),
        "GB": ("gigabyte", "gigabytes"), "TB": ("terabyte", "terabytes"),
        "KiB": ("kilobyte", "kilobytes"), "MiB": ("megabyte", "megabytes"),
        "GiB": ("gigabyte", "gigabytes"), "TiB": ("terabyte", "terabytes"),
        "GHz": ("gigahercio", "gigahercios"), "MHz": ("megahercio", "megahercios"),
        "kHz": ("kilohercio", "kilohercios"), "Hz": ("hercio", "hercios"),
        "°C": ("grado Celsius", "grados Celsius"),
    },
}

# Names the voices say wrongly when they read them as written (design section 7.2).
# Only the ``spoken`` text uses these; captions keep the real spelling.
_LEXICON = {
    "en": {
        "Tlamatini": "Tla-ma-tee-nee", "Ollama": "Oh-lah-mah", "ACPX": "A C P X",
        "STM32er": "S T M thirty-two er", "ESP32er": "E S P thirty-two er", "PDFer": "P D F er",
        "PPTXer": "P P T X er", "SSHer": "S S H er", "SCPer": "S C P er", "SQLer": "S Q L er",
        "PSer": "P S er", "MCP": "M C P", "MCPs": "M C Ps", "XAIHT": "X A I H T",
    },
    "es": {
        "Ollama": "Olama", "ACPX": "A C P X", "STM32er": "S T M treinta y dos er",
        "ESP32er": "E S P treinta y dos er", "PDFer": "P D F er", "PPTXer": "P P T X er",
        "SSHer": "S S H er", "SCPer": "S C P er", "SQLer": "S Q L er", "PSer": "P S er",
        "MCP": "M C P", "MCPs": "M C Ps", "XAIHT": "X A I H T", "Angela": "Ángela",
    },
}
_LEXICON_RE = {
    lang: re.compile(r"(?<![\w-])(" + "|".join(re.escape(word) for word in sorted(table, key=len, reverse=True))
                     + r")(?![\w-])")
    for lang, table in _LEXICON.items()
}


def phrase(key, language, **values):
    return _PHRASES[language_of(language)][key].format(**values)


def number_words(count, language):
    """Small counts as words ("six more"); larger ones stay digits, which every voice reads."""
    lang = language_of(language)
    if isinstance(count, int) and 0 <= count <= 20:
        return _SMALL_NUMBERS[lang][count]
    return str(count)


def describe_code(name, language):
    name = str(name or "").strip().replace("\\", "/").split("/")[-1][:80]
    return phrase("code_named", language, name=name) if name else phrase("code", language)


def describe_table(rows, language):
    if not rows or rows < 1:
        return phrase("table", language)
    lang = language_of(language)
    count = phrase("row", lang) if rows == 1 else phrase("rows", lang, count=number_words(rows, lang))
    return phrase("table_rows", lang, rows=count)


def describe_more(count, language):
    return phrase("more", language, count=number_words(count, language))


def pronounce(text, language):
    """The pronunciation lexicon: only for what the voice engine reads."""
    lang = language_of(language)
    return _LEXICON_RE[lang].sub(lambda match: _LEXICON[lang][match.group(1)], str(text or ""))


# ------------------------------------------------------------------ markup
_TAGS = re.compile(r"<[^>]+>")
_DROP_BLOCKS = re.compile(
    r"<(script|style)\b[^>]*>.*?</\1\s*>|<table\b[^>]*exec-report[^>]*>.*?</table\s*>",
    re.IGNORECASE | re.DOTALL)


def markup_to_text(value, limit=MAX_TEXT):
    """Plain text from an answer: no markup, no END-RESPONSE sentinel, no Exec Report."""
    text = str(value or "")
    if "<" in text:
        text = _DROP_BLOCKS.sub(" ", text)
        text = _TAGS.sub(" ", text)
    text = unescape(text).replace(SENTINEL, " ")
    return re.sub(r"\s+", " ", text).strip()[:limit]


# ------------------------------------------------------------- one sentence
_BREAK_TAGS = re.compile(r"<br\s*/?>", re.IGNORECASE)
_IMAGE = re.compile(r"!\[[^\]\n]*\]\([^)\n]*\)")
_MD_LINK = re.compile(r"\[([^\]\n]+)\]\((?:[^()\s]|\([^()\s]*\))+(?:\s+\"[^\"\n]*\")?\)")
_URL = re.compile(r"(?:https?://|www\.)[^\s<>\"'`]+", re.IGNORECASE)
_WIN_PATH = re.compile(r"(?<![\w\\/])(?:[A-Za-z]:\\|\\\\[\w.$-]+\\)[^\s\"'<>|?*]*")
_POSIX_PATH = re.compile(r"(?<![\w.:/~\\-])(?:~|\.{1,2})?/(?:[\w.@+-]+/)+[\w.@+-]*")
_CODE_SPAN = re.compile(r"`([^`\n]+)`")
_BOLD = re.compile(r"(\*\*|__)(?=\S)(.+?)(?<=\S)\1")
_ITALIC_STAR = re.compile(r"(?<![\w*])\*(?=\S)([^*\n]+?)(?<=\S)\*(?![\w*])")
_ITALIC_UNDER = re.compile(r"(?<![\w_])_(?=\S)([^_\n]+?)(?<=\S)_(?![\w_])")
_STRIKE = re.compile(r"~~(.+?)~~")
_LEAD = re.compile(r"^\s*(?:#{1,6}\s+|>\s?|(?:[-*•+]|\d{1,3}[.)])\s+)+")
_PERCENT = re.compile(r"(\d+(?:[.,]\d+)?)\s?%")
_UNITS_RE = re.compile(
    r"(?<![\w.])(\d+(?:[.,]\d+)?)\s?(ms|min|KiB|MiB|GiB|TiB|KB|MB|GB|TB|GHz|MHz|kHz|Hz|°C)(?![A-Za-z0-9])")
_SECONDS_RE = re.compile(r"(?<![\w.])(?:(\d+[.,]\d+)\s?|(\d+)\s)s(?![A-Za-z0-9])")
_TRAILING = ".,;:!?)]}\"'"
_LINK_NOUN = re.compile(r"\b(?:link|enlace|url|website|site|page|sitio|p[aá]gina)$", re.IGNORECASE)
_PATH_NOUN = re.compile(r"\b(?:folder|file|directory|carpeta|archivo|directorio|fichero)$", re.IGNORECASE)
_SYMBOL_KEYS = {"✓": "done", "✔": "done", "✅": "done", "☑": "done",
                "⚠": "warning", "→": "to"}
_DECORATIONS = {"done", "warning"}    # dropped when they only decorate the words after them
_INVISIBLE = {chr(0xFE0F), chr(0xFE0E), chr(0x200D), chr(0x20E3)}   # emoji selectors, joiner, keycap


def _split_trailing(token):
    tail = ""
    while token and token[-1] in _TRAILING:
        tail = token[-1] + tail
        token = token[:-1]
    return token, tail


def _named_before(match, noun):
    """True when the words just before already name it: "the folder <path>"."""
    return bool(noun.search(match.string[:match.start()].rstrip()))


def _link(match, language):
    url, tail = _split_trailing(match.group(0))
    try:
        host = urlsplit(url if "://" in url else "http://" + url).hostname or ""
    except ValueError:
        host = ""
    if host.startswith("www."):
        host = host[4:]
    if host and _named_before(match, _LINK_NOUN):
        return host + tail
    return (phrase("link", language, host=host) if host else phrase("link_plain", language)) + tail


def _path(match, language):
    path, tail = _split_trailing(match.group(0))
    parts = [part for part in re.split(r"[\\/]+", path) if part and not part.endswith(":")]
    if not parts:
        return match.group(0)
    name = parts[-1]
    if _named_before(match, _PATH_NOUN):
        return name + tail
    key = "file" if re.search(r"\.[A-Za-z0-9]{1,8}$", name) else "folder"
    return phrase(key, language, name=name) + tail


def _unit(value, unit, language):
    singular, plural = _UNIT_WORDS[language_of(language)][unit]
    return "%s %s" % (value, singular if value == "1" else plural)


def _decorates_words(text, start):
    """True when a symbol only decorates the words after it: "✅ All tests passed"."""
    for char in text[start:]:
        if char.isspace() or char in _INVISIBLE or unicodedata.category(char) == "So":
            continue
        return char.isalnum()
    return False


def _symbols(text, language):
    out = []
    for index, char in enumerate(text):
        if char in _SYMBOL_KEYS:
            key = _SYMBOL_KEYS[char]
            if key in _DECORATIONS and _decorates_words(text, index + 1):
                continue
            out.append(" %s " % phrase(key, language))
        elif char in _INVISIBLE or 0x1F3FB <= ord(char) <= 0x1F3FF:
            continue
        elif char == "°":
            out.append(" %s" % phrase("degrees", language))
        elif char in "•▪◦":
            out.append(" ")
        elif unicodedata.category(char) == "So":
            continue
        else:
            out.append(char)
    return "".join(out)


def clean_inline(text, language=EDITION_LANGUAGE):
    """One piece of an answer, made speakable (no blocks here; the chunker handles them)."""
    lang = language_of(language)
    text = str(text or "").replace(SENTINEL, " ")
    if "<" in text:
        text = _BREAK_TAGS.sub(" ", text)
        text = _TAGS.sub(" ", text)
    text = unescape(text)
    text = _IMAGE.sub(" ", text)
    text = _MD_LINK.sub(lambda m: m.group(1), text)
    text = _URL.sub(lambda m: _link(m, lang), text)
    text = _WIN_PATH.sub(lambda m: _path(m, lang), text)
    text = _POSIX_PATH.sub(lambda m: _path(m, lang), text)
    text = _CODE_SPAN.sub(lambda m: m.group(1), text)
    text = _BOLD.sub(lambda m: m.group(2), text)
    text = _STRIKE.sub(lambda m: m.group(1), text)
    text = _ITALIC_STAR.sub(lambda m: m.group(1), text)
    text = _ITALIC_UNDER.sub(lambda m: m.group(1), text)
    text = _LEAD.sub("", text)
    text = _PERCENT.sub(lambda m: "%s %s" % (m.group(1), phrase("percent", lang)), text)
    text = _UNITS_RE.sub(lambda m: _unit(m.group(1), m.group(2), lang), text)
    text = _SECONDS_RE.sub(lambda m: _unit(m.group(1) or m.group(2), "s", lang), text)
    text = _symbols(text, lang)
    text = text.replace("\\", " ").replace("_", " ")
    text = re.sub(r"[*#`|~^]+", " ", text)
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"\s+([,.;:!?…])", r"\1", text)
    return text.strip()


# ------------------------------------------------------------------ chunker
_OPENERS = re.compile(r"BEGIN-CODE<<<|```|<pre\b|<table\b|<ul\b|<ol\b|<think>|^[ \t]*\|",
                      re.IGNORECASE | re.MULTILINE)
_CANDIDATE = re.compile(r"\n|[.!?…]+[\"'”’)\]]*(?=\s)|[;:](?=\s)|,(?=\s)")
_LIST_MARK = re.compile(r"^\s*(?:[-*•+]|\d{1,3}[.)])\s+")
_CUTS = re.compile(r",\s|;\s|\s(?:and|but|or|so|because|y|pero|o|porque|aunque)\s", re.IGNORECASE)
_SENTENCE_END = re.compile(r"[.!?…:;,]$")
_ITEM_END = re.compile(r"[.!?…:;,][\"'”’)\]]*$")


def _as_sentence(text):
    """A list item said on its own ends like a sentence: a pause and a falling voice."""
    text = text.rstrip()
    return text if not text or _ITEM_END.search(text) else text + "."
_TABLE_SEPARATOR = re.compile(r"\|?[\s:|-]+\|?")
# Words that a period follows without ending the sentence ("Dr. Smith", "p. ej.").
_NEVER_END = frozenset({
    "dr", "dra", "mr", "mrs", "ms", "sr", "sra", "srta", "sres", "lic", "ing", "prof", "st", "jr",
    "ud", "uds", "vs", "e.g", "i.e", "eg", "ie", "ej", "cf", "approx", "aprox", "fig", "num", "núm",
    "tel", "av", "dept", "depto", "vol", "pág", "pag",
})


def _html_rows(block):
    rows = re.findall(r"<tr\b.*?(?=<tr\b|</table|$)", block, re.IGNORECASE | re.DOTALL)
    data = sum(1 for row in rows if re.search(r"<td\b", row, re.IGNORECASE))
    return data or max(len(rows) - 1, 0)


class SpeechChunker:
    """Feed the answer as it is written; take back the sentences she can say now."""

    def __init__(self, language=EDITION_LANGUAGE, first_comma_chars=FIRST_COMMA_CHARS,
                 min_chars=MIN_UNIT_CHARS, max_chars=MAX_UNIT_CHARS):
        self.language = language_of(language)
        self.first_comma_chars = first_comma_chars
        self.min_chars = min_chars
        self.max_chars = max(60, int(max_chars))
        self._buf = ""
        self._pending = ""
        self._released = 0
        self._at_line_start = True
        self._line_kind = "text"
        self._list_count = 0
        self._list_hidden = 0
        self._finished = False

    # -------------------------------------------------------------- public
    def feed(self, delta):
        """Return the sentences completed by this piece of the answer."""
        if self._finished or not delta:
            return []
        self._buf += str(delta)
        out = []
        self._drain(out, final=False)
        return out

    def finish(self):
        """The answer is complete: return everything that is left."""
        if self._finished:
            return []
        out = []
        self._drain(out, final=True)
        self._end_list(out)
        if self._pending:
            text, self._pending = self._pending, ""
            self._release(text, out)
        self._finished = True
        return out

    # ------------------------------------------------------------- blocks
    def _drain(self, out, final):
        while True:
            opener = self._find_opener()
            if opener is None:
                self._advance(self._scan_text(self._buf, out, final))
                return
            start, kind = opener
            if start:
                self._scan_text(self._buf[:start], out, True)
                self._advance(start)
            end = self._block_end(kind)
            if end < 0:
                if not final:
                    return
                end = len(self._buf)
            block, self._buf = self._buf[:end], self._buf[end:]
            self._end_list(out)
            for text in self._describe(kind, block):
                self._emit(text, out)
            self._at_line_start = block.endswith("\n")

    def _find_opener(self):
        for match in _OPENERS.finditer(self._buf):
            token = match.group(0).lower()
            if token.lstrip(" \t").startswith("|"):
                if match.start() == 0 and not self._at_line_start:
                    continue
                return match.start(), "mdtable"
            if token.startswith("begin-code"):
                return match.start(), "code"
            if token == "```":
                return match.start(), "fence"
            return match.start(), token.strip("<>")
        return None

    def _block_end(self, kind):
        buf = self._buf
        if kind == "code":
            index = buf.find("END-CODE", len("BEGIN-CODE<<<"))
            return index + len("END-CODE") if index >= 0 else -1
        if kind == "fence":
            index = buf.find("```", 3)
            return index + 3 if index >= 0 else -1
        if kind == "think":
            index = buf.find("</think>")
            return index + len("</think>") if index >= 0 else -1
        if kind == "mdtable":
            position = 0
            while True:
                newline = buf.find("\n", position)
                if newline < 0:
                    return -1
                rest = buf[newline + 1:].lstrip(" \t")
                if not rest:
                    return -1
                if rest[0] != "|":
                    return newline + 1
                position = newline + 1
        match = re.compile(r"</%s\s*>" % kind, re.IGNORECASE).search(buf)
        return match.end() if match else -1

    def _describe(self, kind, block):
        lang = self.language
        if kind == "think":
            return []
        if kind == "code":
            match = re.match(r"BEGIN-CODE<<<(.*?)>>>", block, re.DOTALL)
            return [describe_code(match.group(1) if match else "", lang)]
        if kind in ("fence", "pre"):
            return [describe_code("", lang)]
        if kind == "table":
            return [describe_table(_html_rows(block), lang)]
        if kind == "mdtable":
            lines = [line for line in block.splitlines() if line.strip().startswith("|")]
            rows = len(lines)
            if rows >= 2 and _TABLE_SEPARATOR.fullmatch(lines[1].strip()):
                rows -= 2
            else:
                rows -= 1
            return [describe_table(rows, lang)]
        items = re.findall(r"<li\b[^>]*>(.*?)(?=<li\b|</[uo]l\s*>|$)", block, re.IGNORECASE | re.DOTALL)
        items = [_as_sentence(text) for text in (clean_inline(item, lang) for item in items) if text]
        spoken = items[:3]
        if len(items) > 3:
            spoken.append(describe_more(len(items) - 3, lang))
        return spoken

    # --------------------------------------------------------------- text
    def _advance(self, count):
        if count > 0:
            self._at_line_start = self._buf[count - 1] == "\n"
            self._buf = self._buf[count:]

    def _starts_line(self, text, position):
        return (position == 0 and self._at_line_start) or (position > 0 and text[position - 1] == "\n")

    def _scan_text(self, text, out, final):
        """Release every complete unit of ``text``; return how much of it was used."""
        position = 0
        for match in _CANDIDATE.finditer(text):
            if match.start() < position:
                continue
            mark = match.group(0)
            piece = text[position:match.end()]
            if mark[0] == ",":
                if self._released or len(clean_inline(self._pending + " " + piece, self.language)) \
                        < self.first_comma_chars:
                    continue
                ahead = text[match.end():match.end() + self.min_chars]
                if not final and len(ahead) < self.min_chars:
                    return position     # wait for a few more words before deciding
                if re.search(r"[.!?…]", ahead):
                    continue            # the sentence ends a few words later: keep it whole
            elif mark[0] == "." and not self._sentence_ends(text, position, match):
                continue
            self._unit(piece, out, self._starts_line(text, position))
            position = match.end()
        rest = text[position:]
        if final:
            if rest.strip():
                self._unit(rest, out, self._starts_line(text, position))
            return len(text)
        cut = self._forced_cut(rest)
        if cut:
            self._unit(rest[:cut], out, self._starts_line(text, position), cut=True)
            position += cut
        return position

    def _sentence_ends(self, text, position, match):
        dots = match.group(0).rstrip("\"'”’)]")
        if len(dots) > 1:
            return True     # an ellipsis
        before = text[position:match.start()]
        word = re.search(r"(\S+)$", before)
        if not word:
            return True
        token = word.group(1).lstrip("(\"'“‘[¿¡").lower().rstrip(".")
        if token in _NEVER_END:
            return False
        if len(token) == 1 and token.isalpha():
            return False    # an initial: "J. R. R. Tolkien", "p. ej."
        if token.isdigit():
            start = position + word.start()
            newline = text.rfind("\n", 0, start)
            if (newline >= 0 or self._at_line_start) and not text[newline + 1:start].strip():
                return False    # "1. item": a list number
        if token == "etc":
            following = text[match.end():].lstrip()
            return bool(following) and following[0].isupper()
        return True

    def _forced_cut(self, rest):
        """A long sentence still being written: say its first part at a comma or a space."""
        if len(rest) <= self.max_chars + self.max_chars // 2:
            return 0
        best = -1
        for match in _CUTS.finditer(rest, 0, self.max_chars):
            if match.start() >= self.max_chars // 3:
                best = match.start() + (1 if rest[match.start()] in ",;" else 0)
        if best < 0:
            space = rest.rfind(" ", self.max_chars // 3, self.max_chars)
            best = space if space > 0 else self.max_chars
        return best

    # -------------------------------------------------------------- units
    def _unit(self, raw, out, line_start, cut=False):
        if not raw.strip():
            return
        marker = _LIST_MARK.match(raw) if line_start else None
        if marker:
            self._list_count += 1
            self._line_kind = "item"
            if self._list_count > 3:
                self._list_hidden += 1
                return
            raw = raw[marker.end():]
        elif line_start:
            self._end_list(out)
            self._line_kind = "text"
        elif self._line_kind == "item" and self._list_count > 3:
            return      # the rest of an item that is not read aloud
        text = clean_inline(raw, self.language)
        if text and self._line_kind == "item" and not cut:
            text = _as_sentence(text)       # an item that ends here, without its period
        if text:
            self._emit(text, out)

    def _end_list(self, out):
        hidden = self._list_hidden
        self._list_count = self._list_hidden = 0
        if hidden:
            self._emit(describe_more(hidden, self.language), out)

    def _emit(self, text, out):
        text = text.strip()
        if not text:
            return
        if self._pending:
            joiner = " " if _SENTENCE_END.search(self._pending) else ". "
            text = self._pending + joiner + text
            self._pending = ""
        if len(text) < self.min_chars:
            self._pending = text
            return
        self._release(text, out)

    def _release(self, text, out):
        while len(text) > self.max_chars:
            cut = self._cut_point(text)
            piece, text = text[:cut].rstrip(), text[cut:].lstrip()
            if piece:
                out.append(Sentence(piece, pronounce(piece, self.language)))
                self._released += 1
        if text:
            out.append(Sentence(text, pronounce(text, self.language)))
            self._released += 1

    def _cut_point(self, text):
        best = -1
        for match in _CUTS.finditer(text, 0, self.max_chars):
            if match.start() >= self.max_chars // 3:
                best = match.start() + (1 if text[match.start()] in ",;" else 0)
        if best < 0:
            space = text.rfind(" ", self.max_chars // 3, self.max_chars)
            best = space if space > 0 else self.max_chars
        return best


def speakable(text, language=EDITION_LANGUAGE):
    """A whole answer at once, as the sentences she would say."""
    chunker = SpeechChunker(language)
    sentences = chunker.feed(text) + chunker.finish()
    return " ".join(sentence.text for sentence in sentences)
