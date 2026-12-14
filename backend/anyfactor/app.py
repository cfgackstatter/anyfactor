"""HTTP API."""

from __future__ import annotations

import json
import logging
import re
import secrets

from flask import Flask, Request, Response, jsonify, request
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

from anyfactor.config import get_settings
from anyfactor.edgar import warm_ticker_cache
from anyfactor.models import ExtractRequest
from anyfactor.pipeline import run_extraction

logger = logging.getLogger(__name__)

_PLACEHOLDERS = {"", "change-me-to-a-long-random-string", "your_api_key_here"}
_TICKER_RE = re.compile(r"^[A-Z0-9.-]{1,10}$")


def create_app() -> Flask:
    settings = get_settings()
    app = Flask(__name__)
    CORS(
        app,
        origins=settings.frontend_origins,
        methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "X-API-Key"],
    )
    limiter = Limiter(
        get_remote_address,
        app=app,
        default_limits=[settings.default_rate_limit],
        storage_uri="memory://",
    )

    @app.get("/health")
    @limiter.exempt
    def health():
        llm = settings.llm
        return jsonify({
            "status": "healthy",
            "llm_provider": llm.provider,
            "llm_model": llm.model,
            "llm_configured": bool(llm.base_url and llm.model and (llm.api_key or llm.provider == "ollama")),
        })

    @app.post("/api/extract")
    @limiter.limit(settings.extract_rate_limit)
    def extract_endpoint():
        if err := _require_api_key(request):
            return err
        payload, err = _parse_extract_request(request.get_json(silent=True))
        if err:
            return err

        def generate():
            for message in run_extraction(payload):
                yield json.dumps(message) + "\n"

        return Response(generate(), mimetype="application/x-ndjson")

    return app


def _require_api_key(req: Request):
    expected = get_settings().extract_api_key
    if expected in _PLACEHOLDERS:
        return jsonify({"error": "Server misconfigured: set EXTRACT_API_KEY"}), 503
    provided = req.headers.get("X-API-Key", "")
    if (
        not provided
        or len(provided) != len(expected)
        or not secrets.compare_digest(provided, expected)
    ):
        return jsonify({"error": "Unauthorized"}), 401
    return None


def _parse_extract_request(data):
    settings = get_settings()
    if not isinstance(data, dict):
        return None, (jsonify({"error": "JSON body required"}), 400)

    feature = data.get("feature", "")
    if not isinstance(feature, str) or not feature.strip():
        return None, (jsonify({"error": "feature is required"}), 400)
    feature = feature.strip()
    if len(feature) > settings.max_feature_len:
        return None, (
            jsonify({"error": f"feature must be <= {settings.max_feature_len} characters"}),
            400,
        )

    tickers = data.get("tickers", [])
    if not isinstance(tickers, list) or not tickers:
        return None, (jsonify({"error": "tickers are required"}), 400)
    if len(tickers) > settings.max_tickers:
        return None, (jsonify({"error": f"at most {settings.max_tickers} tickers allowed"}), 400)

    normalized: list[str] = []
    for raw in tickers:
        if not isinstance(raw, str) or not raw.strip():
            return None, (jsonify({"error": "each ticker must be a non-empty string"}), 400)
        ticker = raw.strip().upper()
        if not _TICKER_RE.fullmatch(ticker):
            return None, (jsonify({"error": f"invalid ticker: {raw}"}), 400)
        if ticker not in normalized:
            normalized.append(ticker)

    try:
        limit = int(data.get("limit", 5))
    except (TypeError, ValueError):
        return None, (jsonify({"error": "limit must be an integer"}), 400)
    if not 1 <= limit <= settings.max_filings:
        return None, (
            jsonify({"error": f"limit must be between 1 and {settings.max_filings}"}),
            400,
        )
    return ExtractRequest(tickers=normalized, feature=feature, limit=limit), None


app = create_app()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    settings = get_settings()
    logger.info(
        "LLM provider=%s model=%s",
        settings.llm.provider,
        settings.llm.model,
    )
    warm_ticker_cache()
    app.run(debug=settings.flask_debug, host=settings.flask_host, port=settings.flask_port)
