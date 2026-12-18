PYTHON ?= python3

.PHONY: hygiene lint test experiments receipts verify demo charts clean

hygiene:
	$(PYTHON) tools/check_repo_hygiene.py

lint:
	$(PYTHON) tools/check_lint.py

test:
	$(PYTHON) tools/run_tests.py

experiments:
	PYTHONPATH=src $(PYTHON) experiments/run_all.py

receipts:
	$(PYTHON) tools/collect_metrics.py --skip-tests
	$(PYTHON) tools/check_numbers.py

verify: hygiene lint test
	$(PYTHON) tools/check_numbers.py

charts:
	PYTHONPATH=src $(PYTHON) tools/render_charts.py

demo:
	PYTHONPATH=src $(PYTHON) tools/record_demo.py

clean:
	rm -rf junit.xml coverage.json .coverage reports __pycache__ .pytest_cache
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
