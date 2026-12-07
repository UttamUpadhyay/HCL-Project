# Database design

## Tables

### CATEGORIES

One row per supported spending category. CATEGORY_ID is the primary key and CATEGORY_NAME is unique.

### EXPENSES

One row per cleaned expense or refund. TRANSACTION_ID is the primary key. CATEGORY_ID references CATEGORIES. The positive AMOUNT is paired with TRANSACTION_TYPE, which accepts EXPENSE or REFUND.

### MONTHLY_BUDGETS

One row per month and category. BUDGET_ID is the primary key. CATEGORY_ID references CATEGORIES. MONTH_START stores the first day of the month. A unique month-category constraint prevents duplicate budgets. Zero is valid for edge-case testing, while negative budgets are rejected.

## Relationships

- CATEGORIES has a one-to-many relationship with EXPENSES.
- CATEGORIES has a one-to-many relationship with MONTHLY_BUDGETS.
- MONTHLY_BUDGETS has a unique month-category key.

Monthly spending is calculated by truncating transaction dates to the first day of their month. Refunds have a negative effect in SQL aggregation while their stored amount remains positive.

## Integrity controls

Primary keys prevent duplicate row identifiers. Foreign keys ensure known categories. Check constraints enforce positive transaction amounts, valid transaction types, non-negative budget values, and first-of-month budget dates. A unique constraint prevents more than one budget for a category in a month.

See sql/01_create_tables.sql and documentation/er_diagram.md.
