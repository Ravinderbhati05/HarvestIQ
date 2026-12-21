import re
import duckdb
import pandas as pd

DB_PATH = "data/harvestiq.duckdb"
TEST_KEYWORDS = ("test", "sample", "dummy", "sandbox", "demo")

con = duckdb.connect(DB_PATH)
df = con.execute("SELECT * FROM validated_transactions").df()

text_cols = [
    c for c in df.select_dtypes(include=["object", "string"]).columns
    if c not in ("disposition", "disposition_reason", "source_file")
]

def find_test_match(row):
    for col in text_cols:
        val = str(row[col]) if pd.notna(row[col]) else ""
        low = val.lower()
        for kw in TEST_KEYWORDS:
            if kw in low:
                return f"{col} matched keyword '{kw}'"
    return None

REQUIRED_COLUMNS = [
    "TXN_NO", "TXN_DATE", "TYPE", "PARTY_CODE",
    "VARIETY", "GRADE", "QTY", "UNIT",
    "RATE", "AMOUNT", "MARKET"
]

def classify_row(row):
    disp = row.get("disposition", "")

    if disp == "duplicate":
        return (
            "set aside with a written reason",
            "Duplicate candidate; requires review."
        )

    if disp == "test_row":
        hit = find_test_match(row)
        return (
            "set aside with a written reason",
            f"Test-row candidate: {hit or 'matched test keyword'}."
        )

    missing = [
        col for col in REQUIRED_COLUMNS
        if pd.isna(row.get(col)) or str(row.get(col)).strip() == ""
    ]

    if missing:
        return (
            "set aside with a written reason",
            "Missing required fields: " + ", ".join(missing)
        )

    notes = []
    txn_date = str(row.get("TXN_DATE", "")).strip()

    if txn_date and re.match(r"^\d{2}-[A-Za-z]{3}-\d{2}$", txn_date):
        notes.append("TXN_DATE format requires standardization")

    for col in text_cols:
        val = row.get(col)
        if pd.notna(val) and isinstance(val, str) and val != val.strip():
            notes.append(f"Whitespace correction in {col}")
            break

    if notes:
        return "loaded with stated correction", "; ".join(notes)

    return "loaded", "Required fields present; no correction recorded."

results = df.apply(classify_row, axis=1)
df["step2_label"] = [r[0] for r in results]
df["step2_reason"] = [r[1] for r in results]

con.execute("DROP TABLE IF EXISTS step2_transactions")
con.execute("CREATE TABLE step2_transactions AS SELECT * FROM df")

summary = (
    df.groupby(["source_file", "step2_label"])
    .size()
    .unstack(fill_value=0)
    .reset_index()
)
for col in ("loaded", "loaded with stated correction", "set aside with a written reason"):
    if col not in summary.columns:
        summary[col] = 0
summary["total_rows"] = (
    summary["loaded"]
    + summary["loaded with stated correction"]
    + summary["set aside with a written reason"]
)
summary.to_csv("documentation/step2_disposition_summary.csv", index=False)

print("Step 2 label counts across all files:")
print(df["step2_label"].value_counts().to_string())
print("\nSaved documentation/step2_disposition_summary.csv")
print("\nSample 'set aside' reasons:")
print(
    df[df["step2_label"] == "set aside with a written reason"][["source_file", "TXN_NO", "step2_reason"]]
    .head(10)
    .to_string(index=False)
)
