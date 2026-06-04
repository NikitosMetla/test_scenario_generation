.PHONY: net up down logs migrate dev-build _dev-ensure lint test verify

COMPOSE := docker compose
DEV_IMAGE := tsgs-dev
DEV_DOCKERFILE := packages/common/Dockerfile
DOCKER_RUN := docker run --rm -v "$(CURDIR):/repo" $(DEV_IMAGE)

net:
	docker network inspect tsgs-net >/dev/null 2>&1 || docker network create tsgs-net

up:
	$(COMPOSE) up -d

down:
	$(COMPOSE) down

logs:
	$(COMPOSE) logs -f

migrate:
	@for ini in services/*/alembic.ini; do \
		[ -f "$$ini" ] || continue; \
		svc=$$(dirname "$$ini"); \
		echo "alembic upgrade head: $$svc"; \
		( cd "$$svc" && alembic upgrade head ); \
	done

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
