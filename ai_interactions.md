# AI Interactions Log

> **Stretch features only.** Only fill in the sections that apply to stretch features you attempted. If you did not attempt a stretch feature, leave its section blank or delete it. This file is not required for the core project.

---

## Agentic Workflow (SF8)

> Document your experience using an AI agent (e.g., Cursor Agent, Claude, Copilot) to make multi-step changes autonomously.

**What task did you give the agent?**

I gave Claude (working as an agent with access to my repo folder) the job of extending my Module 3 music recommender into the Final Project's applied AI system: a natural-language "Vibe DJ" that uses Gemini to parse requests and explain picks, with guardrails, fallbacks, tests, an evaluation script, and updated documentation.

**Prompts used:**

- "i need you to do almost all of the work here" (after sharing my README, model card, requirements, and Gemini test script)
- "ask again for the repo access" (to give the agent access to the project folder)
- "check through the code and everything before i submit is there any mistakes errors, places where i need to fill things in"

**What did the agent generate or change?**

- Found that my local clone was out of date (it had the empty starter code), confirmed the only local changes were line endings, and pulled my finished Module 3 work from GitHub
- Created `src/vibe_dj.py` (pipeline: input guardrails → Gemini parse → validation → VibeMatch retrieval → grounded Gemini explanation, with fallbacks, a confidence score, and logging)
- Created `src/vibe_cli.py` (interactive CLI), `eval/evaluate.py` (15-case reliability evaluation), `tests/test_vibe_dj.py` (13 tests with a fake Gemini client), and `pytest.ini`
- Implemented the stubbed `Recommender.recommend` and `explain_recommendation` methods so the starter tests pass for real, not by accident
- Added `google-genai` and `python-dotenv` to `requirements.txt`, and `.env` and `logs/` to `.gitignore`
- Rewrote `README.md` and added sections 10–14 to `model_card.md`
- Ran `pytest` (15 passed) and the offline evaluation (14/15)

**What did you verify or fix manually?**

- The agent was blocked from writing `.env`, so I created it myself with a new API key and ran the live Gemini evaluation and CLI on my own machine. That run hit the free-tier rate limit, which led to adding pacing to the evaluation script.
- My first push went to the new repo from the wrong local copy (my old Week 6 folder), so the final repo briefly had only old code. I pushed again from the correct folder and pointed the old folder back at its original repo.
- The agent's first keyword fallback accepted any text as a music request, so "what is the capital of france" would have gotten song picks. This was revised to require a genre, mood, or music word.
- The repo's `.gitignore` did not exclude `.env`, which would have pushed my API key to GitHub. This was caught before the first live run.
- A final review pass caught a bug: setting `GEMINI_MODEL` in `.env` was ignored because the model name was read before `.env` loaded.
