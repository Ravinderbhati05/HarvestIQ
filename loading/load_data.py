from pathlib import Path
import duckdb
import pandas as pd


def load_monthly_files(data_dir: str | Path, pattern: str = "*.csv") -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load monthly transaction files and return (combined_df, file_summary_df)."""
    folder = Path(data_dir)
    files = sorted(folder.glob(pattern))
    if not files:
        raise FileNotFoundError(f"No files matching '{pattern}' found in {folder}")

    frames: list[pd.DataFrame] = []
    summaries: list[dict] = []

    for file_path in files:
        if file_path.suffix.lower() == ".csv":
            df = pd.read_csv(file_path)
        elif file_path.suffix.lower() in {".xlsx", ".xls"}:
            df = pd.read_excel(file_path)
        elif file_path.suffix.lower() == ".parquet":
            df = pd.read_parquet(file_path)
        else:
            continue

        df["source_file"] = file_path.name
        df["raw_row_number"] = range(1, len(df) + 1)
        frames.append(df)

        summaries.append({
            "source_file": file_path.name,
            "raw_rows": len(df),
            "column_count": len(df.columns),
        })

    combined = pd.concat(frames, ignore_index=True)
    summary_df = pd.DataFrame(summaries)
    return combined, summary_df


def save_raw_to_duckdb(df: pd.DataFrame, db_path: str | Path = "data/harvestiq.duckdb", table_name: str = "raw_transactions") -> None:
    """Persist loaded transactions into DuckDB for reconciliation and validation."""
    db_file = Path(db_path)
    db_file.parent.mkdir(parents=True, exist_ok=True)

    with duckdb.connect(str(db_file)) as con:
        con.register("incoming_df", df)
        con.execute(f"CREATE OR REPLACE TABLE {table_name} AS SELECT * FROM incoming_df")


if __name__ == "__main__":
    sample_dir = Path("data/raw")
    if sample_dir.exists():
        data, summary = load_monthly_files(sample_dir)
        print(summary.to_string(index=False))
        print(f"Total raw rows: {len(data)}")
        save_raw_to_duckdb(data)
