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
PRESETS = {
    "snappy": {"check": 0.6, "cap": 1.6},
    "balanced": {"check": 0.9, "cap": 2.6},
    "patient": {"check": 1.4, "cap": 4.0},
}
LANGUAGES = ("auto", "en", "es")
DEFAULTS = {"preset": "balanced", "language": EDITION_LANGUAGE}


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
    return result


def clean_hint(value):
    """The recognition vocabulary hint (her name, the user's name): short plain text."""
    text = re.sub(r"[\x00-\x1f]", " ", str(value or ""))
    return re.sub(r"\s+", " ", text).strip()[:120]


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
        if any(float(s.get("compression_ratio", 0) or 0) > 2.4 for s in stats):
            return "repetition"
        if all(float(s.get("no_speech_prob", 0) or 0) > 0.6
               and float(s.get("avg_logprob", 0) or 0) < -1.0 for s in stats):
            return "no_speech"
    return None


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
