PYTHON ?= python3

.PHONY: help hygiene lint test experiments receipts charts diagrams explorer social verify

help:
	@echo "Targets: hygiene, lint, test, experiments, receipts, charts, diagrams, explorer, verify"

hygiene:
	$(PYTHON) tools/check_repo_hygiene.py

lint:
	$(PYTHON) tools/check_lint.py

test:
	PYTHONPATH=src $(PYTHON) tools/run_tests.py

experiments:
	PYTHONPATH=src $(PYTHON) experiments/run_all.py

receipts:
	PYTHONPATH=src $(PYTHON) tools/collect_metrics.py --skip-tests
	$(PYTHON) tools/check_numbers.py

charts:
	PYTHONPATH=src $(PYTHON) tools/render_charts.py

diagrams:
	$(PYTHON) tools/render_diagrams.py

explorer:
	$(PYTHON) tools/render_explorer.py

social:
	$(PYTHON) tools/render_social_preview.py

verify: hygiene lint test receipts
