# Personal Expense Tracker & Budget Dashboard

An end-to-end **Banking & Finance** analytics project built with **Python**, **Oracle SQL / PL/SQL**, **Interactive Web Dashboard**, and **Power BI** artifacts.

## Problem Statement & KPIs

Personal expense records often arrive with inconsistent descriptions, missing categories, refund entries alongside purchases, and month-end boundary dates. This project provides an explainable pipeline that:

1. Generates a reproducible synthetic dataset (`270` transactions, `60` monthly category budgets across **April–September 2026**).
2. Validates and cleans records using transparent keyword rules (`Net Spending = Gross Expenses − Refunds`).
3. Exports Oracle-ready SQL DDL, inserts, analytical views, and a `CHECK_MONTHLY_BUDGET` PL/SQL procedure.
4. Serves an interactive **ExpensePulse** web dashboard with slicers, trend lines, category donut charts, budget breach monitoring, and transaction drill-down, alongside Power BI model inputs, DAX measures, and an Indigo-Emerald theme.


## Project Structure

```text
Personal_Expense_Tracker/
├── data/
│   ├── raw/                  # Synthetic source CSVs (expenses.csv, monthly_budgets.csv)
│   └── processed/            # Cleaned CSVs, dimensions, and Power BI fact tables
├── dashboard/                # Interactive web frontend dashboard (HTML/CSS/JS + Python server)
├── documentation/            # Problem statement, ER diagram, architecture, user & viva guides
├── powerbi/                  # Power BI theme, DAX measures, build guide, and .pbix files
├── presentation/             # Slide deck and demo video assets
├── python/                   # Data generation, cleaning, analysis, chart & Oracle export scripts
├── reports/                  # Data quality report, KPIs, insights, validation & charts
├── sql/                      # Oracle DDL, data load, queries, views & PL/SQL budget check
├── submission/               # Submission report & workbook builders
└── tests/                    # Automated pytest suite
```

## Quick Start

### 1. Set up Python environment

```powershell
python -m venv .venv_py312
.\.venv_py312\Scripts\python.exe -m pip install -r requirements.txt
```

### 2. Generate data, run cleaning & analysis pipeline

```powershell
.\.venv_py312\Scripts\python.exe python/generate_sample_data.py
.\.venv_py312\Scripts\python.exe python/main.py
```

### 3. Run automated tests

```powershell
.\.venv_py312\Scripts\python.exe -m pytest -q
```

### 4. Launch the interactive frontend dashboard

```powershell
.\.venv_py312\Scripts\python.exe dashboard/server.py
```

Then open **http://127.0.0.1:8050** in your browser.

### 5. Oracle SQL & PL/SQL Execution Order

Run the scripts in `sql/` in order against an Oracle schema with `CREATE TABLE`, `CREATE VIEW`, and `CREATE PROCEDURE` privileges:

1. `sql/01_create_tables.sql`
2. `sql/02_insert_data.sql`
3. `sql/03_analysis_queries.sql`
4. `sql/04_create_views.sql`
5. `sql/05_budget_check_procedure.sql`
6. `sql/06_test_budget_check.sql`

## Key Deliverables Checklist

- [x] Problem statement & KPI definitions (`documentation/problem_statement.md`, `reports/kpi_definitions.md`)
- [x] ER diagram (`documentation/er_diagram.md`)
- [x] Python cleaning & analysis scripts (`python/data_cleaning.py`, `python/expense_analysis.py`, `python/main.py`)
- [x] Oracle SQL & PL/SQL scripts (`sql/01_create_tables.sql` – `sql/06_test_budget_check.sql`)
- [x] Interactive Frontend Dashboard (`dashboard/`) & Power BI artifacts (`powerbi/`)
- [x] Data-quality report & insights summary (`reports/data_quality_report.md`, `reports/analysis_insights.md`)
- [x] Automated test suite (`tests/test_analysis.py`)
