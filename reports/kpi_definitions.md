# Problem statement and KPI definitions

## Problem statement

People often have expense records spread across descriptions and payment methods. Without consistent categories and a monthly budget comparison, it is harder to identify where money went or which category exceeded its plan. This project creates a small, explainable analytics workflow that cleans a sample transaction file, calculates net spending, checks monthly category budgets, and prepares results for an Oracle reporting model and a Power BI dashboard.

The project demonstrates the workflow with synthetic data. It does not provide personal financial advice and does not infer behaviour beyond the sample.

## KPIs

| KPI | Definition | Unit and interpretation |
|---|---|---|
| Total Transactions | Count of distinct valid TransactionID values, including refunds | Number of retained transaction records |
| Gross Expenses | Sum of Amount where TransactionType is Expense | INR spent before refunds |
| Total Refunds | Sum of positive Amount where TransactionType is Refund | INR returned and reducing spend |
| Net Spending | Gross Expenses minus Total Refunds | INR net outflow |
| Total Budget | Sum of category budgets for the selected month or period | INR planned |
| Budget Remaining | Budget Amount minus Net Spending | Positive means room remains; negative means over budget |
| Budget Utilisation % | Net Spending divided by Budget Amount, multiplied by 100 | Blank when budget is zero or missing |
| Budget Breach Count | Count of month-category pairs where net spending is greater than budget | Equality counts as within budget |
| Category Contribution % | Category net spending divided by total net spending, multiplied by 100 | Sum should be approximately 100% after rounding |

## Financial rules

- Expense adds its positive amount to spending.
- Refund reduces spending by its positive amount.
- Negative or zero transaction amounts are invalid and excluded.
- A budget of zero is permitted for edge-case checking. Positive net spending breaches it; utilisation is undefined.
- Missing budgets have status Missing Budget and are not silently treated as zero.
- All currency values use INR and are rounded to two decimal places in output files.
