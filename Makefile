# Python environment and Docker image
PYTHON ?= python
IMAGE ?= precinct-tie-backend-v2:local

.DEFAULT_GOAL := help
.PHONY: install install-dev install-test test-pytest clean docker-build docker-test help

install:
	$(PYTHON) -m pip install '.'

install-dev:
	$(PYTHON) -m pip install -e '.[test]'

install-test:
	$(PYTHON) -m pip install '.[test]'

test-pytest:
	$(PYTHON) -m pytest -v --cov=precinct_ties --cov-report=term-missing tests

clean:
	rm -rf build dist .pytest_cache .coverage htmlcov

docker-build:
	docker build -t $(IMAGE) .

docker-test: docker-build
	docker run --rm -v "$(CURDIR)/examples:/data:ro" $(IMAGE) /data/synthetic.csv --a 候選人甲 --b 候選人乙

help:
	@echo "make install       Install package"
	@echo "make install-dev   Install editable package"
	@echo "make install-test  Install test dependencies"
	@echo "make test-pytest   Run tests with coverage"
	@echo "make clean         Remove temporary files"
	@echo "make docker-build  Build Docker image"
	@echo "make docker-test   Test Docker image"
	@echo "make help          Show available targets"
