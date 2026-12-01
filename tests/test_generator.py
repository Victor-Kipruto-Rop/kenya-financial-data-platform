from src.generators.synthetic_transactions import generate_transactions, write_synthetic_dataset


def test_generation_is_reproducible():
    first = generate_transactions(count=20, seed=7)
    second = generate_transactions(count=20, seed=7)
    assert first == second


def test_generator_creates_csv(tmp_path):
    outputs = write_synthetic_dataset(tmp_path, count=25, seed=11, formats=("csv",))
    assert outputs["csv"].exists()
    assert outputs["csv"].stat().st_size > 0


def test_generator_creates_jsonl(tmp_path):
    outputs = write_synthetic_dataset(tmp_path, count=25, seed=12, formats=("jsonl",))
    lines = outputs["jsonl"].read_text(encoding="utf-8").splitlines()
    assert len(lines) == 25
