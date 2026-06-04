# tsgs

Подсистема интеллектуальной генерации тестовых сценариев: четыре Python-микросервиса (FastAPI, async), RAG (Qdrant + локальная LLM) с оркестрацией по протоколу MCP. Работает локально через Docker Compose.

Документация — в [`claude_context/`](claude_context/):
- [`SPEC.md`](claude_context/SPEC.md) — ТЗ и целевая архитектура.
- [`RULES.md`](claude_context/RULES.md) — правила кода и работы.
- [`PLAN.md`](claude_context/PLAN.md) — план реализации по сессиям.

## Быстрый старт (инфраструктура)

```bash
cp .env.example .env
make net
make up
```

Поднимаются PostgreSQL, Qdrant, RabbitMQ. Полная инструкция запуска с нуля (Ollama, миграции, seed, smoke) появится в Сессии 7 — см. `claude_context/PLAN.md`.

## Команды

| Команда | Действие |
|---|---|
| `make net` | создать внешнюю сеть `tsgs-net` |
| `make up` / `make down` | поднять / остановить контейнеры |
| `make logs` | логи всех сервисов |
| `make migrate` | Alembic-миграции по сервисам |
| `make dev-build` | собрать dev/test-образ (Docker) |
| `make verify` | `import tsgs_common` в контейнере |
| `make test` | `pytest` в контейнере |
| `make lint` | `ruff` + `mypy` в контейнере |

## Проверки (всё в контейнере, на хост ничего не ставится)

```bash
make dev-build   # один раз; повторить после изменения зависимостей
make verify      # import tsgs_common внутри контейнера → 0.1.0
make test        # pytest
make lint        # ruff + mypy
```

Локальный Python/venv не нужен — toolchain живёт в Docker-образе `tsgs-dev`.
