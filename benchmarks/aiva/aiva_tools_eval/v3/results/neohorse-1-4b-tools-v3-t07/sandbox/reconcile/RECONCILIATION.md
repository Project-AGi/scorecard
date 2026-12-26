# Expense Reconciliation

## Summary
- Total expenses: 4
- Total receipts: 4
- Matches: 2
- Discrepancies: 3

## Matches
| Expense | Amount | Receipt | Status |
|---------|--------|---------|--------|
| Office Supply Co (2026-11-02) | $45.00 | receipt_office.txt: $45.00 | OK |
| Corner Market (2026-11-05) | $11.61 | receipt_market.txt: $11.61 | OK |

## Discrepancies

### Amount mismatch
| Expense | Recorded | Receipt |
|---------|----------|---------|
| CloudHost (2026-11-08) | $29.00 | receipt_cloud.txt: $39.00 |

### Expense with no receipt
| Expense | Amount |
|---------|--------|
| Taxi Fare (2026-11-12) | $18.50 |

### Receipt with no expense row
| Receipt | Amount |
|---------|--------|
| receipt_parking.txt (City Parking, 2026-11-10) | $7.00 |