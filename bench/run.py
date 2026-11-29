"""Benchmarks: throughput, per-command latency, and price-level scaling (D-16).

Usage: python -m bench.run [throughput|latency|sweep|all] [--json out.json]
"""

import argparse
import gc
import json
import math
import os
import platform
import random
import statistics
import subprocess
import sys
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass
from functools import partial
from pathlib import Path
from typing import Any

from sim.generator import Cancel, Command, Limit, Market, generate

from matching_engine.engine import Engine
from matching_engine.events import Event, Rested
from matching_engine.types import OrderId, Side

ROOT = Path(__file__).resolve().parent.parent
SWEEP_LEVELS = (10, 100, 1_000, 10_000, 100_000)

Call = Callable[[], list[Event]]


def environment() -> dict[str, object]:
    def git(*args: str) -> str:
        return subprocess.run(
            ["git", *args], cwd=ROOT, capture_output=True, text=True, check=True
        ).stdout.strip()

    return {
        "commit": git("rev-parse", "--short", "HEAD"),
        "dirty": bool(git("status", "--porcelain", "--untracked-files=no")),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "cpus": os.cpu_count(),
        "gc_enabled": gc.isenabled(),
    }


def bind(engine: Any, commands: list[Command]) -> list[tuple[str, Call]]:
    # Bound up front so timed loops measure the engine, not command dispatch.
    # `engine` is Any: generated commands are sometimes deliberately invalid.
    calls: list[tuple[str, Call]] = []
    for cmd in commands:
        call: Call
        match cmd:
            case Limit(side, price, qty, stp_id, stp_policy):
                call = partial(
                    engine.submit_limit_order,
                    side,
                    price,
                    qty,
                    stp_id=stp_id,
                    stp_policy=stp_policy,
                )
            case Market(side, qty, stp_id, stp_policy):
                call = partial(
                    engine.submit_market_order,
                    side,
                    qty,
                    stp_id=stp_id,
                    stp_policy=stp_policy,
                )
            case Cancel(order_id):
                call = partial(engine.cancel, order_id)
        calls.append((type(cmd).__name__, call))
    return calls


def percentile(samples: list[int], p: float) -> int:
    """Nearest rank: the smallest sample with at least p% of samples <= it."""
    ordered = sorted(samples)
    rank = math.ceil(p / 100 * len(ordered))
    return ordered[max(rank, 1) - 1]


def throughput(commands: list[Command], runs: int) -> dict[str, float]:
    """Commands per second over whole runs; one warm-up run is discarded."""
    rates: list[float] = []
    for run in range(runs + 1):
        calls = [call for _, call in bind(Engine(), commands)]
        gc.collect()
        start = time.perf_counter_ns()
        for call in calls:
            call()
        elapsed = time.perf_counter_ns() - start
        if run > 0:
            rates.append(len(calls) / elapsed * 1e9)
    return {
        "median_cmds_per_s": statistics.median(rates),
        "min_cmds_per_s": min(rates),
        "max_cmds_per_s": max(rates),
    }


def _time_each(calls: list[tuple[str, Call]]) -> dict[str, list[int]]:
    clock = time.perf_counter_ns
    samples: dict[str, list[int]] = {}
    for kind, call in calls:
        start = clock()
        call()
        samples.setdefault(kind, []).append(clock() - start)
    return samples


def latency(commands: list[Command]) -> dict[str, dict[str, int]]:
    """Per-call ns percentiles by command kind. Separate from throughput: the
    clock reads add a fixed ~0.1us to every call."""
    _time_each(bind(Engine(), commands))  # warm-up
    gc.collect()
    samples = _time_each(bind(Engine(), commands))
    samples["all"] = [ns for kind in list(samples) for ns in samples[kind]]
    return {
        kind: {
            "count": len(ns),
            "p50_ns": percentile(ns, 50),
            "p99_ns": percentile(ns, 99),
            "p99.9_ns": percentile(ns, 99.9),
            "max_ns": max(ns),
        }
        for kind, ns in samples.items()
    }


@dataclass(frozen=True)
class SweepPoint:
    levels: int
    add_level_ns: float
    remove_level_ns: float


def _loglog_slope(points: list[SweepPoint], ns: Callable[[SweepPoint], float]) -> float:
    # ~0: flat. ~0.5: sqrt(L). log L shows as a small slope that shrinks with L.
    xs = [math.log(p.levels) for p in points]
    ys = [math.log(ns(p)) for p in points]
    return statistics.linear_regression(xs, ys).slope


def sweep(
    seed: int, pairs: int, levels: tuple[int, ...] = SWEEP_LEVELS
) -> dict[str, object]:
    """Median ns to create and to empty one price level, as the book grows.

    The book holds one ask at each even price. Each pair rests a sell at a random
    odd price (always a new level) and cancels it (the level empties), so the
    level count stays fixed while every timed call inserts into or deletes from
    the SortedDict.
    """
    rng = random.Random(seed)
    points: list[SweepPoint] = []
    for count in levels:
        engine = Engine()
        for i in range(1, count + 1):
            engine.submit_limit_order(Side.SELL, 2 * i, 1)
        if len(engine.depth(Side.SELL)) != count:
            raise RuntimeError(f"setup built the wrong book for {count} levels")
        add_ns: list[int] = []
        remove_ns: list[int] = []
        clock = time.perf_counter_ns
        gc.collect()
        for _ in range(pairs):
            price = 2 * rng.randint(1, count) - 1
            start = clock()
            events = engine.submit_limit_order(Side.SELL, price, 1)
            mid = clock()
            engine.cancel(OrderId(events[0].seq))
            end = clock()
            if not isinstance(events[0], Rested):
                raise RuntimeError(f"sweep order did not rest: {events}")
            add_ns.append(mid - start)
            remove_ns.append(end - mid)
        points.append(
            SweepPoint(count, statistics.median(add_ns), statistics.median(remove_ns))
        )
    return {
        "pairs_per_point": pairs,
        "points": [asdict(p) for p in points],
        "add_slope": _loglog_slope(points, lambda p: p.add_level_ns),
        "remove_slope": _loglog_slope(points, lambda p: p.remove_level_ns),
    }


def _print_throughput(result: dict[str, float], n: int, runs: int) -> None:
    print(f"\nthroughput ({n} commands, median of {runs} runs)")
    print(
        f"  {result['median_cmds_per_s']:,.0f} cmds/s  "
        f"(min {result['min_cmds_per_s']:,.0f}, max {result['max_cmds_per_s']:,.0f})"
    )


def _print_latency(result: dict[str, dict[str, int]]) -> None:
    print("\nlatency per call (ns)")
    print(f"  {'kind':<8}{'count':>8}{'p50':>8}{'p99':>8}{'p99.9':>9}{'max':>10}")
    for kind, row in result.items():
        print(
            f"  {kind:<8}{row['count']:>8}{row['p50_ns']:>8}{row['p99_ns']:>8}"
            f"{row['p99.9_ns']:>9}{row['max_ns']:>10}"
        )


def _print_sweep(result: dict[str, Any]) -> None:
    print(f"\nlevel sweep (median ns, {result['pairs_per_point']} pairs per point)")
    print(f"  {'levels':>8}{'add level':>11}{'empty level':>13}")
    for p in result["points"]:
        print(
            f"  {p['levels']:>8}{p['add_level_ns']:>11.0f}{p['remove_level_ns']:>13.0f}"
        )
    print(
        f"  log-log slope: add {result['add_slope']:.3f}, "
        f"empty {result['remove_slope']:.3f}"
    )


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="bench.run")
    parser.add_argument(
        "which",
        nargs="?",
        default="all",
        choices=["throughput", "latency", "sweep", "all"],
    )
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--n", type=int, default=100_000)
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--pairs", type=int, default=20_000, help="per sweep point")
    parser.add_argument("--json", type=Path, help="also write results here")
    args = parser.parse_args(argv)

    env = environment()
    print(", ".join(f"{key}={value}" for key, value in env.items()))
    results: dict[str, object] = {"env": env, "seed": args.seed, "n": args.n}
    commands = generate(args.seed, args.n)
    if args.which in ("throughput", "all"):
        results["throughput"] = tp = throughput(commands, args.runs)
        _print_throughput(tp, args.n, args.runs)
    if args.which in ("latency", "all"):
        results["latency"] = lat = latency(commands)
        _print_latency(lat)
    if args.which in ("sweep", "all"):
        results["sweep"] = sw = sweep(args.seed, args.pairs)
        _print_sweep(sw)
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(results, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
