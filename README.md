# 🎧 Vibe DJ: Natural-Language Music Recommender

Vibe DJ lets you ask for music the way you'd ask a friend, like *"chill beats to study to"* or *"something intense for the gym,"* and get ranked song picks with an explanation. Gemini handles the language. A transparent, rule-based scorer handles the actual recommending, and guardrails check everything the AI says.

## Original Project (Modules 1–3)

This project extends my **Music Recommender Simulation** (CodePath AI110, Module 3). That version, **VibeMatch 1.0**, scored each song in a 20-song catalog out of 6.0 against a hand-written taste profile (genre 2.0, mood 1.5, energy 1.5, valence 1.0, with half credit for related genres and moods). It then returned the top 5 with a "Because" list showing where every point came from. Its weakness was that a user had to type an exact dictionary like `{"genre": "lofi", "mood": "chill", "energy": 0.35, "valence": 0.6}`, which no real person would do.

## What Vibe DJ Adds

The final project wraps the original scorer in a **retrieval-augmented generation (RAG)** pipeline:

1. **Parse:** Gemini turns a free-text request into a taste profile, constrained to the genres and moods that actually exist in the catalog.
2. **Validate:** Guardrails force the AI output into a safe profile. Unknown genres are dropped, unknown moods are replaced, and numbers are clamped to 0–1.
3. **Retrieve:** The original VibeMatch scorer ranks every song. **The AI never chooses songs itself**, so every pick is explainable and reproducible.
4. **Explain:** Gemini writes a short DJ-style explanation using *only* the retrieved songs. A grounding check rejects any explanation that names a song outside the retrieved list.

If Gemini is unavailable (no key, network error, malformed JSON), every AI step falls back to a deterministic keyword parser or template explanation, so the system always answers.

## Architecture

The diagram source is in [`diagrams/architecture.mmd`](diagrams/architecture.mmd). A request passes through an input guardrail, then Gemini (or the keyword fallback) parses it into a profile. That profile is validated against the catalog, the VibeMatch scorer retrieves the top 5 songs, and Gemini explains them under a grounding check. Every step is logged. Humans check results by reading the picks and their confidence score, and testing happens through `pytest` (mocked Gemini) and the labeled evaluation script.

```mermaid
flowchart LR
    U[User request] --> G0{Input guardrail<br/>empty / too long?}
    G0 -- reject --> R0[Friendly error]
    G0 -- ok --> P[Parse<br/>Gemini JSON<br/>or keyword fallback]
    P --> T{Music request?}
    T -- no --> R0
    T -- yes --> V[Validate profile<br/>against catalog]
    S[(data/songs.csv)] --> RET
    V --> RET[Retrieve<br/>VibeMatch scorer<br/>top 5 + reasons]
    RET --> E[Explain<br/>Gemini, grounded<br/>on retrieved songs]
    E --> GC{Grounding check<br/>no invented songs?}
    GC -- pass --> OUT[Picks + confidence + explanation]
    GC -- fail --> TPL[Template explanation] --> OUT
    P -. every step .-> LOG[(logs/vibe_dj.log)]
    OUT --> H[Human review:<br/>user reads picks and confidence]
    subgraph Testing
        PT[pytest: 15 tests<br/>mocked Gemini]
        EV[eval/evaluate.py<br/>15 labeled requests]
    end
    PT -. checks .-> V
    PT -. checks .-> GC
    EV -. measures .-> OUT
```

| File | Role |
|---|---|
| `diagrams/architecture.mmd` | Architecture diagram (Mermaid source) |
| `assets/` | Saved test, evaluation and sample-run outputs |
| `src/recommender.py` | Original VibeMatch scorer (`load_songs`, `score_song`, `recommend_songs`, `Recommender` class) |
| `src/vibe_dj.py` | Vibe DJ pipeline: guardrails, Gemini parse/explain, fallbacks, grounding check, confidence, logging |
| `src/vibe_cli.py` | Interactive command-line app |
| `src/main.py` | Original Module 3 runner (three fixed profiles) |
| `eval/evaluate.py` | Reliability evaluation over 15 labeled requests |
| `tests/` | Unit tests; Gemini is mocked so they run offline |
| `data/songs.csv` | 20-song catalog, 17 genres, 6 moods |

## Setup

1. Clone and create a virtual environment:

   ```bash
   git clone https://github.com/kcaretti2005/applied-ai-system-final.git
   cd applied-ai-system-final
   python -m venv .venv
   .venv\Scripts\activate        # Windows
   source .venv/bin/activate     # Mac/Linux
   pip install -r requirements.txt
   ```

2. Add a Gemini API key (free at [Google AI Studio](https://aistudio.google.com/apikey)). Create a file named `.env` in the project root:

   ```
   GEMINI_API_KEY=your-key-here
   ```

   `.env` is gitignored. To use a different model, also set `GEMINI_MODEL=...` (the default is `gemini-3.5-flash-lite`). Without a key, the app still runs in offline fallback mode.

## Running It

```bash
python -m src.vibe_cli                              # interactive chat
python -m src.vibe_cli "sad songs for a rainy night"  # one request
python -m src.vibe_cli --offline "gym music"        # force keyword fallback (no AI)
python -m src.main                                  # original Module 3 demo
```

## Sample Interactions

**Abstract request with a Gemini explanation** (in this run Gemini's parse was rate-limited, so the keyword fallback chose the profile. The explanation is Gemini's and passed the grounding check: it names only the retrieved songs):

```
you> music that makes me feel like the main character

Understood as: genre=(any), mood=chill, energy=0.35, valence=0.6   [parse=fallback, explain=Gemini]
Confidence: 67%

Top picks:
  1. Library Rain - Paper Lanterns (lofi, chill)  score 4.00
  2. Midnight Coding - LoRoom (lofi, chill)  score 3.85
  3. Spacewalk Thoughts - Orbit Bloom (ambient, chill)  score 3.84
  4. Island Drift - Kofi Tide (reggae, chill)  score 3.62
  5. Cedar and Smoke - The Pine Choir (folk, relaxed)  score 3.17

DJ says:
Yo, what is up! If you're trying to capture that cinematic, walking-down-the-city-street-with-headphones
kind of energy, I've got a chill little set lined up for you that fits the main character vibe. We are
kicking things off with *Library Rain* and *Midnight Coding* to set that thoughtful, cinematic background
mood. Then, we are keeping the atmosphere rolling into *Spacewalk Thoughts*, *Island Drift*, and *Cedar and
Smoke* to keep your personal movie rolling along smoothly. Hit play and let's get this soundtrack started!
```

**Request with a clear genre and mood** (offline mode):

```
you> upbeat latin music to dance to

Understood as: genre=latin, mood=happy, energy=0.8, valence=0.85   [parse=fallback, explain=fallback]
Confidence: 98%

Top picks:
  1. Fuego Nocturno - Luna Cortez (latin, happy)  score 5.89
     because: genre match (+2.0), mood match (+1.5), energy closeness (+1.43), valence closeness (+0.97)
  2. Sunrise City - Neon Echo (pop, happy)  score 3.96
     because: mood match (+1.5), energy closeness (+1.47), valence closeness (+0.99)
  3. Rooftop Lights - Indigo Parade (indie pop, happy)  score 3.90
  ...
```

**Activity-based request with no genre** (the system infers mood and energy, so the picks span five genres):

```
you> something intense for the gym

Understood as: genre=(any), mood=intense, energy=0.9, valence=0.5   [parse=fallback, explain=fallback]
Confidence: 66%

Top picks:
  1. Storm Runner - Voltline (rock, intense)  score 3.96
  2. Concrete Crown - Verse Theory (hip hop, intense)  score 3.89
  3. Pulse Reactor - Kilowatt Kids (edm, intense)  score 3.73
  4. Iron Tide - Grimhollow (metal, intense)  score 3.70
  5. Gym Hero - Max Pulse (pop, intense)  score 3.69
```

**Off-topic request blocked by a guardrail:**

```
you> what is the capital of france
Sorry: That doesn't look like a music request. Try describing a mood, activity, or genre.
```

## Design Decisions and Trade-offs

- **AI parses and explains; rules decide.** I kept the original scorer as the "retriever" instead of letting Gemini pick songs. That way every recommendation can be traced to exact point values, the system can't recommend songs that don't exist, and results are reproducible. The trade-off is that the AI can't use knowledge the scorer doesn't have.
- **Constrained output.** The parse prompt lists only the catalog's real genres and moods and requests JSON. Validation still double-checks, because models don't always follow instructions.
- **Grounding check over trust.** The explanation is accepted only if it names at least one retrieved song and no catalog song outside the picks. Otherwise it is replaced with the deterministic "Because" template.
- **Graceful degradation.** Every AI call has a fallback, so an API outage lowers quality but never crashes the app.
- **Prompt-injection hygiene.** The user's text is wrapped in `<request>` tags and the prompt says to treat it as data only.
- **Confidence score.** Confidence is the top song's score divided by 6.0. Below 0.6 the app warns that the catalog has no strong match instead of pretending.

## Testing and Reliability

**Unit tests:** `pytest` runs 15 tests. Gemini is replaced by a fake client, so the tests are offline and deterministic. They cover input guardrails, profile validation (clamping, unknown values, garbage types), the keyword fallback, the full pipeline with mocked AI output, off-topic rejection, a **hallucinated explanation being caught and replaced**, a **simulated API outage**, malformed JSON from the model, and the confidence score.

```
15 passed in 1.08s
```

**Evaluation harness:** `python -m eval.evaluate` runs 15 labeled requests: 12 real music requests and 3 that should be rejected. It checks the parsed mood, whether the #1 song fits, and whether the guardrails fired.

| Mode | Passed | Avg. confidence | Notes |
|---|---|---|---|
| Offline keyword fallback | 14/15 (93%) | 0.79 | Failed on *"music that makes me feel like the main character"*: no keyword matched, so it defaulted to chill |
| Gemini (`gemini-3.5-flash-lite`) | **15/15 (100%)** | **0.88** | Fixed the "main character" case (mapped it to happy → Rooftop Lights). Hit the free-tier limit of 15 requests/min partway through: Gemini handled parsing for 10/12 answered requests and explanations for 9/12, and the fallbacks covered the rest with no failed answers. |

**Saved run outputs** (reproducible with the commands at the top of each file):
- [`assets/test_results.txt`](assets/test_results.txt): full `pytest -v` output
- [`assets/eval_gemini.txt`](assets/eval_gemini.txt): evaluation harness with Gemini, including the rate-limit fallbacks
- [`assets/eval_offline.txt`](assets/eval_offline.txt): evaluation harness, offline mode
- [`assets/sample_interaction_gemini.txt`](assets/sample_interaction_gemini.txt): CLI run with a Gemini explanation
- [`assets/sample_interactions_offline.txt`](assets/sample_interactions_offline.txt): four complete CLI runs

**What I learned:** the offline baseline handles literal requests well but can't interpret abstract ones. Gemini closed that gap. A real API outage (rate limiting) happened during the live run, and the system degraded exactly as designed: every request still got an answer. Afterward I added pacing to the evaluation script (about 9 seconds per case) so the full run stays under the free-tier limit. `--fast` turns the pacing off.

## Limitations and Risks

- The catalog is only 20 songs, and most genres have one song, so niche tastes get a sharp drop in quality after the first pick. That bias carries over from Module 3.
- The keyword fallback can't read abstract or mixed requests ("calm but a little sad" picks only one mood).
- The grounding check matches song titles. It would not catch a made-up fact about a real song, such as a wrong artist detail.
- Gemini's parse is non-deterministic, so the same request can occasionally map to a different mood.
- Requests are sent to Google's API, so users shouldn't type anything private.
- The free Gemini tier allows 15 requests per minute. Heavy use silently shifts work to the weaker keyword fallback (the CLI shows `parse=fallback` when this happens).

See `model_card.md` for the full analysis.

## Reflection

The biggest lesson was where to put the AI. Letting Gemini pick songs directly would have been easier to build, but it could recommend songs that don't exist and I'd have no way to explain its choices. Keeping my Module 3 scorer as the decision-maker, with AI only on the language edges and checks on everything it outputs, made the system both more useful and more trustworthy. Writing tests that fake a hallucination and an API outage also showed me that reliability means planning for the AI being wrong, not just hoping it isn't.
