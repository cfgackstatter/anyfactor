# AnyFactor

AnyFactor extracts a figure from recent SEC 10-K and 10-Q filings. You name a feature in plain language and one or more tickers. For each filing you get a value, the filing date, and a link to the source. Numeric series are charted.

Examples: `revenue`, `book value`, `research and development`, `number of employees`, `AI exposure`.

Standard accounting items are read from SEC XBRL. Everything else is taken from that filing's text. Each filing is read on its own: a figure that appears only in the 10-K is not copied onto a 10-Q.

## Requirements

- Python 3.14
- Node.js 18 or newer
- An API key for one supported chat model, or [Ollama](https://ollama.com) running locally

## Setup

```bash
make install
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
```

Set the same long random string for `EXTRACT_API_KEY` in `backend/.env` and `REACT_APP_EXTRACT_API_KEY` in `frontend/.env`.

Set `SEC_USER_AGENT` in `backend/.env` to your name and email. SEC rejects clients that do not identify themselves.

Choose a model with `LLM_PROVIDER` and that provider's API key. `auto` uses the first key it finds, in the order below. Restart after changing either env file.

| `LLM_PROVIDER` | API key variable |
| --- | --- |
| `gemini` | `GEMINI_API_KEY` |
| `openai` | `OPENAI_API_KEY` |
| `groq` | `GROQ_API_KEY` |
| `openrouter` | `OPENROUTER_API_KEY` |
| `ollama` | none (`qwen3:8b` unless `LLM_MODEL` is set) |
| `custom` | `LLM_API_KEY`, plus `LLM_BASE_URL` and `LLM_MODEL` |

`custom` is any server that implements `POST /v1/chat/completions`. `LLM_MODEL` overrides the default model for a preset.

## Run

```bash
make dev
```

The app is at http://localhost:3000. The API is at http://127.0.0.1:5000. `GET /health` reports the active provider and model.
