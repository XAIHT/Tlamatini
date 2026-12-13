# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Per-turn input metadata. Never add it to stored messages or search queries."""

from .voice_speakable import EDITION_LANGUAGE


def voice_input(frame):
    """Mic and Talk set voice_input. Older Talk clients only sent voice_mode."""
    return frame.get("voice_input", frame.get("voice_mode")) is True


def model_note(origins, language=EDITION_LANGUAGE, *, initial=False):
    """Render only known labels, never user-supplied text, into the answer prompt."""
    if not origins:
        return ""
    spanish = language == "es"
    voice = "voz (transcripción)" if spanish else "voice (speech-to-text)"
    text = "texto" if spanish else "text"
    if len(origins) == 1:
        label = "Origen del mensaje actual" if spanish else "Current message source"
        source = voice if origins[0] is True else text
    else:
        label = ("Origen de los mensajes actuales en orden" if spanish
                 else "Sources of the current messages in order")
        source = ", ".join(f"{i}. {voice if spoken is True else text}"
                           for i, spoken in enumerate(origins, 1))
    guidance = ("Menciona el origen solo si te lo preguntan." if spanish
                else "Mention the source only if asked.")
    if initial:
        # A later correction can arrive through another input channel mid-run.
        label = "Origen de la solicitud inicial" if spanish else "Initial request source"
        guidance = (("Usa el origen indicado en cada mensaje posterior." if spanish
                     else "Use each later message's own source label.") + " " + guidance)
    return f"\n\n{label}: {source}. {guidance}"


def answer_history(history, origins):
    """For chains with a messages placeholder, annotate a private answer-only copy."""
    if not origins:
        return history
    from langchain_core.messages import SystemMessage
    return [*(history or []), SystemMessage(content=model_note(origins).strip())]
