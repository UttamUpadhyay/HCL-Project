# Submission Guide

## Main deliverables

- Power BI Desktop report: `powerbi/Personal_Expense_Dashboard.pbix`
- Project report with genuine dashboard screenshots: `submission/HCL_Personal_Expense_Tracker_Project_Report.pdf`
- Supporting Excel workbook with source, cleaned, summary, budget, and dictionary sheets: `submission/HCL_Project_Supporting_Dataset.xlsx`
- Academic presentation: `presentation/project_presentation.pptx`
- Project instructions and implementation notes: `README.md` and `documentation/`

## Verified status

- Python test suite: **11 passed** on 2026-12-06.
- Reconciled full-data values: 240 transactions; INR 403,014.07 gross expenses; INR 6,778.18 refunds; INR 396,235.89 net spending; INR 430,200.00 budget; 21 budget breaches.
- The genuine PBIX was saved and reopened in Power BI Desktop. All three report pages and KPI/chart content were visible. The Month slicer was tested with February selected and then cleared; the transaction and financial cards changed and returned to full-data values.
- Power BI slicers are provided for Month, Category, and Payment Method. The Category and Payment Method slicers were not separately interaction-tested in the recorded verification.
- Oracle DDL and PL/SQL scripts are included, but execution was blocked: the available Oracle schema returned `ORA-01031` (insufficient privileges) on table creation. No Oracle runtime result is claimed.

## Running the project

From the project folder, activate the existing `.venv`, then run `python python/main.py` to regenerate processed outputs and `python -m pytest -q` to run the tests. Open the PBIX in Power BI Desktop to inspect the interactive report. For Oracle, use an authenticated schema with CREATE TABLE and procedure privileges, then follow the script order in `README.md`.

The dataset is a deterministic synthetic academic sample covering January–June 2026. It does not represent actual consumer spending.
