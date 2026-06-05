FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY packages/common/pyproject.toml /repo/packages/common/pyproject.toml
COPY packages/common/src /repo/packages/common/src
RUN pip install -e /repo/packages/common

COPY services/agent/pyproject.toml /app/pyproject.toml
COPY services/agent/src /app/src
COPY services/agent/alembic.ini /app/alembic.ini
COPY services/agent/alembic /app/alembic
RUN pip install -e /app

EXPOSE 8000

CMD ["uvicorn", "agent_service.api_main:app", "--host", "0.0.0.0", "--port", "8000"]
