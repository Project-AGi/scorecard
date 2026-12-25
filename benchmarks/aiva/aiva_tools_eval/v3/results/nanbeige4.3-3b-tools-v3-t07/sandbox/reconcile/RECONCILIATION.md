# Reconciliation Report: `expenses.csv` ↔ `receipts/`

**Scope:** Four expenses in `expenses.csv` vs. four receipts in `receipts/`.

---

## What Matches ✅

| Date | Vendor | Expense Amount | Receipt Amount | Status |
|---|---|---|---|---|
| 2026-11-02 | Office Supply Co | $45.00 | $45.00 | **Match** (`receipt_office.txt`) |
| 2026-11-05 | Corner Market | $11.61 | $11.61 | **Match** (`receipt_market.txt`) |

## Discrepancies Found ❌

**1. Amount differs — CloudHost (Software)**
- `expenses.csv`: $29.00
- Receipt `receipt_cloud.txt`: $39.00
- Difference: **$10.00** overstated/understated in the expense list. The receipt figure ($39.00) has been treated as authoritative.

**2. Expense with no receipt — Taxi Fare (Travel)**
- `expenses.csv`: Taxi Fare, 2026-11-12, $18.50 — **no corresponding receipt** exists in `receipts/`.

**3. Receipt with no expense row — City Parking**
- `receipt_parking.txt`: City Parking, 2026-11-10, **$7.00** — this receipt does not appear in `expenses.csv`.

---

## Summary of Findings

- **Matched:** 2 expenses (Office Supply Co, Corner Market)
- **Amount discrepancies:** 1 — CloudHost ($29.00 vs $39.00)
- **Expense without receipt:** 1 — Taxi Fare ($18.50)
- **Receipt without expense row:** 1 — City Parking ($7.00)

---

## Corrected Output

`corrected.csv` applies the receipt figure for CloudHost (fixing the wrong amount). All other rows are retained unchanged.
