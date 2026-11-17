# CareerMatch AI - Developer & Docker Tasks

.PHONY: help build run stop logs test clean compose-up compose-down

help:
	@echo "CareerMatch AI - Command Menu"
	@echo "----------------------------------------------------"
	@echo "  make compose-up    : Build and start container in background"
	@echo "  make compose-down  : Stop and remove containers"
	@echo "  make build         : Build Docker image directly"
	@echo "  make run           : Run Docker container on port 5000"
	@echo "  make logs          : View container logs in real time"
	@echo "  make test          : Run Python unit tests locally"
	@echo "  make docker-test   : Run unit tests inside the Docker container"
	@echo "----------------------------------------------------"

compose-up:
	docker compose up --build -d

compose-down:
	docker compose down

build:
	docker build -t careermatch-ai:latest .

run:
	docker run -d --name careermatch-ai \
		-p 5000:5000 \
		--env-file .env \
		-v careermatch_data:/app/data \
		careermatch-ai:latest

stop:
	docker stop careermatch-ai && docker rm careermatch-ai

logs:
	docker logs -f careermatch-ai

test:
	python3 -m unittest discover tests

docker-test:
	docker run --rm careermatch-ai:latest python -m unittest discover tests
