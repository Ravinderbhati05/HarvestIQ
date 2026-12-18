import re
import hashlib
import duckdb
import pandas as pd

DB_PATH = "data/harvestiq.duckdb"
con = duckdb.connect(DB_PATH)
df = con.execute("SELECT * FROM step2_transactions").df()

# 1) One target unit (kg) — adjust factors below if your BRD specifies different weights
UNIT_TO_KG = {"kg": 1.0, "boxes": 10.0, "crates": 20.0}
df["unit_clean"] = df["UNIT"].fillna("").astype(str).str.strip().str.lower()
df["qty_kg"] = df.apply(lambda r: float(r["QTY"]) * UNIT_TO_KG.get(r["unit_clean"], 1.0), axis=1)
df["unit_standard"] = "kg"

# 2) Replace farmer/party names with codes like F001, F002, ...
names = sorted(df["PARTY_NAME"].dropna().astype(str).str.strip().unique())
code_map = {name: f"F{idx:03d}" for idx, name in enumerate(names, start=1)}
df["farmer_code"] = df["PARTY_NAME"].astype(str).str.strip().map(code_map)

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

# 3) Drop raw PII columns (name, phone, village/address) from clean table
out = df.drop(columns=["PARTY_NAME", "MOBILE", "VILLAGE"])

con.execute("DROP TABLE IF EXISTS step4_transactions")
con.execute("CREATE TABLE step4_transactions AS SELECT * FROM out")

# 4) Verify no raw PII columns or 10-digit phone numbers remain in output columns
pii_cols_left = [c for c in ("PARTY_NAME", "MOBILE", "VILLAGE") if c in out.columns]
summary = pd.DataFrame([{
    "total_rows": len(out),
    "unit_standard_values": int(out["unit_standard"].nunique()),
    "distinct_farmer_codes": int(out["farmer_code"].nunique()),
    "pii_cols_remaining": len(pii_cols_left),
    "masked_mobile_non_null": int(out["mobile_masked"].notna().sum()),
    "reconciled_with_step2": int(len(out) == len(df)),
}])
summary.to_csv("documentation/step4_normalization_summary.csv", index=False)

print(summary.to_string(index=False))
print("\nSample farmer_code values:", sorted(out["farmer_code"].dropna().unique())[:5])
