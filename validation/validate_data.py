from __future__ import annotations

from typing import Iterable
import duckdb
import pandas as pd


def validate_columns(df: pd.DataFrame, required_columns: Iterable[str]) -> list[str]:
    """Return any required columns missing from df."""
    required = list(required_columns)
    return [col for col in required if col not in df.columns]


def validate_transactions(
    df: pd.DataFrame,
    required_columns: list[str] | None = None,
    id_column: str | None = None,
    test_keywords: tuple[str, ...] = ("test", "sample", "dummy", "sandbox", "demo"),
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Validate rows, assign dispositions, and return (validated_df, reconciliation_df)."""
    out = df.copy()

    if required_columns:
        missing = validate_columns(out, required_columns)
        if missing:
            raise ValueError(f"Missing required columns: {', '.join(missing)}")

    # 1. Detect test rows across object/string columns
    text_cols = out.select_dtypes(include=["object", "string"]).columns.tolist()
    is_test = pd.Series(False, index=out.index)
    for col in text_cols:
        col_vals = out[col].fillna("").astype(str).str.lower()
        for kw in test_keywords:
            is_test = is_test | col_vals.str.contains(kw, regex=False)

    # 2. Detect duplicates (by ID if provided, otherwise full row excluding metadata)
    ignore_cols = {"source_file", "raw_row_number"}
    if id_column and id_column in out.columns:
        is_dup = out.duplicated(subset=[id_column], keep="first")
    else:
        subset_cols = [c for c in out.columns if c not in ignore_cols]
        is_dup = out.duplicated(subset=subset_cols, keep="first")

    # 3. Assign single disposition per row (priority order)
    disposition = pd.Series("accepted", index=out.index)
    reason = pd.Series("", index=out.index)

    disposition.loc[is_dup] = "duplicate"
    reason.loc[is_dup] = "duplicate_record"

    disposition.loc[is_test] = "test_row"
    reason.loc[is_test] = "matched_test_keyword"

    out["disposition"] = disposition
    out["disposition_reason"] = reason

    # 4. Reconcile raw rows against dispositions per source file
    group_col = "source_file" if "source_file" in out.columns else None
    if group_col:
        counts = (
            out.groupby([group_col, "disposition"])
            .size()
            .unstack(fill_value=0)
            .reset_index()
        )
        counts["raw_rows"] = counts.drop(columns=[group_col]).sum(axis=1)
    else:
        summary = out["disposition"].value_counts().to_dict()
        summary["raw_rows"] = len(out)
        counts = pd.DataFrame([summary])

    for col in ("accepted", "duplicate", "test_row"):
        if col not in counts.columns:
            counts[col] = 0

    counts["reconciled_ok"] = counts["raw_rows"] == (
        counts["accepted"] + counts["duplicate"] + counts["test_row"]
    )
    return out, counts


def save_validated_to_duckdb(
    validated_df: pd.DataFrame,
    reconciliation_df: pd.DataFrame,
    db_path: str = "data/harvestiq.duckdb",
) -> None:
    """Save validated rows and reconciliation summary to DuckDB."""
    with duckdb.connect(db_path) as con:
        con.register("val_df", validated_df)
        con.execute("CREATE OR REPLACE TABLE validated_transactions AS SELECT * FROM val_df")

        con.register("rec_df", reconciliation_df)
        con.execute("CREATE OR REPLACE TABLE reconciliation_summary AS SELECT * FROM rec_df")


if __name__ == "__main__":

    DB_PATH = "data/harvestiq.duckdb"

    REQUIRED_COLUMNS = [
        "TXN_NO",
        "TXN_DATE",
        "TYPE",
        "PARTY_CODE",
        "PARTY_NAME",
        "MOBILE",
        "VILLAGE",
        "VARIETY",
        "GRADE",
        "QTY",
        "UNIT",
        "RATE",
        "AMOUNT",
        "MARKET",
        "PAY_DATE",
        "REMARKS",
        "FREIGHT",
        "COMMISSION",
        "source_file",
        "raw_row_number"
    ]

    print("Reading raw transactions...")

    with duckdb.connect(DB_PATH, read_only=True) as con:
        df = con.execute(
            "SELECT * FROM raw_transactions"
        ).fetchdf()

    print(f"Total raw rows: {len(df)}")

    print("Running validation...")

    validated_df, reconciliation_df = validate_transactions(
        df,
        required_columns=REQUIRED_COLUMNS
    )

    save_validated_to_duckdb(
        validated_df,
        reconciliation_df,
        DB_PATH
    )

    print("\nVALIDATION COMPLETED")
    print(f"Total rows: {len(validated_df)}")

    print("\nDisposition summary:")
    print(validated_df["disposition"].value_counts().to_string())

    print("\nReconciliation:")
    print(reconciliation_df.to_string(index=False))

    print("\nSaved tables:")
    print("- validated_transactions")
    print("- reconciliation_summary")
