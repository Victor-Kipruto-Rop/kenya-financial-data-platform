from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

from .manifest import sha256_file


def validate_run(root: Path, run_id: str) -> dict:
    run_dir = root / f"run_id={run_id}"
    if not run_dir.exists():
        raise ValueError(f"Generation run not found: {run_id}")
    manifest_path = run_dir / "manifests" / "manifest.json"
    if not manifest_path.exists():
        return {"run_id": run_id, "status": "FAIL", "findings": [{"level": "FAIL", "message": "manifest missing"}]}

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    findings = []
    status = "PASS"

    for relative_name, expected_checksum in manifest.get("checksums", {}).items():
        path = run_dir / relative_name
        if not path.exists():
            findings.append({"level": "FAIL", "message": f"missing file: {relative_name}"})
            status = "FAIL"
        elif sha256_file(path) != expected_checksum:
            findings.append({"level": "FAIL", "message": f"checksum mismatch: {relative_name}"})
            status = "FAIL"

    expected = manifest.get("requested_transaction_count", 0)
    transaction_files = list((run_dir / "mpesa").glob("transactions.*"))
    actual = None
    for path in transaction_files:
        try:
            if path.suffix == ".csv":
                frame = pd.read_csv(path)
            elif path.suffix == ".jsonl":
                actual = sum(1 for _ in path.open("r", encoding="utf-8"))
                frame = None
            elif path.suffix == ".json":
                frame = pd.DataFrame(json.loads(path.read_text(encoding="utf-8")))
            elif path.suffix == ".parquet":
                frame = pq.read_table(path).to_pandas()
            else:
                continue
            if frame is not None:
                actual = len(frame)
                ids = frame["transaction_id"]
                null_count = int(ids.isna().sum())
                duplicate_count = int(ids.dropna().duplicated().sum())
                if null_count:
                    findings.append({"level": "FAIL", "message": f"missing transaction_id values: {null_count}"})
                    status = "FAIL"
                if duplicate_count:
                    findings.append({"level": "FAIL", "message": f"duplicate transaction_id values: {duplicate_count}"})
                    status = "FAIL"
        except Exception as exc:  # noqa: BLE001
            findings.append({"level": "FAIL", "message": f"cannot read {path.name}: {exc}"})
            status = "FAIL"
    if actual is not None and actual != expected:
        findings.append({"level": "FAIL", "message": f"row count mismatch: expected {expected}, found {actual}"})
        status = "FAIL"

    if manifest.get("generation_status") != "COMPLETED":
        findings.append({"level": "FAIL", "message": f"generation status is {manifest.get('generation_status')}"})
        status = "FAIL"
    if not findings:
        findings.append({"level": "PASS", "message": "generated run validated"})
    report_path = run_dir / "manifests" / "validation.json"
    report_path.write_text(json.dumps({"run_id": run_id, "status": status, "findings": findings}, indent=2), encoding="utf-8")
    return {"run_id": run_id, "status": status, "findings": findings}
