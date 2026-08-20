.PHONY: install demo test lint check clean

install:
	python -m pip install -e ".[dev]"

demo:
	PYTHONPATH=src python -m fraud_engine demo --output-dir artifacts/demo

test:
	PYTHONPATH=src pytest

lint:
	ruff check src tests

check: lint test

clean:
	rm -rf artifacts .pytest_cache .ruff_cache

