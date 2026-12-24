# ClaimCost API image.
FROM python:3.11-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# requirements first, so a code change does not rebuild the dependency layer
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY src ./src
COPY config.toml ./
COPY reports ./reports

FROM base AS test

COPY tests ./tests
COPY pytest.ini ./

CMD ["python", "-m", "pytest", "-v"]

FROM base AS runtime

# a non-root user, created after the install so pip does not need root at runtime
RUN useradd --create-home --uid 10001 appuser \
    && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000
CMD ["uvicorn", "src.api:app", "--host", "0.0.0.0", "--port", "8000"]
