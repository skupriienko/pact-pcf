FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY pyproject.toml README.md LICENSE LICENSE-COMMERCIAL.md NOTICE ./
COPY src/ ./src/

RUN pip install --no-cache-dir -e . && \
    useradd --create-home --shell /bin/bash appuser

USER appuser

ENTRYPOINT ["wbcsd-pact-v3-pcf-gate"]
CMD ["--help"]
