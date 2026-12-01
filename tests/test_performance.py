import time

from src.generators.synthetic_transactions import generate_transactions


def test_10k_generation_benchmark(capsys):
    started = time.perf_counter()
    records = generate_transactions(count=10_000, seed=42, anomaly_rate=0.01)
    elapsed = time.perf_counter() - started

    print(
        f"\nbenchmark synthetic_10k records={len(records)} "
        f"elapsed_seconds={elapsed:.3f}"
    )
    assert len(records) == 10_000


def test_100k_generation_benchmark():
    started = time.perf_counter()
    records = generate_transactions(count=100_000, seed=42, anomaly_rate=0.01)
    elapsed = time.perf_counter() - started

    print(
        f"\nbenchmark synthetic_100k records={len(records)} "
        f"elapsed_seconds={elapsed:.3f}"
    )
    assert len(records) == 100_000


def test_1m_generation_benchmark():
    started = time.perf_counter()
    records = generate_transactions(count=1_000_000, seed=42, anomaly_rate=0.01)
    elapsed = time.perf_counter() - started

    print(
        f"\nbenchmark synthetic_1m records={len(records)} "
        f"elapsed_seconds={elapsed:.3f}"
    )
    assert len(records) == 1_000_000
