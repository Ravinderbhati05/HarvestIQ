import duckdb
import pandas as pd

DB_PATH = "data/harvestiq.duckdb"

con = duckdb.connect(DB_PATH)
df = con.execute("SELECT * FROM step2_transactions").df()

checks = []
for col in df.columns:
    s = df[col]
    null_count = int(s.isna().sum())
    empty_str_count = 0
    if s.dtype == object or str(s.dtype).startswith("string"):
        empty_str_count = int(s.fillna("").astype(str).str.strip().eq("").sum())

    min_val = None
    max_val = None
    neg_count = None
    zero_count = None

    if col in ("QTY", "AMOUNT", "RATE", "TOTAL", "NET_AMOUNT") and pd.api.types.is_numeric_dtype(s):
        num = pd.to_numeric(s, errors="coerce")
        min_val = float(num.min()) if num.notna().any() else None
        max_val = float(num.max()) if num.notna().any() else None
        neg_count = int((num < 0).sum())
        zero_count = int((num == 0).sum())

    checks.append({
        "column_name": col,
        "dtype": str(s.dtype),
        "total_rows": len(df),
        "null_count": null_count,
        "empty_str_count": empty_str_count,
        "distinct_count": int(s.nunique(dropna=True)),
        "min_val": min_val,
        "max_val": max_val,
        "neg_count": neg_count,
        "zero_count": zero_count,
    })

report = pd.DataFrame(checks)
con.execute("DROP TABLE IF EXISTS step3_column_checks")
con.execute("CREATE TABLE step3_column_checks AS SELECT * FROM report")
report.to_csv("documentation/step3_column_checks.csv", index=False)

print("Saved documentation/step3_column_checks.csv")
print(report[["column_name", "dtype", "null_count", "empty_str_count", "distinct_count"]].to_string(index=False))

flagged = report[
    (report["null_count"] > 0)
    | (report["empty_str_count"] > 0)
    | (report["neg_count"].fillna(0) > 0)
]
print("\nColumns with nulls, blanks, or negatives:")
print(flagged.to_string(index=False) if len(flagged) else "None")
