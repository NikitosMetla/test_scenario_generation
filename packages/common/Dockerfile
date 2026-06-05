FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /repo

COPY pyproject.toml ./
COPY packages/common/pyproject.toml ./packages/common/pyproject.toml
COPY packages/common/src ./packages/common/src
COPY packages/common/tests ./packages/common/tests

RUN pip install -e "packages/common[dev]"

COPY services ./services

RUN pip install \
    -e services/indexing \
    -e services/rag \
    -e services/agent \
    -e services/status
