# Pipeline Execution

```bash
python scripts/run_pipeline.py --count 1000 --seed 42 --formats csv json jsonl parquet
python -m pytest
```

dbt:

```bash
cd transformations/dbt_project
../../.venv/bin/dbt build --profiles-dir .
```

Prefect:

```python
from orchestration.flows.pipeline import run_full_pipeline
print(run_full_pipeline(count=1000, seed=42))
```
