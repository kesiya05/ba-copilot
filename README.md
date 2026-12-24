# AI Business Analyst Copilot

**Turn a meeting into a project spec:** requirements, user stories, action items, risks and open questions.

![BA Copilot showing requirements from a clinic booking meeting](docs/screenshot.png)

*Screenshot taken in demo mode (rule-based, no AI).*

## What it does

| Step | How |
|---|---|
| Audio to text | Whisper, on your own computer |
| Text to spec | Any model through LiteLLM, checked with Pydantic |
| Invented requirements | Flagged if the quoted words are not in the transcript |
| Vague or clashing requirements | Flagged as open questions |
| "What did we decide?" | Search across past meetings (ChromaDB), answered with sources |
| Model comparison | Precision, recall, speed and cost on test meetings |
| Export | Markdown |

```mermaid
flowchart LR
  A[Audio] --> W[Whisper] --> T[Transcript]
  T --> M[LLM via LiteLLM] --> V[Pydantic validation] --> C[Quality checks] --> S[(SQLite)]
  S --> U[Web app]
  S --> R[ChromaDB search] --> Q[Answer with sources]
```

## Run it

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --env-file .env
```

Open http://127.0.0.1:8000 and press **Load example**.

## Use a real model

`MODEL=demo` uses simple rules so the app works without a key. For real AI, edit `.env`:

- Free and local: install [Ollama](https://ollama.com), run `ollama pull llama3.2`, set `MODEL=ollama/llama3.2`
- Hosted: set `MODEL=openai/gpt-5-nano` and `OPENAI_API_KEY`

For audio uploads: `pip install -r requirements-audio.txt`

## Test and compare models

```bash
pip install -r requirements-dev.txt
pytest
python -m evals.run ollama/llama3.2 openai/gpt-5-nano
```

The test meetings in `data/meetings` are made up.

## Docker

```bash
docker build -t ba-copilot .
docker run -p 8000:8000 --env-file .env ba-copilot
```

## Limits

- There is no login. Keep it on your computer, or publish only in demo mode.
- With a hosted model, transcripts are sent to that provider. Do not upload confidential meetings without permission.
- Always read the spec before using it.
