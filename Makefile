.PHONY: test fast lint typecheck sim bench serve web-install web-dev web-check web-build demo vercel-dev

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

web-install:
	cd web && npm install

web-dev:  # run `make serve` in another terminal; Vite proxies /api to it
	cd web && npm run dev

web-check:
	cd web && npm run check

web-build:
	cd web && npm run build

demo: web-build
	python -m server

# Runs the api and web services together behind one URL, like production.
vercel-dev:
	npx vercel@68.0.0 dev -L --listen 3000
