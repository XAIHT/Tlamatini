# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Voice Mode contract shared by Django and the carried-Python Ear worker.

Standard library only. The web process imports it as ``agent.voice_mode_settings``;
``agents/whisperer/voice_ear_worker.py`` imports the copy at the installation root,
exactly like ``chat_voice_settings.py``. Both sides validate the same settings, so
nothing from the browser can name a file, an engine secret or a model path.

It also owns the two wire formats (browser audio frames and the private
web-process <-> Ear framing) and the small word rules the Ear uses to decide that
the user has really finished speaking (Phase 0, RESULTS.md section 9: "also check
the text before answering").
"""
import json
import re
import struct
import unicodedata

EDITION_LANGUAGE = "en"

# --------------------------------------------------------------- browser frames
# 0-1 magic "TV" · 2 version · 3 kind · 4-7 sequence · 8-11 media ms · 12-15 turn id
FRAME_MAGIC = b"TV"
FRAME_VERSION = 1
KIND_MIC_PCM = 1
KIND_SPEECH_PCM = 2            # her voice to the browser: sequence = sentence id, media ms = piece
HEADER = struct.Struct("<2sBBIII")
HEADER_SIZE = HEADER.size
SAMPLE_RATE = 16000
FRAME_SAMPLES = 320            # 20 ms of 16 kHz audio
MAX_TEXT_FRAME = 16 * 1024     # JSON control messages from the browser
MAX_AUDIO_FRAME = 4 * 1024     # one microphone frame
MAX_FRAMES_PER_SECOND = 60     # 50 expected; more is a flood (close 4429)


def parse_audio_frame(data):
    """Return (seq, media_ms, turn_id, pcm) for one browser frame, or raise ValueError."""
    if not isinstance(data, (bytes, bytearray)) or len(data) > MAX_AUDIO_FRAME:
        raise ValueError("Audio frame too large.")
    if len(data) < HEADER_SIZE + 2:
        raise ValueError("Audio frame too short.")
    magic, version, kind, seq, media_ms, turn_id = HEADER.unpack_from(data)
    if magic != FRAME_MAGIC or version != FRAME_VERSION or kind != KIND_MIC_PCM:
        raise ValueError("Not a Tlamatini voice frame.")
    payload = bytes(data[HEADER_SIZE:])
    if len(payload) % 2:
        raise ValueError("Microphone audio must be 16-bit.")
    return seq, media_ms, turn_id, payload


def pack_audio_frame(seq, media_ms, turn_id, pcm):
    """The browser's frame layout, for tests and fixtures."""
    return HEADER.pack(FRAME_MAGIC, FRAME_VERSION, KIND_MIC_PCM, seq & 0xFFFFFFFF,
                       media_ms & 0xFFFFFFFF, turn_id & 0xFFFFFFFF) + bytes(pcm)


def pack_speech_frame(sentence_id, piece, turn_id, pcm):
    """One piece of her voice for the browser: 16-bit mono PCM at the rate of its sentence."""
    return HEADER.pack(FRAME_MAGIC, FRAME_VERSION, KIND_SPEECH_PCM, sentence_id & 0xFFFFFFFF,
                       piece & 0xFFFFFFFF, turn_id & 0xFFFFFFFF) + bytes(pcm)


def parse_speech_frame(data):
    """Return (sentence_id, piece, turn_id, pcm) for one speech frame, or raise ValueError."""
    if not isinstance(data, (bytes, bytearray)) or len(data) < HEADER_SIZE:
        raise ValueError("Speech frame too short.")
    magic, version, kind, sentence_id, piece, turn_id = HEADER.unpack_from(data)
    if magic != FRAME_MAGIC or version != FRAME_VERSION or kind != KIND_SPEECH_PCM:
        raise ValueError("Not a Tlamatini speech frame.")
    return sentence_id, piece, turn_id, bytes(data[HEADER_SIZE:])


# ------------------------------------------------- web process <-> Ear framing
WIRE_JSON = 1
WIRE_PCM = 2
MAX_WIRE_FRAME = 131072
_WIRE = struct.Struct("<IB")   # payload length, kind


def pack_wire(kind, payload):
    if isinstance(payload, dict):
        payload = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    if len(payload) > MAX_WIRE_FRAME:
        raise ValueError("Voice frame too large.")
    return _WIRE.pack(len(payload), kind) + payload


def _read_exact(stream, size):
    chunks, remaining = [], size
    while remaining:
        chunk = stream.read(remaining)
        if not chunk:
            return None
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


def read_wire(stream):
    """Read one frame from a binary stream: (kind, dict or bytes), or None at EOF."""
    head = _read_exact(stream, _WIRE.size)
    if head is None:
        return None
    length, kind = _WIRE.unpack(head)
    if length > MAX_WIRE_FRAME or kind not in (WIRE_JSON, WIRE_PCM):
        raise ValueError("Invalid voice frame.")
    payload = _read_exact(stream, length) if length else b""
    if payload is None:
        return None
    if kind == WIRE_JSON:
        message = json.loads(payload.decode("utf-8"))
        if not isinstance(message, dict):
            raise ValueError("Voice control frames are JSON objects.")
        return kind, message
    return kind, payload


# ----------------------------------------------------------------- settings
# Classic end of turn plus a words check. "check": the pause after which the Ear
# writes down what was said and looks at its last words; "cap": the longest pause
# before she answers anyway. A sentence that ends on "and", "the", "que", ... waits
# for the cap, so a pause in the middle of a sentence does not cut the user off.
# "turn" (Phase 2): after this pause Smart Turn listens to HOW the user spoke; when it
# is sure the sentence is finished the words check runs at once instead of at "check".
# "barge" (Phase 2): how long the user must talk over her before her voice pauses.
# Measured 2026-12-02 on the visible test's recordings: "balanced" pauses her about
# 230 ms after the first word in English and in Spanish (0.24 s took 330-500 ms).
# "gate" (the sound gate, Angela 2026-12-08): once the user has talked for GATE_AFTER_S,
# the turn is a long request being dictated, and a pause to think is normal there.
# Smart Turn and finished-looking words no longer end it: only this much silence does,
# as in Whisperer's sound gate (3.5 s). Her own 34-second request was cut after a 0.9 s
# pause, because its last words ("...and a lot of that.") looked finished.
PRESETS = {
    "snappy": {"check": 0.6, "cap": 1.6, "turn": 0.20, "barge": 0.12, "gate": 2.5},
    "balanced": {"check": 0.9, "cap": 2.6, "turn": 0.25, "barge": 0.16, "gate": 3.5},
    "patient": {"check": 1.4, "cap": 4.0, "turn": 0.30, "barge": 0.32, "gate": 5.0},
}
GATE_AFTER_S = 5.0
# The longest turn, and the longest talk while she works that is still kept as words to
# steer her: three minutes (Angela, 2026-12-08; they were 60 s and 30 s). At the limit the
# words so far are written down. MAX_TURN_TEXT bounds the characters of one turn on every hop.
MAX_TURN_S = 180.0
MAX_TURN_TEXT = 12000
# Smart Turn v3.2 (Phase 0, RESULTS.md section 9): the best rule measured answers at
# once only when it is at least this sure; asking it again later only made it worse.
SMART_TURN_SURE = 0.93
# Talking over her (design 6.8): Silero at least BARGE_PROB for the preset's "barge"
# time, louder than what is left of her echo, pauses her voice. Speech that goes on
# past BACKCHANNEL_MAX_S interrupts her; a shorter sound made only of "mm-hm",
# "yeah", "ajá"... lets her go on where she paused.
BARGE_PROB = 0.6
BACKCHANNEL_MAX_S = 0.8
BACKCHANNEL_MAX_WORDS = 4
# What she said in the last seconds: words heard that are mostly hers are an echo.
SELF_ECHO_SECONDS = 8.0
SELF_ECHO_SHARE = 0.6
# Her answer cut by the user is saved as what was really heard, then this mark. The chat
# shows it; the model never reads it (voice_brain takes it off, and a note under rule 8
# says where she was cut): copied from her history, the mark began ending her answers.
INTERRUPTED_MARK = {"en": "[interrupted by the user]", "es": "[interrumpida por la persona]"}
LANGUAGES = ("auto", "en", "es")
# Her voice (Config -> Voice Mode, Phase 3) and the Mouth engine each choice asks for
# (TLAMATINI_VOICE_ENGINE). "auto": Kokoro on an NVIDIA graphics card, else the browser
# voice. Angela's choice, 2026-12-04: on a computer without one, Supertonic was slower than
# speech (gaps between sentences) and slowed the listening, so it is only used when asked
# for ("processor"). "orpheus": Orpheus through Ollama, English only, needs a fast card.
VOICES = ("auto", "processor", "orpheus", "browser")
VOICE_ENGINES = {"auto": "kokoro", "processor": "supertonic", "orpheus": "orpheus", "browser": "none"}
DEFAULTS = {"preset": "balanced", "language": EDITION_LANGUAGE, "voice": "auto"}


def validate_settings(value):
    """Return a complete, bounded settings dict; never accept anything else."""
    if value is None:
        value = {}
    if not isinstance(value, dict) or set(value) - set(DEFAULTS):
        raise ValueError("Unsupported Voice Mode settings.")
    result = dict(DEFAULTS)
    if "preset" in value:
        if value["preset"] not in PRESETS:
            raise ValueError("Unknown turn-taking preset.")
        result["preset"] = value["preset"]
    if "language" in value:
        if value["language"] not in LANGUAGES:
            raise ValueError("Use automatic, English or Spanish.")
        result["language"] = value["language"]
    if "voice" in value:
        if value["voice"] not in VOICES:
            raise ValueError("Unknown voice for Voice Mode.")
        result["voice"] = value["voice"]
    return result


def clean_hint(value):
    """The recognition vocabulary hint (her name, the user's name): short plain text."""
    text = re.sub(r"[\x00-\x1f]", " ", str(value or ""))
    return re.sub(r"\s+", " ", text).strip()[:120]


# The names on her own page, given to the recognizer with every turn: without them "canvas" was
# written down as "cambez" and "Abre Modelos" as "Abremos de los", so she could not do what was
# asked (measured 2026-12-27, Whisper base: Spanish 12 of 34 commands right without them, 29 with).
PAGE_NAMES = {
    "en": ("Tlamatini", "canvas", "Views", "Config", "Models", "Usage", "checkbox", "Multi-Turn", "ACPX",
           "Exec report", "Ask Execs", "Compact mode", "Agentic Control Panel", "Prompt Flow Panel"),
    "es": ("Tlamatini", "canvas", "Vistas", "Config", "Modelos", "Uso", "casilla", "Multi-Turn", "ACPX",
           "Exec report", "Ask Execs", "Compact mode", "Agentic Control Panel", "Prompt Flow Panel"),
}


def turn_hint(language, hint=""):
    """The words to expect in the user's own turn: the names on her page, then the page's own hint."""
    names = PAGE_NAMES.get(language) or PAGE_NAMES[EDITION_LANGUAGE]
    return ", ".join(names + tuple(p for p in (part.strip() for part in str(hint or "").split(","))
                                   if p and p not in names))


def _echoes_the_hint(words):
    """Two or more of the names in the very order of the hint: Whisper reads it back on a hum."""
    joined = " ".join(words)
    for names in PAGE_NAMES.values():
        plain = [" ".join(normalize(name)) for name in names]
        for first in range(len(plain)):
            for last in range(first + 2, len(plain) + 1):
                if joined == " ".join(plain[first:last]):
                    return True
    return False


# --------------------------------------------------------------- word rules
def normalize(text):
    text = unicodedata.normalize("NFKD", str(text or "").lower())
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return re.sub(r"[^a-z0-9' ]+", " ", text).split()


_UNFINISHED_WORDS = {
    "en": {
        "and", "or", "but", "so", "because", "then", "that", "which", "who", "whose", "if",
        "when", "while", "the", "a", "an", "of", "to", "in", "on", "at", "for", "with",
        "from", "about", "into", "like", "my", "your", "his", "her", "our", "their", "its",
        "is", "are", "was", "were", "be", "um", "uh", "er", "ah", "hmm", "erm", "also",
        "than", "as", "by", "called", "named", "please",
    },
    "es": {
        "y", "e", "o", "u", "pero", "entonces", "porque", "que", "cual", "quien", "si",
        "cuando", "mientras", "de", "del", "la", "el", "los", "las", "un", "una", "unos",
        "unas", "a", "al", "en", "con", "para", "por", "sobre", "como", "mi", "mis", "tu",
        "tus", "su", "sus", "nuestro", "nuestra", "es", "son", "esta", "estan", "este",
        "eh", "em", "mm", "pues", "osea", "llama", "llamado", "llamada", "tambien", "favor",
    },
}
_UNFINISHED_PAIRS = {
    "en": {"is called", "kind of", "sort of", "you know", "i mean", "such as"},
    "es": {"se llama", "o sea", "por favor", "es decir", "tipo de", "o sea que"},
}


def looks_unfinished(text, language=None):
    """True when the words so far end like a sentence that is still going on."""
    raw = str(text or "").strip()
    if not raw:
        return True
    if raw.endswith((",", "...", "…", "-", "—", ":", ";")):
        return True
    words = normalize(raw)
    if not words:
        return True
    languages = (language,) if language in _UNFINISHED_WORDS else tuple(_UNFINISHED_WORDS)
    last, pair = words[-1], " ".join(words[-2:])
    return any(last in _UNFINISHED_WORDS[lang] or pair in _UNFINISHED_PAIRS[lang] for lang in languages)


# Whisper invents these from silence and noise; a final that is only this is dropped.
PHANTOM_PHRASES = (
    "thank you for watching", "thanks for watching", "please subscribe",
    "subtitles by the amara org community", "you",
    "subtitulos realizados por la comunidad de amara org", "gracias por ver el video",
    "gracias por ver", "suscribete",
)


def phantom_reason(text, stats=()):
    """Why a recognised final must be dropped, or None when it is real speech."""
    words = normalize(text)
    if not words:
        return "empty"
    joined = " ".join(words)
    if joined in {" ".join(normalize(p)) for p in PHANTOM_PHRASES}:
        return "phantom"
    stats = list(stats or ())
    if stats:
        if (_echoes_the_hint(words)
                and all(float(s.get("no_speech_prob", 0) or 0) > PADDED_NO_SPEECH for s in stats)):
            return "hint"
        if any(float(s.get("compression_ratio", 0) or 0) > 2.4 for s in stats):
            return "repetition"
        if all(float(s.get("no_speech_prob", 0) or 0) > (PADDED_NO_SPEECH if s.get("padded") else 0.6)
               and float(s.get("avg_logprob", 0) or 0) < -1.0 for s in stats):
            return "no_speech"
    return None


# A short turn is written down with silence around it (the Ear's SHORT_AUDIO_S): that lets
# Whisper hear a lone "sí", but around a hum or a hiss it may invent a phrase ("¿Qué pasa?",
# "Thank you.") that just passes the usual test (no-speech 0.60). Real short words scored
# no-speech 0.07-0.58 with an average log-probability of -0.28 to -0.84; the invented ones
# 0.60 with -1.35 to -1.74 (measured 2026-12-04, Whisper base). For those turns the
# "no words" test therefore starts at 0.5; the stats say "padded".
PADDED_NO_SPEECH = 0.5


# "as": a quick "ajá" over her answer was once written down as "Ás" and stopped her (measured
# 2026-12-04, the Spanish endurance run); nobody stops her with a lone "as".
_BACKCHANNEL_WORDS = {
    "en": {"mm", "mmm", "mhm", "hm", "hmm", "uh", "huh", "uhhuh", "yeah", "yep", "yes", "right",
           "okay", "ok", "sure", "alright"},
    "es": {"aja", "aha", "ajam", "as", "mhm", "mm", "mmm", "hmm", "si", "ok", "okay", "okey",
           "claro", "andale", "orale"},
}
_ALL_BACKCHANNEL_WORDS = frozenset().union(*_BACKCHANNEL_WORDS.values())
# A short sound over her answer is written down with these words in front of it: it is
# most often one of them, and a quick "yeah" once came out as "yet" and stopped her.
BACKCHANNEL_HINT = {"en": "Okay. Yeah. Right. Sure. Alright. Mm-hmm.", "es": "Ajá. Sí. Claro. Okey. Ándale."}


def is_backchannel(text, language=None):
    """A short sound of agreement made while she speaks ("mm-hm", "yeah", "ajá", "claro"):
    she goes on. "No", "stop", "wait" or any other word is a real interruption. Every
    language is accepted: an "mm-hm" means the same in both. "All right" counts as one word:
    a quick "alright" is often written that way (measured 2026-12-02)."""
    words = re.sub(r"\ball right\b", "alright", " ".join(normalize(text))).split()
    return 0 < len(words) <= BACKCHANNEL_MAX_WORDS and all(w in _ALL_BACKCHANNEL_WORDS for w in words)


def _pairs(words):
    return {(a, b) for a, b in zip(words, words[1:])}


def is_self_echo(text, said):
    """True when what the microphone heard is mostly her own recent words (an echo the
    canceller let through). Word PAIRS are compared, so a user who repeats a common word
    of hers ("the", "is") is never mistaken for her. Needs three words or more."""
    heard = normalize(text)
    if len(heard) < 3:
        return False
    hers = set()
    for piece in said or ():
        hers |= _pairs(normalize(piece))
    pairs = list(zip(heard, heard[1:]))
    return bool(hers) and sum(1 for pair in pairs if pair in hers) / len(pairs) >= SELF_ECHO_SHARE


def heard_text(texts, played, cut=None, language=None):
    """What the user really heard of an answer they cut short: every sentence that
    played to its end, the cut sentence up to its last whole word, then the mark.

    ``texts``: {sentence_id: caption}; ``played``: ids that played to the end; ``cut``:
    (sentence_id, share of it played, 0..1), or None when the cut fell between two."""
    parts = [texts[i] for i in sorted(texts) if i in played and texts[i]]
    if cut:
        sentence_id, share = cut
        text = str(texts.get(sentence_id) or "")
        if text and sentence_id not in played:
            share = max(0.0, min(1.0, float(share or 0)))
            words, kept, end = text.split(), [], 0
            for word in words:
                end += len(word) + 1
                if end - 1 > share * len(text):
                    break           # a word she had not finished saying was not heard
                kept.append(word)
            if kept:
                parts.append(" ".join(kept))
    mark = INTERRUPTED_MARK.get(language) or INTERRUPTED_MARK[EDITION_LANGUAGE]
    return " ".join(parts + [mark])


_GOODBYES = {
    "en": {"goodbye", "goodbye tlamatini", "bye", "bye tlamatini", "bye bye",
           "end voice mode", "stop voice mode", "goodbye tlamatini end voice mode"},
    "es": {"adios", "adios tlamatini", "hasta luego", "hasta luego tlamatini",
           "termina el modo de voz", "terminar modo de voz", "salir del modo de voz"},
}


def is_goodbye(text, language=None):
    """A whole utterance that ends the session (never a sentence that contains it).

    Every language is accepted whatever was recognised: a whole "adiós, Tlamatini"
    cannot be anything else, and the language is fixed after the first turn."""
    joined = " ".join(normalize(text))
    return any(joined in phrases for phrases in _GOODBYES.values())


# ------------------------------------------------------------ spoken commands
# Phase 3. A WHOLE utterance that is one of these is a command for Voice Mode itself and is
# never sent to the chat (a sentence that only contains the word is an ordinary message).
# Both languages are accepted in both editions, like the goodbyes.
#   stop:   she stops talking, and a request still running is cancelled (like Cancel).
#   hush:   she stops talking and listens; a running request goes on.
#   repeat: she says her last answer again.
_COMMANDS = {
    "stop": {
        "stop", "stop it", "stop that", "stop now", "stop everything", "cancel", "cancel it",
        "cancel that", "cancel the request", "abort", "abort it", "never mind", "nevermind",
        "forget it", "stop the task", "cancel the task",
        "para", "paralo", "detente", "alto", "basta", "ya basta", "cancela", "cancelalo",
        "cancelar", "aborta", "abortalo", "olvidalo", "detenlo", "para todo", "cancela todo",
        "cancela la tarea", "deten la tarea",
    },
    "hush": {
        "stop talking", "be quiet", "quiet", "quiet please", "silence", "shush", "shh", "hush",
        "shut up", "enough", "that's enough", "thats enough", "that is enough", "wait",
        "wait a moment", "wait a second", "wait a minute", "hold on", "one moment",
        "just a moment", "one second", "just a second",
        "callate", "silencio", "deja de hablar", "espera", "esperate", "un momento",
        "un segundo", "momento", "ya", "suficiente", "es suficiente", "con eso basta",
        "espera un momento", "espera un segundo",
    },
    "repeat": {
        "repeat", "repeat it", "repeat that", "repeat please", "please repeat", "say that again",
        "say it again", "come again", "again", "one more time", "what did you say",
        "what was that", "pardon", "pardon me", "sorry what", "can you repeat that",
        "could you repeat that", "can you say that again", "could you say that again",
        "repeat the answer", "repeat your answer",
        "repite", "repitelo", "repite eso", "repitemelo", "otra vez", "de nuevo", "que dijiste",
        "como dijiste", "mande", "perdon", "puedes repetir", "puedes repetirlo",
        "me lo repites", "dilo otra vez", "dilo de nuevo", "repite la respuesta",
        "puedes repetir eso", "podrias repetirlo",
    },
}
# Recognition sometimes writes a Spanish verb and its pronoun as two words ("repite lo" for
# "repítelo", "cancela lo", "haz lo"): a command also matches with its spaces removed.
_SQUEEZED_COMMANDS = {name: {phrase.replace(" ", "") for phrase in phrases}
                      for name, phrases in _COMMANDS.items()}
# Words around a command that change nothing: "Tlamatini, stop, please." is "stop".
_COMMAND_FILLERS = {"please", "tlamatini", "hey", "ok", "okay", "now", "oye", "okey", "ahora",
                    "porfa", "porfavor"}
_COMMAND_FILLER_PAIRS = {"por favor"}


def _strip_fillers(words):
    words = list(words)
    changed = True
    while changed and len(words) > 1:
        changed = False
        for pair_at in (0, len(words) - 2):
            if len(words) > 2 and " ".join(words[pair_at:pair_at + 2]) in _COMMAND_FILLER_PAIRS:
                del words[pair_at:pair_at + 2]
                changed = True
                break
        if changed:
            continue
        if words[0] in _COMMAND_FILLERS:
            words.pop(0)
            changed = True
        elif len(words) > 1 and words[-1] in _COMMAND_FILLERS:
            words.pop()
            changed = True
    return words


def spoken_command(text, language=None):
    """'goodbye', 'stop', 'hush' or 'repeat' when the WHOLE utterance is that command,
    else None. "Stop the music in the next song" is a message, not a command."""
    if is_goodbye(text, language):
        return "goodbye"
    words = _strip_fillers(normalize(text))
    joined, squeezed = " ".join(words), "".join(words)
    for name in ("stop", "hush", "repeat"):
        if joined in _COMMANDS[name] or squeezed in _SQUEEZED_COMMANDS[name]:
            return name
    return None


# Her question "May I run ...?" (Ask Execs by voice): a short answer that is clearly yes or
# clearly no. Anything else is unclear and she asks again; when both are heard, it is unclear.
_YES = {
    "yes", "yeah", "yep", "yup", "sure", "ok", "okay", "alright", "proceed", "go ahead", "go",
    "do it", "run it", "allow it", "allow", "approve", "approved", "affirmative", "of course",
    "please do", "go for it", "yes please", "yes go ahead", "yes do it", "yes proceed",
    "sure go ahead", "okay go ahead", "yes run it", "yes you may", "you may",
    "si", "claro", "adelante", "procede", "hazlo", "dale", "okey", "orale", "andale",
    "esta bien", "si hazlo", "si adelante", "si procede", "si claro", "por supuesto",
    "si por favor", "correcto", "autorizo", "permitelo", "si dale", "si puedes", "puedes",
    "ejecutalo", "si ejecutalo",
}
_NO = {
    "no", "nope", "nah", "no thanks", "no thank you", "don't", "dont", "do not", "don't do it",
    "dont do it", "do not do it", "deny", "denied", "deny it", "cancel", "cancel it", "stop",
    "never", "negative", "no way", "absolutely not", "not now", "no no", "don't run it",
    "no lo hagas", "no gracias", "niega", "niegalo", "cancela", "cancelalo", "detente", "nunca",
    "de ninguna manera", "para", "alto", "ni hablar", "no lo ejecutes", "no no no",
}
_YES_START = {"yes", "yeah", "yep", "sure", "si", "claro", "okay", "ok"}
_NO_WORDS = {"no", "not", "don't", "dont", "never", "deny", "cancel", "stop", "nope", "nunca",
             "cancela", "niega", "detente"}
_SQUEEZED_YES = {phrase.replace(" ", "") for phrase in _YES}     # "haz lo" is "hazlo" (see above)
_SQUEEZED_NO = {phrase.replace(" ", "") for phrase in _NO}


def yes_no(text):
    """'yes', 'no' or None (unclear) for a short spoken answer to her question."""
    words = _strip_fillers(normalize(text))
    joined, squeezed = " ".join(words), "".join(words)
    if joined in _YES or squeezed in _SQUEEZED_YES:
        return "yes"
    if joined in _NO or squeezed in _SQUEEZED_NO:
        return "no"
    if not words or len(words) > 6:
        return None
    negative = any(word in _NO_WORDS for word in words)
    if words[0] in _YES_START and not negative:
        return "yes"
    if words[0] in ("no", "nope", "nah") and not any(word in _YES_START for word in words[1:]):
        return "no"
    return None
