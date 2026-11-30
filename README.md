# Matching Engine

Single-instrument limit order book and matching engine in Python.
Single-threaded, deterministic, in-memory, price-time priority.

## Behavior

- Limit and market orders; cancel by order ID
- Price-time priority; ordering uses a monotonic sequence counter, not wall-clock time
- Trades execute at the resting order's price
- Partially filled resting orders keep their queue position
- Market orders fill what they can and cancel the remainder; they never rest
- Invalid input produces a `Rejected` event with an enum reason code
- Opt-in self-trade prevention (`stp_id`): Cancel Newest or Cancel Oldest
- Integer prices and quantities (ticks, lots)

## Design

| Component | Implementation | Rationale |
|---|---|---|
| Price levels | `SortedDict` per side | Ordered levels, direct best-price access |
| Level queue | Doubly linked list | O(1) append, pop-front and unlink |
| Cancel | Eager removal via order ID index | No tombstones; book contains only live orders |
| Output | `list[Event]` per command: `Trade`, `Rested`, `Cancelled`, `Rejected` | Typed; each event carries its command's sequence number; book can be rebuilt from events |
| Determinism | No global state, clock or randomness | Same command stream produces the same event stream |

Full architectural decisions, alternatives and trade-offs: [DESIGN_DECISIONS.md](DESIGN_DECISIONS.md).

## Setup

Requires Python 3.14+.

```bash
pip install -e ".[dev]"
```

## Usage

```python
from matching_engine.engine import Engine
from matching_engine.types import OrderId, Side

e = Engine()
e.submit_limit_order(Side.SELL, 100, 5)  # [Rested(order_id=1, side=SELL, ...)]
e.submit_limit_order(Side.BUY, 101, 3)  # [Trade(price=100, qty=3, ...)]
e.cancel(OrderId(1))  # [Cancelled(remaining=2, purpose=REQUESTED, ...)]
e.best_ask()
e.depth(Side.SELL)  # [(price, total remaining), ...]
e.snapshot()  # per-level FIFO queues of OrderView, as frozen copies
```

## Testing

```bash
make test        # pytest
make fast        # skip slow tests
make lint        # ruff check + format check
make typecheck   # mypy --strict
make sim         # seeded run: engine vs reference vs invariants (100k commands)
make bench       # throughput, latency, level-count scaling
make serve       # local HTTP API (and the built UI, once web/ exists)
python -m mutation.run   # inject known bugs, report which the tests miss
python -m sim.replay logs/<file>   # replay a logged command stream
```

- **Unit tests** for the book, order index, sequencer, events, types and matching.
- **Stateful tests** (Hypothesis) rebuild the book from emitted events and check
  after every command: price-time priority, quantity conservation,
  self-trade prevention and an uncrossed book.
- **Differential tests** compare events and book depth against an independent
  reference engine (`reference/`) on random command streams, including invalid inputs.
- **Seeded runs** (`sim/`) feed generated commands, valid and invalid, to the
  engine, the reference and an invariant checker in lockstep. A divergence
  writes a JSONL command log that `sim.replay` re-runs.
- **Mutation harness** (`mutation/`) injects 20 hand-written bugs and reports
  which test layers catch them. All 20 are currently caught.

## Performance

Single-threaded CPython 3.14 on an arm64 laptop, seed 42, 100k commands
(`make bench`; methodology and limits in D-16):

| Measure | Result |
|---|---|
| Throughput | ~309k commands/s |
| p50 latency: limit / market / cancel | 3.7 / 3.3 / 0.8 µs |
| p99 latency: limit / market / cancel | 9.7 / 11.0 / 2.3 µs |
| Cost to create or empty a price level, 10 to 100k levels | ~1.2x (log-log slope 0.02-0.03) |

Level cost stays nearly flat as the book grows, so `SortedDict`'s documented
O(√n) internals don't matter at these sizes (D-04). Absolute numbers are
machine-specific; the scaling behavior is the claim.

## Deploying on Vercel

`vercel.json` deploys two services from this repo as one project:

| Service | Root | Public path | What it is |
|---|---|---|---|
| `api` | `.` | `/api/*` | The Python engine behind `server.asgi:app` (an ASGI app, no dependencies beyond the engine's own) |
| `web` | `web` | everything else | The Vite UI |

The UI calls `/api/...` on its own origin, so neither service needs to know the
other's address and no bindings are declared. The `api` service receives the
path unchanged (`/api/run`), which is what `server.app.route()` expects.

```bash
make vercel-dev   # both services behind http://localhost:3000, as in production
```

The `api` service needs only `src/`, `server/` and `sim/` (the command types and
`sim.dispatch`). It does not import `reference/` or `tests/`, so a bundle can omit
them; a test fails if that ever changes.

## Layout

```
src/matching_engine/   engine, book, order index, events, types, sequencer
reference/             naive reference engine
tests/                 unit, stateful, differential and invariant tests
mutation/              mutation harness
sim/                   seeded generator, runner and command-log replay
bench/                 benchmark harness
server/                stateless JSON API over the engine (stdlib HTTP)
```
