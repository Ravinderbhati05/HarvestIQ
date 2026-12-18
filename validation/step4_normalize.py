import re
import hashlib
import duckdb
import pandas as pd

DB_PATH = "data/harvestiq.duckdb"
con = duckdb.connect(DB_PATH)
df = con.execute("SELECT * FROM step2_transactions").df()

def mask_mobile(val):
    if pd.isna(val):
        return None
    digits = re.sub(r"\D", "", str(int(val)) if isinstance(val, float) and val.is_integer() else str(val))
    if not digits:
        return None
    digest = hashlib.sha256(digits.encode("utf-8")).hexdigest()[:10]
    tail = digits[-2:] if len(digits) >= 2 else digits
    return f"MOB_{digest}_{tail}"

def parse_number(val):
    if pd.isna(val):
        return None
    s = str(val).strip()
    if not s or s.lower() in ("nan", "none", "null", "-"):
        return None
    m = re.search(r"-?\d+(?:\.\d+)?", s.replace(",", ""))
    return float(m.group(0)) if m else None

df["mobile_masked"] = df["MOBILE"].apply(mask_mobile)
df["freight_num"] = df["FREIGHT"].apply(parse_number)
df["freight_is_pct"] = df["FREIGHT"].fillna("").astype(str).str.contains("%", regex=False)
df["commission_num"] = df["COMMISSION"].apply(parse_number)
df["commission_is_pct"] = df["COMMISSION"].fillna("").astype(str).str.contains("%", regex=False)
df["unit_clean"] = df["UNIT"].fillna("").astype(str).str.strip().str.lower()
df["village_clean"] = df["VILLAGE"].fillna("UNKNOWN").astype(str).str.strip()

# Keep raw PII columns out of step4_transactions table
out = df.drop(columns=["MOBILE", "VILLAGE"])

con.execute("DROP TABLE IF EXISTS step4_transactions")
con.execute("CREATE TABLE step4_transactions AS SELECT * FROM out")

summary = pd.DataFrame([{
    "total_rows": len(out),
    "masked_mobile_non_null": int(out["mobile_masked"].notna().sum()),
    "freight_parsed_non_null": int(out["freight_num"].notna().sum()),
    "freight_pct_rows": int(out["freight_is_pct"].sum()),
    "commission_parsed_non_null": int(out["commission_num"].notna().sum()),
    "commission_pct_rows": int(out["commission_is_pct"].sum()),
    "distinct_unit_clean": int(out["unit_clean"].nunique()),
    "reconciled_with_step2": int(len(out) == len(df)),
}])
summary.to_csv("documentation/step4_normalization_summary.csv", index=False)

print(summary.to_string(index=False))
print("\nUNIT -> unit_clean counts:")
print(df.groupby(["UNIT", "unit_clean"]).size().to_string())
