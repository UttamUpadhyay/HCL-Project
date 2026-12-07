# User guide

## 1. Create or refresh the sample

Use Python 3.10 or later. From the project directory, install the requirements into a virtual environment. Run python/generate_sample_data.py to create the deterministic expenses and budgets. Run python/main.py to clean the data, calculate outputs, generate charts, and write the Oracle insert script.

If you edit a source CSV, rerun python/main.py to refresh all processed outputs.

## 2. Review the Python outputs

- data/processed/cleaned_expenses.csv contains valid transactions with final categories and month keys.
- data/processed/monthly_summary.csv contains transaction counts, gross expenses, refunds, net spending, budget totals, budget remaining, and breach counts by month.
- data/processed/category_summary.csv contains gross and net totals and contribution percentages.
- data/processed/budget_comparison.csv contains one comparison per month and category.
- reports/data_quality_report.md explains source quality and row handling.
- reports/analysis_insights.md contains calculated observations from this sample.
- reports/charts contains four PNG charts.

## 3. Load Oracle

Use a new Oracle schema. Run the DDL, generated insert file, reporting queries, views, procedure, and PL/SQL test script in the order shown in README.md. Enable DBMS_OUTPUT in the SQL tool to see the budget procedure outcomes.

The test script inserts temporary records in January 2099, checks below/equal/above budget and missing budget behavior, then rolls back those records.

## 4. Finish Power BI

Import the four prepared files listed in powerbi/dashboard_documentation.md. Set data types, create the dimension-to-fact relationships, add DAX measures, apply the theme, and create the documented pages. The guide lists slicer behavior and reconciliation checks.

## 5. Run automated tests

Run python -m pytest -q from the project directory. Tests use small hand-built cases to cover required edge conditions, independently of the 240-row sample.

## 6. Present the project

Start with the problem and financial definitions. Show the generated data and the cleaning report. Run the Python pipeline and inspect its summaries. Explain that refunds reduce net spending. Walk through the Oracle tables and procedure, then show the prepared Power BI model and the outstanding PBIX build step. Finish with sample-only findings and validation results.
