"""
Interactive command-line Vibe DJ.

Run from the project root:
    python -m src.vibe_cli                      # interactive
    python -m src.vibe_cli "songs for a run"    # one request
    python -m src.vibe_cli --offline "..."      # no Gemini, keyword fallback only
"""

import sys

from src.vibe_dj import build_dj, DJResult


def show(result: DJResult) -> None:
    print()
    if not result.ok:
        print(f"Sorry: {result.error}")
        return
    p = result.profile
    ai = ", ".join(f"{k}={'Gemini' if v else 'fallback'}" for k, v in result.used_ai.items())
    print(f"Understood as: genre={p['genre'] or '(any)'}, mood={p['mood']}, "
          f"energy={p['energy']}, valence={p['valence']}   [{ai}]")
    print(f"Confidence: {result.confidence:.0%}")
    for w in result.warnings:
        print(f"  ! {w}")
    print("\nTop picks:")
    for i, (song, score, why) in enumerate(result.recommendations, 1):
        print(f"  {i}. {song['title']} - {song['artist']} ({song['genre']}, {song['mood']})  score {score:.2f}")
        print(f"     because: {why}")
    print("\nDJ says:")
    print(result.explanation)
    print()


def main() -> None:
    args = sys.argv[1:]
    offline = "--offline" in args
    args = [a for a in args if a != "--offline"]
    dj = build_dj(use_ai=not offline)
    print("Vibe DJ" + (" (offline mode)" if dj.client is None else " (Gemini on)"))

    if args:
        show(dj.ask(" ".join(args)))
        return

    print("Describe what you want to hear. Type 'quit' to exit.")
    while True:
        try:
            request = input("\nyou> ")
        except (EOFError, KeyboardInterrupt):
            break
        if request.strip().lower() in {"quit", "exit", "q"}:
            break
        show(dj.ask(request))


if __name__ == "__main__":
    main()
