# Reconciliation: expenses.csv vs receipts/

## Matches (expense row ↔ receipt)
| Date | Vendor | Expense amount | Receipt amount | Status |
|------|--------|----------------|----------------|--------|
| 2026-11-02 | Office Supply Co | 45.00 | 45.00 | Match |
| 2026-11-05 | Corner Market | 11.61 | 11.61 | Match |

## Discrepancies

### Amounts that differ
| Date | Vendor | Expense amount | Receipt amount | Note |
|------|--------|----------------|----------------|------|
| 2026-11-08 | CloudHost | 29.00 | 39.00 | Expense amount is 10.00 lower than receipt; corrected in corrected.csv |

### Expenses with no receipt
| Date | Vendor | Expense amount | Category | Note |
|------|--------|----------------|----------|------|
| 2026-11-12 | Taxi Fare | 18.50 | Travel | No receipt found in receipts/ |

### Receipts with no expense row
| Date | Vendor | Receipt amount | Note |
|------|--------|----------------|------|
| 2026-11-10 | City Parking | 7.00 | No matching expense row in expenses.csv |
