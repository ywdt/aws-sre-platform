.DEFAULT_GOAL := help
tasks = prerequisites local-up local-down smoke-test load-test chaos-test backup restore restore-isolated archive-check archive-restore verify-stack verify-gitops accept-lab aws-plan aws-deploy aws-destroy aws-cost-estimate
.PHONY: help test test-rules test-canary test-integration test-terraform $(tasks)
help:
	@echo "test test-canary test-rules test-integration test-terraform $(tasks)"
test:
	python3 -m unittest discover -s tests -v
test-rules:
	docker run --rm --network none -v "$(CURDIR)/observability/prometheus:/rules:ro" -w /rules --entrypoint promtool prom/prometheus:v3.5.0 test rules test.yml
$(tasks):
	@bash scripts/run "$@"
test-integration:
	bash tests/integration

test-canary:
	@mkdir -p .artifacts
	python3 tests/canary.py > .artifacts/canary.yml
	docker run --rm --network none -v "$(CURDIR)/.artifacts/canary.yml:/canary.yml:ro" --entrypoint promtool prom/prometheus:v3.5.0 test rules /canary.yml
test-terraform:
	bash tests/terraform
