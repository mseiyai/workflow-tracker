FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt

RUN groupadd --gid 10001 appuser && \
    useradd --uid 10001 --gid appuser --no-create-home appuser

COPY backend/ backend/
COPY migrations/ migrations/
COPY data/ data/
COPY alembic.ini .
COPY --chmod=755 docker/api-entrypoint.sh /usr/local/bin/api-entrypoint

USER appuser
EXPOSE 8001
ENTRYPOINT ["/usr/local/bin/api-entrypoint"]
CMD ["fastapi", "run", "backend/app.py", "--host", "0.0.0.0", "--port", "8001"]
