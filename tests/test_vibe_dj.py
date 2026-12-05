"""
Tests for the Vibe DJ pipeline. Gemini is replaced by a FakeClient, so these
run offline, need no API key, and are deterministic.
"""

import json

from src.recommender import load_songs
from src.vibe_dj import (
    VibeDJ, check_request, fallback_parse, grounded, validate_profile, confidence_score,
)

SONGS = load_songs("data/songs.csv")
GENRES = sorted({s["genre"] for s in SONGS})
MOODS = sorted({s["mood"] for s in SONGS})


class _Resp:
    def __init__(self, text):
        self.text = text


class FakeClient:
    """Mimics client.models.generate_content; returns queued responses in order."""

    def __init__(self, *responses, fail=False):
        self.responses = list(responses)
        self.fail = fail
        self.models = self
        self.calls = 0

    def generate_content(self, model, contents, config=None):
        self.calls += 1
        if self.fail:
            raise RuntimeError("simulated API outage")
        return _Resp(self.responses.pop(0))


# --- input guardrails -------------------------------------------------------

def test_empty_request_rejected():
    assert check_request("   ") is not None
    assert VibeDJ(SONGS).ask("").ok is False


def test_too_long_request_rejected():
    assert VibeDJ(SONGS).ask("a" * 301).ok is False


# --- profile validation -----------------------------------------------------

def test_validate_clamps_numbers_and_drops_unknown_genre():
    profile, warnings = validate_profile(
        {"genre": "k-pop", "mood": "happy", "energy": 1.7, "valence": -0.2}, GENRES, MOODS)
    assert profile == {"genre": "", "mood": "happy", "energy": 1.0, "valence": 0.0}
    assert len(warnings) == 3


def test_validate_handles_garbage_values():
    profile, warnings = validate_profile({"mood": "spooky", "energy": "loud"}, GENRES, MOODS)
    assert profile["mood"] == "chill"
    assert 0.0 <= profile["energy"] <= 1.0
    assert warnings


# --- fallback parser --------------------------------------------------------

def test_fallback_detects_workout_as_intense():
    p = fallback_parse("something for the gym", GENRES, MOODS)
    assert p["mood"] == "intense" and p["energy"] >= 0.8


def test_fallback_prefers_longest_genre():
    assert fallback_parse("some indie pop please", GENRES, MOODS)["genre"] == "indie pop"


# --- full pipeline with mocked Gemini ----------------------------------------

def test_pipeline_uses_gemini_profile_and_grounded_explanation():
    parse = json.dumps({"is_music_request": True, "genre": "lofi", "mood": "chill",
                        "energy": 0.35, "valence": 0.6})
    explanation = "Library Rain and Midnight Coding are calm lofi tracks, perfect for studying."
    dj = VibeDJ(SONGS, client=FakeClient(parse, explanation))
    result = dj.ask("calm beats for late night studying")
    assert result.ok
    assert result.used_ai == {"parse": True, "explain": True}
    assert result.recommendations[0][0]["genre"] == "lofi"
    assert result.explanation == explanation


def test_off_topic_request_rejected():
    parse = json.dumps({"is_music_request": False, "genre": "", "mood": "chill",
                        "energy": 0.5, "valence": 0.5})
    result = VibeDJ(SONGS, client=FakeClient(parse)).ask("what is the capital of France?")
    assert result.ok is False


def test_hallucinated_explanation_replaced_by_template():
    parse = json.dumps({"is_music_request": True, "genre": "rock", "mood": "intense",
                        "energy": 0.9, "valence": 0.4})
    made_up = "You'll love Bohemian Rhapsody and Thunderstruck!"  # not in the catalog
    result = VibeDJ(SONGS, client=FakeClient(parse, made_up)).ask("loud rock")
    assert result.used_ai["explain"] is False
    assert "Storm Runner" in result.explanation


def test_api_outage_falls_back_but_still_answers():
    result = VibeDJ(SONGS, client=FakeClient(fail=True)).ask("upbeat pop for a road trip")
    assert result.ok
    assert result.used_ai == {"parse": False, "explain": False}
    assert result.profile["genre"] == "pop"
    assert len(result.recommendations) == 5


def test_bad_json_from_model_falls_back():
    result = VibeDJ(SONGS, client=FakeClient("not json at all", "x")).ask("chill jazz")
    assert result.ok and result.used_ai["parse"] is False


def test_grounding_rejects_unretrieved_catalog_song():
    recs = [(SONGS[0], 5.0, "")]  # Sunrise City only
    assert grounded("Sunrise City is great", recs, SONGS)
    assert not grounded("Sunrise City and Gym Hero are great", recs, SONGS)


def test_confidence_is_fraction_of_max():
    assert confidence_score([(SONGS[0], 6.0, "")]) == 1.0
    assert confidence_score([]) == 0.0
