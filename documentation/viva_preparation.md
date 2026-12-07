# Viva preparation

## Short project explanation

This project analyses a synthetic personal expense file covering six months. Python checks the records, fills blank categories with readable keyword rules, calculates monthly and category totals, and compares net spending with budgets. Oracle SQL stores the cleaned expenses and budgets and provides reporting queries. A PL/SQL procedure checks whether one category's net spending is over its monthly budget. Power BI inputs, measures, theme, and dashboard instructions are supplied for the interactive report.

## Why these tools

- Python and pandas make cleaning, grouping, and CSV exports concise and repeatable.
- Matplotlib produces analysis charts without adding a large dashboard framework.
- Oracle SQL demonstrates relational tables, constraints, joins, aggregate queries, and views.
- PL/SQL implements a database-side budget check.
- Power BI is intended for interactive slicers and visual comparison of actual spending and budget.

## Python questions

### How are blank categories filled?

The script searches the description for transparent keywords, such as cafe or coffee for Food and metro or bus for Transport. It uses Other if no category rule matches. The output records whether the category came from the source or a rule.

### Why does a refund have a positive amount?

Amount stores the magnitude of the transaction. TransactionType carries its meaning. Analysis adds an Expense and subtracts a Refund. This keeps source values positive and makes refunds visible for audit.

### How are invalid rows handled?

The script reports and excludes invalid dates, non-numeric or non-positive amounts, invalid transaction types, duplicate IDs after the first row, and missing required fields. It does not guess a valid date or flip a negative amount.

### What does groupby do here?

Groupby partitions rows by a key such as Month or Category. Aggregate functions then calculate transaction count, expenses, refunds, and net spending for each group.

## SQL questions

### Why use three tables?

CATEGORIES stores shared category names once. EXPENSES stores transactions. MONTHLY_BUDGETS stores a monthly amount for one category. Foreign keys link the records and the unique month-category constraint avoids duplicate budgets.

### Why use TRUNC(date, 'MM')?

It converts any transaction date to the first day of that month for a stable monthly grouping key.

### How are refunds included in net spending?

The SQL uses CASE: Expense contributes AMOUNT and Refund contributes negative AMOUNT. The stored refund amount remains positive.

## PL/SQL questions

### What does CHECK_MONTHLY_BUDGET do?

It validates the month and category, finds the category ID and monthly budget, totals expenses minus refunds, then prints WITHIN BUDGET or BREACHED. It prints a useful message for an unknown category or missing budget.

### Why is equality within budget?

The breach rule is net spending greater than budget. Equal amounts have no overspend and are reported as within budget.

## Power BI questions

### What are the dimensions and facts?

DimCategory and DimMonth are dimensions. Expenses and Monthly_Budgets are fact tables. Shared dimensions filter both facts, avoiding a direct fact-to-fact relationship.

### What does Budget Utilisation measure?

It divides net spending by budget. DAX DIVIDE returns blank when the denominator is zero or missing.

### How does a payment slicer affect budgets?

Expenses have payment methods, but budgets do not. The payment slicer filters transaction measures; it should not change the budget total.

## Sample results and limitations

Quote figures from reports/analysis_insights.md and reports/validation_report.md after running the pipeline. Label them as findings from synthetic sample data. Power BI Desktop and an Oracle service were not available during the build, so do not claim those tools were executed or that a PBIX exists.

## Demonstration sequence

1. Open the README and explain the scope.
2. Show raw CSV rows, including blank category and refund examples.
3. Run the Python pipeline and inspect the processed summaries and charts.
4. Explain the table relationships and net spending query.
5. Describe the four PL/SQL test cases.
6. If Power BI Desktop becomes available, finish the pages and confirm the slicers and totals.
7. Close with the sample findings and reconciliation status.
