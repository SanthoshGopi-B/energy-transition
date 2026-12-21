install:
	pip install -e ".[dev]"

run:
	python -m energy.pipeline

test:
	pytest -q
