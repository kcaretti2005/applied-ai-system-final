"""
Original Module 3 demo: scores the catalog against three fixed taste profiles.

For the natural-language Vibe DJ, run `python -m src.vibe_cli` instead.
"""

from src.recommender import load_songs, recommend_songs

def main() -> None:
    songs = load_songs("data/songs.csv") 

    profiles = {
        "High-Energy Pop": {"genre": "pop", "mood": "happy", "energy": 0.9, "valence": 0.8},
        "Chill Lofi": {"genre": "lofi", "mood": "chill", "energy": 0.35, "valence": 0.6},
        "Deep Intense Rock": {"genre": "rock", "mood": "intense", "energy": 0.92, "valence": 0.4},
    }

    for name, user_prefs in profiles.items():
        recommendations = recommend_songs(user_prefs, songs, k=5)

        print(f"\n=== {name} ===\n")
        for song, score, explanation in recommendations:
            print(f"{song['title']} - Score: {score:.2f}")
            print(f"Because: {explanation}")
            print()


if __name__ == "__main__":
    main()
