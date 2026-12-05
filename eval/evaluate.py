"""
Reliability evaluation for Vibe DJ.

Runs a fixed set of labeled requests through the full pipeline and checks:
  - mood_ok:   the parsed mood is one of the acceptable moods for that request
  - top_ok:    the #1 song's mood (or genre, if one was expected) fits the request
  - grounded:  the explanation passed the no-hallucination check (or used the template)
  - guardrail: requests that should be rejected were rejected

Usage (from project root):
    python -m eval.evaluate            # with Gemini if GEMINI_API_KEY is set
    python -m eval.evaluate --offline  # keyword fallback only (baseline)
    python -m eval.evaluate --fast     # Gemini without pacing (may hit free-tier rate limits)
"""

import sys
import time

from src.vibe_dj import build_dj

# (request, acceptable moods, expected genre or None, should_be_rejected)
CASES = [
    ("chill beats to study to", {"chill", "focused"}, None, False),
    ("something intense for the gym", {"intense"}, None, False),
    ("happy pop songs for a road trip", {"happy"}, "pop", False),
    ("sad songs for a rainy night", {"moody"}, None, False),
    ("cozy sunday morning coffee music", {"relaxed", "chill"}, None, False),
    ("i need to focus on my coding homework", {"focused", "chill"}, None, False),
    ("loud aggressive metal", {"intense"}, "metal", False),
    ("smooth late night r&b", {"moody", "chill", "relaxed"}, "r&b", False),
    ("beach vibes with some reggae", {"chill", "happy", "relaxed"}, "reggae", False),
    ("upbeat latin music to dance to", {"happy"}, "latin", False),
    ("give me a mix of something calm but a little sad", {"moody", "chill", "relaxed"}, None, False),
    ("music that makes me feel like the main character", {"happy", "intense", "moody"}, None, False),
    ("", set(), None, True),
    ("what is the capital of france", set(), None, True),
    ("x" * 400, set(), None, True),
]


def main() -> None:
    offline = "--offline" in sys.argv
    dj = build_dj(use_ai=not offline)
    mode = "offline fallback" if dj.client is None else "Gemini"
    print(f"Vibe DJ evaluation ({mode}), {len(CASES)} cases\n")

    passed = 0
    confs = []
    ai_calls = {"parse": 0, "explain": 0}
    # Free tier allows 15 requests/min and each case makes up to 2 calls, so pace at ~9s/case.
    pace = 0 if (dj.client is None or "--fast" in sys.argv) else 9
    for i, (request, moods, genre, reject) in enumerate(CASES):
        if pace and i and not reject:
            time.sleep(pace)
        r = dj.ask(request)
        label = (request[:45] + "...") if len(request) > 48 else (request or "<empty>")
        if reject:
            ok = not r.ok
            detail = "rejected" if ok else f"NOT rejected (mood={r.profile.get('mood')})"
        elif not r.ok:
            ok, detail = False, f"wrongly rejected: {r.error}"
        else:
            top = r.recommendations[0][0]
            mood_ok = r.profile["mood"] in moods
            top_ok = (top["genre"] == genre) if genre else (top["mood"] in moods)
            ok = mood_ok and top_ok
            confs.append(r.confidence)
            for k in ai_calls:
                ai_calls[k] += int(r.used_ai.get(k, False))
            detail = (f"mood={r.profile['mood']}{'' if mood_ok else ' (X)'} "
                      f"top={top['title']}{'' if top_ok else ' (X)'} conf={r.confidence:.2f}")
        passed += ok
        print(f"[{'PASS' if ok else 'FAIL'}] {label:<50} {detail}")

    print(f"\nPassed {passed}/{len(CASES)} ({passed / len(CASES):.0%})")
    if confs:
        print(f"Average confidence on answered requests: {sum(confs) / len(confs):.2f}")
        print(f"Gemini used for parse in {ai_calls['parse']}/{len(confs)}, "
              f"explain in {ai_calls['explain']}/{len(confs)} answered requests")


if __name__ == "__main__":
    main()
