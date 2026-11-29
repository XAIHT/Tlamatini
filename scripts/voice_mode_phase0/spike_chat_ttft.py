# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Voice Mode Phase 0 - chat spike: how soon the chat model's first spoken sentence exists.

Sends a lean voice-style system prompt and a short question to Ollama
(/api/chat, streaming) and measures, per request:
  time to first token, time to first thinking token, time until the first
  complete sentence of the answer exists (what the voice can start speaking),
  total time, prompt and answer token counts, and how much thinking happened.
Thinking modes compared: the model's default, think=false and think='low'.

No personal data is sent: the prompt says 'the user', never a name.
About 10 short requests in total (Angela approved ~10 on 2026-11-27).

Usage:  python spike_chat_ttft.py [--model deepseek-v4.1-flash:cloud]
Writes: <repo>/Temp/voice_mode_phase0/results/chat_ttft.json
"""

import argparse
import json
import pathlib
import re
import statistics
import time
import urllib.error
import urllib.request

REPO = pathlib.Path(__file__).resolve().parents[2]
RESULTS = REPO / "Temp" / "voice_mode_phase0" / "results"
OLLAMA = "http://127.0.0.1:11434"

SYSTEM = (
    "You are Tlamatini, a helpful assistant who is talking with the user through a speaker. "
    "VOICE MODE IS ON. Speak in the first person, warmly. Answer in one to three short sentences "
    "(about 45 words) unless the user asks for detail. Never read code, tables, file paths, links, "
    "JSON or logs aloud. Write plain sentences: no Markdown, no bullet symbols, no emojis, no headings. "
    "Say numbers, dates and units the way a person says them. The user's words come from speech "
    "recognition and may contain mistakes; if something is unclear, ask one short question first. "
    "Reply in the language the user is speaking."
)
QUESTIONS = [
    "Is it better to back up my files to an external disk or to the cloud?",
    "Explain in two sentences what a context window is.",
    "¿Qué nombre le pondrías a un gato que duerme sobre el teclado?",
]
MODES = [("default", None), ("think_false", False), ("think_low", "low")]
SENTENCE_END = re.compile(r"[.!?…](\s|$)")


def chat(model, question, think):
    body = {"model": model, "stream": True, "keep_alive": "10m",
            "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": question}]}
    if think is not None:
        body["think"] = think
    req = urllib.request.Request(f"{OLLAMA}/api/chat", data=json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json"}, method="POST")
    t0 = time.perf_counter()
    first_token = first_thinking = first_sentence = None
    content, thinking, final = "", "", {}
    with urllib.request.urlopen(req, timeout=300) as resp:
        for raw_line in resp:
            line = raw_line.decode("utf-8", errors="replace").strip()
            if not line:
                continue
            obj = json.loads(line)
            if obj.get("error"):
                raise RuntimeError(obj["error"])
            msg = obj.get("message") or {}
            now = time.perf_counter() - t0
            if msg.get("thinking"):
                thinking += msg["thinking"]
                first_thinking = first_thinking if first_thinking is not None else now
            if msg.get("content"):
                content += msg["content"]
                first_token = first_token if first_token is not None else now
                if first_sentence is None and len(content.strip()) >= 25 and SENTENCE_END.search(content.strip()[20:]):
                    first_sentence = now
            if obj.get("done"):
                final = obj
                break
    total = time.perf_counter() - t0
    return {"first_token_s": round(first_token, 3) if first_token is not None else None,
            "first_thinking_s": round(first_thinking, 3) if first_thinking is not None else None,
            "first_sentence_s": round(first_sentence if first_sentence is not None else total, 3),
            "total_s": round(total, 3), "prompt_tokens": final.get("prompt_eval_count"),
            "answer_tokens": final.get("eval_count"), "thinking_chars": len(thinking),
            "answer": content.strip()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="deepseek-v4.1-flash:cloud")
    args = parser.parse_args()
    report = {"model": args.model, "system_prompt_chars": len(SYSTEM), "rows": []}
    print(f"warm-up request to {args.model} ...", flush=True)
    try:
        report["warmup"] = chat(args.model, "Say hello in five words.", None)
    except (urllib.error.URLError, RuntimeError) as exc:
        report["error"] = f"{type(exc).__name__}: {exc}"
        print("FAILED:", report["error"], flush=True)
    else:
        print("warm-up:", {k: v for k, v in report["warmup"].items() if k != "answer"}, flush=True)
        for mode, think in MODES:
            for question in QUESTIONS:
                try:
                    row = chat(args.model, question, think)
                except (urllib.error.URLError, RuntimeError) as exc:
                    row = {"error": f"{type(exc).__name__}: {exc}"[:300]}
                row.update({"mode": mode, "question": question})
                report["rows"].append(row)
                shown = {k: v for k, v in row.items() if k not in ("answer", "question")}
                print(f"{mode:12} {shown}", flush=True)
                if row.get("answer"):
                    print(f"{'':12} -> {row['answer'][:160]}", flush=True)
        report["by_mode"] = {}
        for mode, _ in MODES:
            ok = [r for r in report["rows"] if r["mode"] == mode and "error" not in r]
            if ok:
                report["by_mode"][mode] = {
                    "first_sentence_median_s": round(statistics.median(r["first_sentence_s"] for r in ok), 3),
                    "first_token_median_s": round(statistics.median(r["first_token_s"] or r["total_s"] for r in ok), 3),
                    "thinking_chars_median": statistics.median(r["thinking_chars"] for r in ok),
                    "n": len(ok)}
            else:
                report["by_mode"][mode] = {"error": "no successful request"}
        print("by mode:", report["by_mode"], flush=True)
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "chat_ttft.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"Results written to {RESULTS / 'chat_ttft.json'}", flush=True)


if __name__ == "__main__":
    main()
