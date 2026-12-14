# AnyFactor

Extract numbers and qualitative scores from SEC 10-K and 10-Q filings.

Standard metrics such as revenue, book value, and R&D are read from SEC XBRL. Anything else is pulled from the filing text with a local passage search, then a single LLM call over those excerpts. The model is only asked to read the filing, not the web.

## Run it locally

Requirements: Python 3.14 (the `python3` that ships with current Ubuntu), Node.js 18+. `make install` builds `backend/venv` with that interpreter. If you upgrade Ubuntu and `python3` changes, delete `backend/venv` and run `make install` again.

```bash
make install
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
```

Edit both env files so `EXTRACT_API_KEY` and `REACT_APP_EXTRACT_API_KEY` match. Set a real `SEC_USER_AGENT` (your name and email). SEC blocks generic clients.

Pick a model by setting one API key. With `LLM_PROVIDER=auto`, the first key found wins, in this order: Gemini, OpenAI, Groq, OpenRouter, Perplexity. If none is set, the API expects Ollama at `http://127.0.0.1:11434`.

Google AI Studio:

```bash
LLM_PROVIDER=gemini
GEMINI_API_KEY=...   # https://aistudio.google.com/apikey
```

Any other OpenAI-compatible endpoint (Groq, OpenRouter, a local server, Azure, and so on):

```bash
LLM_PROVIDER=custom
LLM_BASE_URL=https://your-host/v1
LLM_MODEL=your-model
LLM_API_KEY=...
```

Then:

```bash
make dev
```

The UI is at http://localhost:3000 and the API at http://127.0.0.1:5000. `make help` lists the other targets. Point your editor at `backend/venv` if it does not pick that interpreter up on its own.

To run only the API in Docker: `make docker`.

## What the app does

1. You enter a feature and one or more tickers.
2. The API maps the ticker to a CIK and loads recent 10-K and 10-Q filings.
3. Known numeric features are filled from the SEC companyfacts XBRL feed.
4. Other features are extracted from the filing HTML: sections and tables are ranked, then the configured chat model returns JSON.

`/health` reports which provider and model are active. It does not return the API key.

## Layout

```
backend/anyfactor/     Python package (API, SEC, XBRL, LLM)
backend/requirements.txt
frontend/              React UI
Dockerfile             Production image for the API
docker-compose.yml     Local API container
Makefile
```

The backend is one package rather than a pile of scripts at the repo root. Each module is one job: `app` (HTTP), `pipeline` (XBRL then LLM), `edgar` / `xbrl` / `documents` (SEC), `llm` (chat). The chat client speaks the OpenAI `/chat/completions` protocol, so changing models does not require a new SDK.

## Deploy on AWS

The API and the UI are separate. The image only contains the API. Build the React app with the public API URL baked in, then host the static files.

### API (App Runner or Elastic Beanstalk)

The repo root `Dockerfile` is the artifact. It listens on `$PORT` (default 5000) and serves `GET /health`.

App Runner: create a service from this repo (or from an ECR image), set the port to 5000, and health check path to `/health`. Put the same variables as `backend/.env` in the service configuration, and set `FRONTEND_ORIGINS` to the CloudFront URL (for example `https://d111111abcdef8.cloudfront.net`).

Elastic Beanstalk: use the Docker platform and deploy this repository. Set the same environment variables. The in-image process is a single Gunicorn worker with threads, which matches the in-memory SEC cache.

Example image build:

```bash
docker build -t anyfactor-api .
```

### UI (S3 + CloudFront)

```bash
cd frontend
REACT_APP_API_URL=https://your-api.example.com \
REACT_APP_EXTRACT_API_KEY=the-same-secret \
npm run build
```

Upload `frontend/build` to a private S3 bucket and put CloudFront in front of it. `REACT_APP_*` values are compiled into the JavaScript bundle, so the extract key is visible to anyone who can load the site. That is fine for a private research tool. For a public site, put the API behind your own login (Cognito or similar) instead of shipping the key in the bundle.

`FRONTEND_ORIGINS` on the API must include the exact CloudFront origin, including `https://`.
