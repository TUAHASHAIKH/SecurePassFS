.PHONY: install test clean format lint help

help:
	@echo "SecurePassFS Development Commands"
	@echo "=================================="
	@echo "install    - Install package in development mode"
	@echo "test       - Run test suite"
	@echo "format     - Format code with black"
	@echo "lint       - Run linters (pylint, mypy)"
	@echo "clean      - Remove build artifacts"
	@echo "demo       - Run a quick demo"

install:
	pip install -e .
	pip install -r requirements.txt

test:
	pytest tests/ -v --cov=securepassfs --cov-report=html --cov-report=term

format:
	black securepassfs/ tests/

lint:
	pylint securepassfs/
	mypy securepassfs/

clean:
	rm -rf build/ dist/ *.egg-info
	rm -rf htmlcov/ .coverage
	rm -rf .pytest_cache/
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

demo:
	@echo "Creating demo filesystem..."
	@securepassfs init demo.spfs --size 5M
	@echo "\nShowing filesystem info..."
	@securepassfs info demo.spfs
