from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.common.config import DATA_RAW_DIR, FAKER_SEED

from .config import GeneratorConfig, format_tuple
from .engine import GenerationEngine
from .profiles import PROFILES


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m src.generators.cli")
    sub = parser.add_subparsers(dest="command", required=True)

    generate = sub.add_parser("generate")
    generate.add_argument("--records", "--count", dest="records", type=int, default=1000)
    generate.add_argument("--seed", type=int, default=FAKER_SEED)
    generate.add_argument("--batch-size", type=int, default=50_000)
    generate.add_argument("--profile", choices=sorted(PROFILES), default="realistic")
    generate.add_argument("--format", "--formats", dest="formats", default="parquet")
    generate.add_argument("--output", type=Path, default=DATA_RAW_DIR / "generated")
    generate.add_argument("--anomaly-rate", type=float)
    generate.add_argument("--overwrite", action="store_true", help=argparse.SUPPRESS)

    validate = sub.add_parser("validate")
    validate.add_argument("--run-id", required=True)
    validate.add_argument("--root", type=Path, default=DATA_RAW_DIR / "generated")

    sub.add_parser("profiles")
    sub.add_parser("runs")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "profiles":
        print(json.dumps({name: {"anomaly_rate": profile.anomaly_rate} for name, profile in PROFILES.items()}, indent=2))
        return 0
    if args.command == "runs":
        root = DATA_RAW_DIR / "generated"
        runs = []
        if root.exists():
            for manifest in sorted(root.glob("run_id=*/manifests/manifest.json")):
                try:
                    runs.append(json.loads(manifest.read_text(encoding="utf-8")))
                except json.JSONDecodeError:
                    continue
        print(json.dumps(runs, indent=2, default=str))
        return 0
    if args.command == "validate":
        from .validation import validate_run
        result = validate_run(args.root, args.run_id)
        print(json.dumps(result, indent=2, default=str))
        return 0 if result["status"] != "FAIL" else 1

    anomaly_rate = args.anomaly_rate
    if anomaly_rate is None:
        anomaly_rate = PROFILES[args.profile].anomaly_rate
    config = GeneratorConfig(
        target_transactions=args.records,
        batch_size=args.batch_size,
        seed=args.seed,
        profile=args.profile,
        include_anomalies=args.profile != "clean",
        anomaly_rate=anomaly_rate,
        output_directory=args.output,
        formats=format_tuple(args.formats),
    )
    manifest = GenerationEngine(config).generate()
    print(json.dumps(manifest, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
