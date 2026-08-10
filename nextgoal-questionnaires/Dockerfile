FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /service

ARG INSTALL_DEV=false

COPY pyproject.toml README.md ./
COPY app app
COPY api api
COPY db db
COPY jobs jobs
COPY models models
COPY services services
COPY migrations migrations
COPY tests tests
COPY alembic.ini ./

RUN if [ "$INSTALL_DEV" = "true" ]; then \
      pip install --no-cache-dir '.[dev]'; \
    else \
      pip install --no-cache-dir .; \
    fi

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
