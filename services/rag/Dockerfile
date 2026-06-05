FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY packages/common/pyproject.toml /repo/packages/common/pyproject.toml
COPY packages/common/src /repo/packages/common/src
RUN pip install -e /repo/packages/common

COPY services/rag/pyproject.toml /app/pyproject.toml
COPY services/rag/src /app/src
RUN pip install -e /app

EXPOSE 8000

CMD ["uvicorn", "rag_service.main:app", "--host", "0.0.0.0", "--port", "8000"]
