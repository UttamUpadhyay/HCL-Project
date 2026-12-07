# Data-quality report

## Dataset scope

- Source: synthetic academic sample in data/raw/expenses.csv
- Rows read: 270
- Rows retained: 270
- Rows excluded for invalid or duplicate data: 0
- Valid date range: 2026-04-01 to 2026-09-30
- Source blank categories: 9
- Blank categories assigned by description rule: 7
- Transactions assigned to Other after an unmatched description: 2

## Validation checks

| Check | Result |
|---|---:|
| Duplicate transaction ID rows | 0 |
| Invalid date rows | 0 |
| Non-numeric amount rows | 0 |
| Zero or negative amount rows | 0 |
| Invalid transaction type rows | 0 |
| Rows missing another required field | 0 |
| Invalid nonblank category labels | 0 |
| Transactions on the first or last day of a month | 12 |
| Expense transactions | 260 |
| Refund transactions | 10 |

## Handling rules

- Invalid dates, non-numeric amounts, non-positive amounts, invalid transaction types, duplicate IDs after the first row, and rows missing required fields are excluded and counted.
- Refund rows store a positive amount. Analysis subtracts that amount from spending.
- A blank category is inferred from transparent description keywords. An unmatched description is assigned to Other.
- The synthetic source has no invalid rows or duplicate IDs. The invalid-data rules are separately covered by automated tests.
- The dataset is deterministic and represents no real person or consumer population.
