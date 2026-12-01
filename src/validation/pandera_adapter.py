"""Optional Pandera adapter; core validation remains dependency-free."""

from typing import Iterable


def validate_with_pandera(records: Iterable[dict]) -> tuple[list[dict], list[str]]:
    try:
        import pandera.pandas as pa
        import pandas as pd
        from pandera.typing import Series
    except ImportError as exc:
        raise RuntimeError(
            "Install the quality extra: pip install -e '.[quality]'"
        ) from exc

    schema = pa.DataFrameSchema(
        {
            "transaction_id": pa.Column(str, nullable=False),
            "amount": pa.Column(float, pa.Check.gt(0), nullable=False),
            "fee": pa.Column(float, pa.Check.ge(0), nullable=False),
            "currency": pa.Column(str, pa.Check.isin(["KES", "USD"]), nullable=False),
            "transaction_status": pa.Column(
                str,
                pa.Check.isin(["completed", "failed", "reversed", "pending"]),
                nullable=False,
            ),
            "source_system": pa.Column(str, nullable=False),
        },
        coerce=True,
    )
    frame = pd.DataFrame(list(records))
    try:
        validated = schema.validate(frame)
    except pa.errors.SchemaError as exc:
        return [], [str(exc)]
    return validated.to_dict(orient="records"), []
