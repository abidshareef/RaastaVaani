.PHONY: verify test-backend test-frontend lint-backend docker-check

verify: lint-backend test-backend docker-check
	@echo "=== RaastaVaani Quality Gate PASSED ==="

lint-backend:
	python3 -m compileall -q backend/app backend/tests

test-backend:
	cd backend && PYTHONPATH=. python3 -m unittest discover -s tests -v

test-frontend:
	cd frontend && npm run build && npm test

docker-check:
	@if command -v docker >/dev/null 2>&1; then \
		docker compose config -q && echo "Docker Compose config valid"; \
	else \
		echo "Docker CLI not installed in this environment; skipped live docker compose config"; \
	fi
