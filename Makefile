.DEFAULT_GOAL := help
tasks = prerequisites local-up local-down smoke-test load-test chaos-test backup restore aws-plan aws-deploy aws-destroy aws-cost-estimate
.PHONY: help test $(tasks)
help:
	@echo "test $(tasks)"
test:
	python3 -m unittest discover -s tests -v
$(tasks):
	@bash scripts/run "$@"
