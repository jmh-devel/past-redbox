.PHONY: help init build-vm run-dev test clean stop check-deps

help: ## Show this help message
	@echo 'Usage: make [target]'
	@echo ''
	@echo 'Available targets:'
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "  %-20s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

init: ## Initialize project (install dependencies, create directories)
	@echo "Initializing past-redbox project..."
	./scripts/check-deps.sh
	./scripts/gen-ssh-keys.sh
	mkdir -p vm/images vm/keys policy logs results
	@if [ ! -f policy/allowed_targets.txt ]; then \
		cp policy/allowed_targets.example.txt policy/allowed_targets.txt; \
		echo "Created policy/allowed_targets.txt - please configure your authorized targets"; \
	fi
	@if [ ! -f past.config.yaml ]; then \
		cp past.config.example.yaml past.config.yaml; \
		echo "Created past.config.yaml - please configure your settings"; \
	fi
	@echo "Installing Python dependencies for controller..."
	cd controller && python3 -m venv venv && . venv/bin/activate && pip install -r requirements.txt
	@echo "Installing Python dependencies for agent..."
	cd agent && python3 -m venv venv && . venv/bin/activate && pip install -e .
	@echo ""
	@echo "✅ Initialization complete!"
	@echo "Next steps:"
	@echo "  1. Edit past.config.yaml with your settings"
	@echo "  2. Add authorized targets to policy/allowed_targets.txt"
	@echo "  3. Set PAST_LLM_API_KEY environment variable if using external LLM"
	@echo "  4. Run 'make build-vm' to build the Kali VM image"

check-deps: ## Check for required system dependencies
	@./scripts/check-deps.sh

build-vm: ## Build the Kali VM image using Packer/scripts
	@echo "Building Kali VM image..."
	@echo "This will take 15-30 minutes depending on your connection..."
	./vm/build-kali.sh
	@echo "✅ VM image built: vm/images/past-kali.qcow2"

run-dev: ## Start controller and web-ui via docker-compose
	@echo "Starting PAST-redbox services..."
	@if [ ! -f past.config.yaml ]; then \
		echo "Error: past.config.yaml not found. Run 'make init' first."; \
		exit 1; \
	fi
	@if [ ! -f vm/images/past-kali.qcow2 ]; then \
		echo "Warning: VM image not found. Run 'make build-vm' first."; \
		echo "Starting services anyway (VM operations will fail until image is built)"; \
	fi
	docker-compose up --build

run-dev-detached: ## Start services in background
	docker-compose up --build -d
	@echo "Services started in background"
	@echo "  Web UI:  http://localhost:3000"
	@echo "  API:     http://localhost:8000"
	@echo "  API Docs: http://localhost:8000/docs"
	@echo ""
	@echo "View logs: docker-compose logs -f"
	@echo "Stop: make stop"

stop: ## Stop all running services
	docker-compose down

test: ## Run unit tests for controller and agent
	@echo "Running controller tests..."
	cd controller && . venv/bin/activate && pytest tests/ -v
	@echo ""
	@echo "Running agent tests..."
	cd agent && . venv/bin/activate && pytest tests/ -v
	@echo ""
	@echo "✅ All tests complete"

test-controller: ## Run only controller tests
	cd controller && . venv/bin/activate && pytest tests/ -v

test-agent: ## Run only agent tests
	cd agent && . venv/bin/activate && pytest tests/ -v

lint: ## Run linters on Python code
	@echo "Linting controller..."
	cd controller && . venv/bin/activate && flake8 . --max-line-length=100 --exclude=venv
	@echo "Linting agent..."
	cd agent && . venv/bin/activate && flake8 . --max-line-length=100 --exclude=venv

format: ## Format Python code with black
	@echo "Formatting controller..."
	cd controller && . venv/bin/activate && black .
	@echo "Formatting agent..."
	cd agent && . venv/bin/activate && black .

clean: ## Clean build artifacts and temporary files
	@echo "Cleaning build artifacts..."
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type f -name "*.log" -delete
	rm -rf controller/venv agent/venv web-ui/node_modules web-ui/dist
	rm -rf logs/* results/*
	@echo "✅ Clean complete"

clean-vm: ## Remove VM images (WARNING: requires rebuild)
	@echo "⚠️  This will delete all VM images!"
	@read -p "Are you sure? [y/N] " -n 1 -r; \
	echo; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		rm -f vm/images/*.qcow2 vm/images/*.img; \
		echo "✅ VM images removed"; \
	else \
		echo "Cancelled"; \
	fi

dev-seed: ## Create sample configuration and test data
	./scripts/dev-seed.sh

logs: ## Tail all service logs
	docker-compose logs -f

shell-controller: ## Open shell in controller container
	docker-compose exec controller /bin/bash

shell-agent: ## SSH into a running VM (requires instance ID)
	@read -p "Instance ID: " INSTANCE_ID; \
	ssh -i vm/keys/past_kali -p 23000 kali@localhost

docs: ## Generate/view documentation
	@echo "Opening documentation..."
	@if command -v xdg-open > /dev/null; then \
		xdg-open docs/ARCHITECTURE.md; \
	elif command -v open > /dev/null; then \
		open docs/ARCHITECTURE.md; \
	else \
		echo "Please open docs/ARCHITECTURE.md in your browser"; \
	fi

.DEFAULT_GOAL := help
