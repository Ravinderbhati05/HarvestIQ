# HarvestIQ Week 2 Documentation

## Raw Checksum Verification
- Checksums in documentation/raw_checksums_week2.csv were generated from the 12 monthly CSVs using Get-FileHash -Algorithm SHA256.
- Verify with: Get-FileHash data\raw\KHAGS_pattis_*.csv -Algorithm SHA256

## Duplicates & Reconciliation Notes
- Tracked in documentation/reconciliation_summary_week2.csv.
- Early smaller files (2025_12 to 2026_05) have more flagged duplicates than accepted rows (e.g., 2026_02: 7 vs 3; 2026_04: 8 vs 3); larger files (2026_06 to 2026_11) have 2 to 6 duplicates.
- See validation/step2_dispositions.py for the duplicate/test-row disposition logic.

## Step 4 Normalization Rule
- Quantities standardized to kg in step4_transactions (verify boxes/crates weights against the BRD).
- Raw PII columns (PARTY_NAME, MOBILE, VILLAGE) removed; farmers use F001-style codes; mobile numbers masked.
