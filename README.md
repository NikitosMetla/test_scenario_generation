# tsgs

Подсистема интеллектуальной генерации тестовых сценариев: четыре Python-микросервиса (FastAPI, async), RAG (Qdrant + локальная LLM) с оркестрацией по протоколу MCP. Работает локально через Docker Compose.

По технической документации ПАК мониторинга трубопроводов система генерирует структурированные тест-кейсы (режим 1) либо исполняемый автотест по ручному сценарию (режим 2).

Документация — в [`claude_context/`](claude_context/):
- [`SPEC.md`](claude_context/SPEC.md) — ТЗ и целевая архитектура.
- [`RULES.md`](claude_context/RULES.md) — правила кода и работы.
- [`PLAN.md`](claude_context/PLAN.md) — план реализации по сессиям.

## Сервисы и порты

| Сервис | Порт хоста | Назначение |
|---|---|---|
| `indexing-api` | 8001 | загрузка/поиск документов, MCP `semantic_search` |
| `indexing-worker` | — | конвейер индексации (consume `indexing.jobs`) |
| `rag-service` | 8002 | MCP `generate_test_cases`, debug REST `/api/v1/generate` |
| `status-service` | 8003 | приём статус-событий, WebSocket `/ws/subscribe` |
| `agent-api` | 8004 | REST `/api/v1/generation` |
| `agent-worker` | — | оркестратор-FSM (consume `generation.jobs`) |
| PostgreSQL | 5432 | `database per service` (схемы `agent`/`indexing`/`status`) |
| Qdrant | 6333 / 6334 | коллекция `knowledge` |
| RabbitMQ | 5672 / 15672 | очереди заданий + management UI |

## Требования

- Docker + Docker Compose v2.
- Для **живой генерации** (`make seed`, `make smoke`) — [Ollama](https://ollama.com) нативно на хосте (видит GPU): NVIDIA (CUDA) или Apple Silicon (Metal).
- Локальный Python/venv **не нужен**: весь toolchain (ruff/mypy/pytest) и сервисы живут в Docker.

## Запуск с нуля

### 1. Конфигурация

```bash
cp .env.example .env
```

При необходимости поправить в `.env`: `INTERNAL_API_KEY` (общий межсервисный ключ), `LLM_MODEL` (если модель отличается от `qwen3:32b`).

### 2. Модели Ollama (на хосте)

```bash
ollama serve                 # либо запущенное приложение Ollama
ollama pull bge-m3           # эмбеддинги, dim 1024
ollama pull qwen3:32b        # LLM генерации (≈20+ ГБ VRAM; меньше памяти → меньшая модель)
ollama list                  # обе модели на месте
```

Меньшая модель: задать `LLM_MODEL=qwen3:8b` в `.env` (`make up` перечитает).

### 3. Инфраструктура и сервисы

```bash
make net      # внешняя сеть tsgs-net (один раз)
make up       # postgres/qdrant/rabbitmq + все сервисы
make migrate  # таблицы схем indexing / status / agent
```

Дождаться `healthy` у инфраструктуры: `docker compose ps`.

### 4. Наполнение базы знаний и сквозной прогон

```bash
make seed     # загрузка fixtures/ в коллекцию knowledge (индексация → Ollama bge-m3)
make smoke    # happy-path: генерация для «модуля детектирования утечек», события planning…succeeded
```

`make smoke` создаёт запрос на генерацию, подписывается на WebSocket статусов, печатает последовательность `request_accepted → planning → retrieval → llm_call → persisting → succeeded` и итоговый `GenerationResult` с тест-кейсами по режимам `nominal/boundary/emergency`.

> `make seed` и `make smoke` требуют поднятого стека (`make up`), сети (`make net`) и доступного Ollama: индексация считает эмбеддинги, генерация зовёт LLM.

## Проверки без Ollama (на ноуте)

Всё в контейнере, на хост ничего не ставится — toolchain в образе `tsgs-dev`.

```bash
make dev-build   # собрать dev/test-образ (после изменения зависимостей — повторить)
make verify      # import tsgs_common внутри контейнера → 0.1.0
make test        # pytest: дедуп SHA-256, парсер-ретраи, WS-replay, оркестратор, валидация схем
make lint        # ruff (весь репо) + mypy (packages/common)
```

## Сквозной X-Request-Id

`make smoke` генерирует и печатает заголовок `X-Request-Id`. Один и тот же идентификатор проходит через все сервисы — от приёма запроса до результата:

```bash
make smoke                                  # печатает: X-Request-Id: <uuid>
docker compose logs | grep <uuid>           # один request_id во всех сервисах
```

## Команды Makefile

| Команда | Действие |
|---|---|
| `make net` | создать внешнюю сеть `tsgs-net` |
| `make up` / `make down` | поднять / остановить контейнеры |
| `make logs` | логи всех сервисов |
| `make migrate` | Alembic-миграции по сервисам |
| `make seed` | загрузить `fixtures/` в коллекцию `knowledge` |
| `make smoke` | сквозной happy-path генерации |
| `make dev-build` | собрать dev/test-образ |
| `make verify` | `import tsgs_common` в контейнере |
| `make test` | `pytest` в контейнере |
| `make lint` | `ruff` + `mypy` в контейнере |

## Ручная проверка WebSocket (опционально)

```bash
# подписка на статусы по request_id (token = INTERNAL_API_KEY)
websocat "ws://localhost:8003/ws/subscribe?request_id=<uuid>&token=change-me-internal"
```

## Структура репозитория

```
docker-compose.yml · Makefile · .env.example · pyproject.toml
deploy/postgres/init.sql        # CREATE SCHEMA agent / indexing / status
fixtures/                       # документы для seed + эталоны (3.14 / 3.15)
scripts/                        # seed.py · smoke.py
packages/common/                # tsgs_common: settings, logging, errors, auth, mcp, schemas
services/                       # indexing · rag · agent · status
claude_context/                 # SPEC.md · RULES.md · PLAN.md
```
