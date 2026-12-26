PYTHON ?= python
DOCKER ?= docker
COMPOSE = $(DOCKER) compose
.DEFAULT_GOAL := help
.PHONY: help up smoke train verify restart down demo
help:
	@echo "Fictional demo targets - up smoke train restart verify down"

up:
	$(COMPOSE) up --build --detach --wait --wait-timeout 300

smoke:
	$(COMPOSE) exec -T api python -m scripts.smoke_compose --case
	$(COMPOSE) exec -T api python -m scripts.demo_review
	$(COMPOSE) exec -T registry python -m scripts.compose_registry status

train:
	$(COMPOSE) exec -T registry python -m scripts.compose_registry train
	$(MAKE) verify

verify:
	$(COMPOSE) exec -T registry python -m scripts.compose_registry verify

restart:
	$(COMPOSE) exec -T api python -m scripts.smoke_compose --case
	$(COMPOSE) stop
	$(COMPOSE) up --detach --wait --wait-timeout 300
	$(COMPOSE) exec -T api python -m scripts.smoke_compose --restart
	$(MAKE) verify

down:
	$(COMPOSE) down

demo: up
	$(MAKE) smoke

.PHONY: features
features:
	$(PYTHON) -m scripts.credit_features
