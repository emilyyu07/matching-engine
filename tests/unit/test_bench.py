"""Benchmark harness: percentile maths and tiny smoke runs, so it doesn't rot."""

from bench.run import latency, percentile, sweep, throughput
from sim.generator import generate


def test_percentile_is_nearest_rank() -> None:
    samples = [40, 10, 30, 20]
    assert percentile(samples, 0) == 10
    assert percentile(samples, 50) == 20
    assert percentile(samples, 51) == 30
    assert percentile(samples, 99) == 40
    assert percentile(samples, 100) == 40


def test_throughput_reports_positive_rates() -> None:
    result = throughput(generate(1, 200), runs=2)
    assert 0 < result["min_cmds_per_s"] <= result["median_cmds_per_s"]
    assert result["median_cmds_per_s"] <= result["max_cmds_per_s"]


def test_latency_times_every_command_once() -> None:
    commands = generate(1, 300)
    result = latency(commands)
    kinds = {k: row for k, row in result.items() if k != "all"}
    assert sum(row["count"] for row in kinds.values()) == len(commands)
    assert result["all"]["count"] == len(commands)
    assert all(r["p50_ns"] <= r["p99_ns"] <= r["max_ns"] for r in result.values())


def test_sweep_reports_one_point_per_level_count() -> None:
    result = sweep(seed=1, pairs=50, levels=(10, 100))
    assert [p["levels"] for p in result["points"]] == [10, 100]  # type: ignore[attr-defined]
