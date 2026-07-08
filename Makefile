.DEFAULT_GOAL := help
IMAGE ?= ghcr.io/abhisheksawant52/gitops-platform:0.1.0
CHART := charts/gitops-platform

.PHONY: help install lint format test build helm-lint kustomize-build docker-build clean

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-16s\033[0m %s\n", $$1, $$2}'

install: ## Install package with dev dependencies
	python -m pip install --upgrade pip
	pip install -e ".[dev]"

lint: ## Run ruff and black in check mode
	ruff check src tests
	black --check src tests

format: ## Auto-format the codebase
	ruff check --fix src tests
	black src tests

test: ## Run the test suite
	pytest

helm-lint: ## Lint the Helm chart
	helm lint $(CHART)

kustomize-build: ## Render kustomize overlays
	kubectl kustomize kustomize/overlays/dev
	kubectl kustomize kustomize/overlays/prod

build: ## Build distribution artifacts
	python -m pip install --upgrade build
	python -m build

docker-build: ## Build the container image
	docker build -t $(IMAGE) .

clean: ## Remove build and cache artifacts
	rm -rf build dist *.egg-info src/*.egg-info .pytest_cache .ruff_cache .mypy_cache
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
