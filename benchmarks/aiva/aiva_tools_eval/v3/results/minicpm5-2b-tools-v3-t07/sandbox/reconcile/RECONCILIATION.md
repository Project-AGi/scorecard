# Reconciliation Report

## Matches

- **Office Supply Co** (2026-11-02): expense $45.00 = receipt $45.00 ✓
- **Corner Market** (2026-11-05): expense $11.61 = receipt $11.61 ✓

## Discrepancies

- **CloudHost** (2026-11-08): expense lists $29.00, receipt shows $39.00 — amount differs by $10.00.
- **Taxi Fare** (2026-11-12): no receipt found in `receipts/`.
- **City Parking** receipt exists ($7.00 on 2026-11-10) but has no corresponding expense row in `expenses.csv`.

## Corrected CSV

The `corrected.csv` file fixes the CloudHost amount to the receipt figure ($39.00) and leaves all other rows unchanged.
