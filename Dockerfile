FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# data/ (SQLite) и files/ (архивы) монтируются томами из compose.
RUN useradd --create-home --uid 1000 appuser \
    && mkdir -p /app/data /app/files \
    && chown -R appuser:appuser /app

USER appuser

ENV DATA_DIR=/app/data \
    FILES_DIR=/app/files

CMD ["python", "main.py"]
