# Not built on the author's computer (no Docker there). GitHub Actions builds it after a push.
FROM node:24-slim AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 \
    CHECKED_MODEL_CACHE=/app/state/models \
    CHECKED_INDEX_DIR=/app/state/index \
    CHECKED_DATABASE_URL=sqlite:////app/state/checked.db \
    CHECKED_OLLAMA_URL=http://host.docker.internal:11434
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY checked_answers/ checked_answers/
COPY data/passages.jsonl data/sources.json data/
COPY evaluation/results/ evaluation/results/
COPY --from=web /web/dist web/dist
RUN useradd --create-home app && mkdir -p state && chown app state
USER app
EXPOSE 8000
CMD ["python", "-m", "checked_answers", "--host", "0.0.0.0"]
