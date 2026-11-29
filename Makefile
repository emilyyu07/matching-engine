.PHONY: test fast lint typecheck sim bench serve

test:
	pytest -q -x

fast:
	pytest -q -m "not slow"

lint:
	ruff check . && ruff format --check .

typecheck:
	mypy --strict src reference bench sim server

sim:
	python -m sim.run --seed 42 --n 100000

bench:
	python -m bench.run

serve:
	python -m server
