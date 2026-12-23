.DEFAULT_GOAL := help
tasks = prerequisites local-up local-down smoke-test load-test chaos-test backup restore aws-plan aws-deploy aws-destroy aws-cost-estimate
.PHONY: help test test-rules $(tasks)
help:
	@echo "test test-rules $(tasks)"
test:
	python3 -m unittest discover -s tests -v
test-rules:
	docker run --rm --network none -v "$(CURDIR)/observability/prometheus:/rules:ro" -w /rules --entrypoint promtool prom/prometheus:v3.5.0 test rules test.yml
$(tasks):
	@bash scripts/run "$@"
