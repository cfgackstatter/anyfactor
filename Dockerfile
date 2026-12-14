FROM python:3.14-slim

WORKDIR /app

COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/anyfactor ./anyfactor

ENV PYTHONUNBUFFERED=1 \
    PORT=5000 \
    FLASK_HOST=0.0.0.0

EXPOSE 5000

# One worker so the in-memory SEC cache and rate limiter stay consistent.
# Threads cover concurrent extract requests.
CMD ["sh", "-c", "gunicorn --bind 0.0.0.0:${PORT} --workers 1 --threads 8 --timeout 180 anyfactor.wsgi:app"]
