.PHONY: help install run test dev prod clean format lint docs

help:
	@echo "PaddleOCR FastAPI Backend - Available Commands"
	@echo "================================================"
	@echo "install     - Install all dependencies"
	@echo "run         - Run development server"
	@echo "dev         - Run development server with auto-reload"
	@echo "prod        - Run production server"
	@echo "test        - Run API tests"
	@echo "test-cov    - Run tests with coverage"
	@echo "format      - Format code with black and isort"
	@echo "lint        - Run linters (flake8, mypy)"
	@echo "docs        - Open API documentation in browser"
	@echo "clean       - Clean temporary files"
	@echo ""

install:
	@echo "📦 Installing dependencies..."
	pip install -r requirements-api.txt
	@echo "✅ Dependencies installed!"

run:
	@echo "🚀 Starting development server..."
	python run_api.py

dev:
	@echo "🔧 Starting development server with auto-reload..."
	python run_api.py --reload --log-level debug --access-log

prod:
	@echo "🚀 Starting production server..."
	python run_api.py --production --workers 4

test:
	@echo "🧪 Running API tests..."
	python test_api.py

test-pytest:
	@echo "🧪 Running pytest tests..."
	pytest tests/ -v

test-cov:
	@echo "🧪 Running tests with coverage..."
	pytest tests/ --cov=src/api --cov-report=html --cov-report=term

format:
	@echo "🎨 Formatting code..."
	black src/api/
	isort src/api/
	@echo "✅ Code formatted!"

lint:
	@echo "🔍 Running linters..."
	flake8 src/api/ --max-line-length=100 --ignore=E203,W503
	mypy src/api/ --ignore-missing-imports
	@echo "✅ Linting complete!"

docs:
	@echo "📚 Opening API documentation..."
	@command -v open >/dev/null 2>&1 && open http://localhost:8000/api/docs || \
	command -v xdg-open >/dev/null 2>&1 && xdg-open http://localhost:8000/api/docs || \
	echo "Please open http://localhost:8000/api/docs in your browser"

clean:
	@echo "🧹 Cleaning temporary files..."
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "htmlcov" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name ".coverage" -delete
	@echo "✅ Cleanup complete!"

# Quick commands
dev-quick:
	uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000

# Docker commands
docker-build:
	docker build -t paddleocr-api .

docker-run:
	docker run -p 8000:8000 paddleocr-api

docker-compose-up:
	docker-compose up -d

docker-compose-down:
	docker-compose down

# Database migrations (if using Alembic)
migrate-init:
	alembic init alembic

migrate-create:
	alembic revision --autogenerate -m "$(MESSAGE)"

migrate-up:
	alembic upgrade head

migrate-down:
	alembic downgrade -1
