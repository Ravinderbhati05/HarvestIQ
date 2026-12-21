# HarvestIQ Week 2 Documentation

## 1. Raw File Loading and Integrity

- Loaded 12 monthly transaction CSV files.
- Total original rows: 1,555.
- Original raw files were preserved unchanged.
- SHA-256 checksums are recorded in `documentation/raw_checksums_week2.csv`.
- Checksum verification was performed using PowerShell `Get-FileHash -Algorithm SHA256`.
- Verify using:

```powershell
Get-FileHash data\raw\KHAGS_pattis_*.csv -Algorithm SHA256
```

## 2. Row Reconciliation

Final reconciliation is recorded in `documentation/reconciliation_summary_week2.csv`.

| Category | Rows |
|---|---:|
| Original rows | 1,555 |
| Non-duplicate, non-test rows | 1,496 |
| Duplicate candidates | 45 |
| Test rows | 14 |

All 12 monthly files have `reconciled_ok = True`.

Duplicate candidates are flagged for review and are not automatically confirmed as duplicate transactions.

## 3. Step 2 Disposition Summary

Recorded in `documentation/step2_disposition_summary.csv`.

| Disposition | Rows |
|---|---:|
| Loaded | 1,175 |
| Loaded with stated correction | 212 |
| Set aside with a written reason | 168 |
| Total | 1,555 |

The 168 set-aside rows include:
- 109 rows with missing required fields.
- 45 duplicate candidates.
- 14 test-row candidates.

The 212 date corrections standardized `TXN_DATE` from DD-MMM-YY to DD-MM-YYYY.

## 4. Column Validation

- Column-level checks are recorded in `documentation/step3_column_checks.csv`.
- Checks include missing values, blank strings, distinct values and numeric ranges where applicable.
- Missing optional values are recorded for review rather than automatically treated as errors.

## 5. Step 4 Quantity Normalization

Quantities were standardized to kilograms in `step4_transactions`.

Conversion rules, based on the BRD:

- 1 Box = 24 kg
- 1 Crate = 20 kg
- 1 Kg = 1 kg

Final clean table:
- Total rows: 1,387.
- Standard unit: kg.
- Total standardized quantity: 2,111,280 kg.

Summary recorded in `documentation/step4_normalization_summary.csv`.

## 6. Personal Information Protection

- `PARTY_NAME`, `MOBILE` and `VILLAGE` were removed from the Step 4 clean output.
- Existing `PARTY_CODE` values were preserved as party codes.
- Automatically generated farmer IDs were not created because no farmer/member master list was available.
- Personal information remains restricted to the original raw files.

## 7. Known Data Limitations

- Duplicate candidates require manual review before deletion or exclusion is finalized.
- Missing required fields are documented in Step 2.
- Party codes cannot consistently be treated as individual farmer identifiers.
- Missing optional fields require interpretation according to business rules.

## 8. Week 2 Evidence Files

- `documentation/raw_checksums_week2.csv`
- `documentation/reconciliation_summary_week2.csv`
- `documentation/step2_disposition_summary.csv`
- `documentation/step3_column_checks.csv`
- `documentation/step4_normalization_summary.csv`

Validation scripts are maintained in the `validation/` directory.
