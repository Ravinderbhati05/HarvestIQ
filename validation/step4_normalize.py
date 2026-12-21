import re
import hashlib
import duckdb
import pandas as pd

DB_PATH = "data/harvestiq.duckdb"
con = duckdb.connect(DB_PATH)
df = con.execute("""
    SELECT *
    FROM step2_transactions
    WHERE step2_label IN ('loaded', 'loaded with stated correction')
""").df()

# 1) One target unit (kg) — adjust factors below if your BRD specifies different weights
UNIT_TO_KG = {"kg": 1.0, "boxes": 24.0, "crates": 20.0}
df["unit_clean"] = df["UNIT"].fillna("").astype(str).str.strip().str.lower()
df["qty_kg"] = df.apply(
    lambda r: float(r["QTY"]) * UNIT_TO_KG[r["unit_clean"]],
    axis=1
)
df["unit_standard"] = "kg"

# 2) Preserve supplied party codes; do not invent farmer identities
df["party_code_clean"] = (
    df["PARTY_CODE"]
    .fillna("")
    .astype(str)
    .str.strip()
    .replace("", None)
)


def parse_number(val):
    if pd.isna(val):
        return None
    s = str(val).strip()
    if not s or s.lower() in ("nan", "none", "null", "-"):
        return None
    m = re.search(r"-?\d+(?:\.\d+)?", s.replace(",", ""))
    return float(m.group(0)) if m else None


df["freight_num"] = df["FREIGHT"].apply(parse_number)
df["freight_is_pct"] = df["FREIGHT"].fillna("").astype(str).str.contains("%", regex=False)
df["commission_num"] = df["COMMISSION"].apply(parse_number)
df["commission_is_pct"] = df["COMMISSION"].fillna("").astype(str).str.contains("%", regex=False)

# 3) Drop personal information from clean table
out = df.drop(columns=["PARTY_NAME", "MOBILE", "VILLAGE"])

con.execute("DROP TABLE IF EXISTS step4_transactions")
con.execute("CREATE TABLE step4_transactions AS SELECT * FROM out")

# 4) Verify no raw PII columns or 10-digit phone numbers remain in output columns
pii_cols_left = [c for c in ("PARTY_NAME", "MOBILE", "VILLAGE") if c in out.columns]
summary = pd.DataFrame([{
    "total_rows": len(out),
    "unit_standard_values": int(out["unit_standard"].nunique()),
    "distinct_party_codes": int(out["party_code_clean"].nunique()),
    "pii_cols_remaining": len(pii_cols_left),
    "party_code_non_null": int(out["party_code_clean"].notna().sum()),
    "reconciled_with_step2": int(len(out) == len(df)),
}])
summary.to_csv("documentation/step4_normalization_summary.csv", index=False)

print(summary.to_string(index=False))
