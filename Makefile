.PHONY: net up down logs migrate dev-build _dev-ensure lint test verify seed smoke smoke-mode2

COMPOSE := docker compose
DEV_IMAGE := tsgs-dev
DEV_DOCKERFILE := packages/common/Dockerfile
DOCKER_RUN := docker run --rm -v "$(CURDIR):/repo" $(DEV_IMAGE)
TOOLS_RUN := docker run --rm --network tsgs-net --env-file .env \
	-e AGENT_BASE_URL=http://agent-api:8000 \
	-e FIXTURES_DIR=/fixtures \
	-v "$(CURDIR)/scripts:/scripts:ro" \
	-v "$(CURDIR)/fixtures:/fixtures:ro" \
	$(DEV_IMAGE)

net:
	docker network inspect tsgs-net >/dev/null 2>&1 || docker network create tsgs-net

up:
	$(COMPOSE) up -d

down:
	$(COMPOSE) down

logs:
	$(COMPOSE) logs -f

migrate:
	$(COMPOSE) run --rm indexing-api alembic upgrade head
	$(COMPOSE) run --rm status-service alembic upgrade head
	$(COMPOSE) run --rm agent-api alembic upgrade head

dev-build:
	docker build -f $(DEV_DOCKERFILE) -t $(DEV_IMAGE) .

_dev-ensure:
	@docker image inspect $(DEV_IMAGE) >/dev/null 2>&1 || docker build -f $(DEV_DOCKERFILE) -t $(DEV_IMAGE) .

verify: _dev-ensure
	$(DOCKER_RUN) python -c "import tsgs_common; print(tsgs_common.__version__)"

test: _dev-ensure
	$(DOCKER_RUN) pytest

lint: _dev-ensure
	$(DOCKER_RUN) sh -c "ruff check . && mypy packages/common/src"

seed: _dev-ensure
	$(TOOLS_RUN) python /scripts/seed.py

smoke: _dev-ensure
	$(TOOLS_RUN) python /scripts/smoke.py

smoke-mode2: _dev-ensure
	$(TOOLS_RUN) sh -c "SMOKE_MODE2=1 python /scripts/smoke.py"
