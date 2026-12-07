"""Run the complete Python cleaning, analysis, reporting and export pipeline."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from data_cleaning import clean_expenses, validate_budgets
from expense_analysis import (
    budget_comparison,
    category_summary,
    make_charts,
    monthly_summary,
    payment_summary,
)
from oracle_export import export_oracle_inserts


def _write_data_quality_report(
    path: Path, quality: dict[str, int], cleaned: pd.DataFrame
) -> None:
    start = cleaned["TransactionDate"].min().date().isoformat() if not cleaned.empty else "N/A"
    end = cleaned["TransactionDate"].max().date().isoformat() if not cleaned.empty else "N/A"
    text = f"""# Data-quality report

## Dataset scope

- Source: synthetic academic sample in data/raw/expenses.csv
- Rows read: {quality['RowsRead']}
- Rows retained: {quality['RowsCleaned']}
- Rows excluded for invalid or duplicate data: {quality['RowsExcluded']}
- Valid date range: {start} to {end}
- Source blank categories: {quality['UncategorisedBeforeRules']}
- Blank categories assigned by description rule: {quality['CategorisedByDescriptionRule']}
- Transactions assigned to Other after an unmatched description: {quality['DefaultedToOther']}

## Validation checks

| Check | Result |
|---|---:|
| Duplicate transaction ID rows | {quality['DuplicateTransactionIDs']} |
| Invalid date rows | {quality['InvalidDateRows']} |
| Non-numeric amount rows | {quality['InvalidAmountRows']} |
| Zero or negative amount rows | {quality['NegativeOrZeroAmountRows']} |
| Invalid transaction type rows | {quality['InvalidTransactionTypeRows']} |
| Rows missing another required field | {quality['MissingRequiredFieldRows']} |
| Invalid nonblank category labels | {quality['InvalidCategoryRows']} |
| Transactions on the first or last day of a month | {quality['BoundaryDateRows']} |
| Expense transactions | {quality['ExpenseRows']} |
| Refund transactions | {quality['RefundRows']} |

## Handling rules

- Invalid dates, non-numeric amounts, non-positive amounts, invalid transaction types, duplicate IDs after the first row, and rows missing required fields are excluded and counted.
- Refund rows store a positive amount. Analysis subtracts that amount from spending.
- A blank category is inferred from transparent description keywords. An unmatched description is assigned to Other.
- The synthetic source has no invalid rows or duplicate IDs. The invalid-data rules are separately covered by automated tests.
- The dataset is deterministic and represents no real person or consumer population.
"""
    path.write_text(text, encoding="utf-8")


def _write_insights(
    path: Path,
    monthly: pd.DataFrame,
    categories: pd.DataFrame,
    payments: pd.DataFrame,
    comparison: pd.DataFrame,
) -> None:
    total_net = float(monthly["NetSpending"].sum()) if not monthly.empty else 0.0
    highest_category = categories.iloc[0] if not categories.empty else None
    highest_month = monthly.loc[monthly["NetSpending"].idxmax()] if not monthly.empty else None
    breached = comparison[comparison["BudgetStatus"].eq("Breached")]
    breached_categories = (
        breached.groupby("Category")["Month"].nunique().sort_values(ascending=False)
        if not breached.empty
        else pd.Series(dtype=int)
    )
    top_payment = payments.iloc[0] if not payments.empty else None
    if len(monthly) > 1:
        first = monthly.iloc[0]
        last = monthly.iloc[-1]
        change = float(last["NetSpending"] - first["NetSpending"])
        change_pct = change / float(first["NetSpending"]) * 100 if first["NetSpending"] else 0.0
        trend_text = (
            f"Net spending moved from ₹{first['NetSpending']:,.2f} in {first['Month']} "
            f"to ₹{last['NetSpending']:,.2f} in {last['Month']}, a change of "
            f"₹{change:,.2f} ({change_pct:+.1f}%)."
        )
    else:
        trend_text = "There is not enough monthly history to compare periods."

    category_breach_text = (
        ", ".join(
            f"{name} ({count} {'month' if count == 1 else 'months'})"
            for name, count in breached_categories.items()
        )
        if not breached_categories.empty
        else "No category-month budget breaches"
    )
    lines = [
        "# Sample-data insights",
        "",
        "These observations describe only the generated academic sample. They do not describe real-world consumer behaviour.",
        "",
        "## Findings",
        "",
        (
            f"- {highest_category['Category']} has the highest net spending at "
            f"₹{highest_category['NetSpending']:,.2f}, or {highest_category['NetSpendSharePct']:.1f}% "
            f"of ₹{total_net:,.2f} total net spending."
            if highest_category is not None
            else "- No category totals are available."
        ),
        (
            f"- {highest_month['Month']} has the highest monthly net spending at "
            f"₹{highest_month['NetSpending']:,.2f}."
            if highest_month is not None
            else "- No monthly totals are available."
        ),
        f"- Budget breaches occur in these categories: {category_breach_text}.",
        (
            f"- {top_payment['PaymentMethod']} has the highest net spending by payment method "
            f"at ₹{top_payment['NetSpending']:,.2f} across {int(top_payment['TransactionCount'])} transactions."
            if top_payment is not None
            else "- No payment-method totals are available."
        ),
        f"- {trend_text}",
        "",
        "## Reading the results",
        "",
        f"- Gross expense transactions total ₹{monthly['GrossExpenses'].sum():,.2f}.",
        f"- Refunds total ₹{monthly['Refunds'].sum():,.2f} and reduce net spending to ₹{total_net:,.2f}.",
        f"- {int((comparison['BudgetStatus'] == 'Breached').sum())} of {len(comparison)} category-month budget rows are above budget.",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _write_validation_report(
    path: Path,
    raw: pd.DataFrame,
    cleaned: pd.DataFrame,
    monthly: pd.DataFrame,
    categories: pd.DataFrame,
    comparison: pd.DataFrame,
    quality: dict[str, int],
) -> None:
    raw_amount = pd.to_numeric(raw["Amount"], errors="coerce")
    raw_type = raw["TransactionType"].astype("string").str.casefold()
    source_expenses = float(raw_amount.where(raw_type.eq("expense"), 0).sum())
    source_refunds = float(raw_amount.where(raw_type.eq("refund"), 0).sum())
    python_expenses = float(monthly["GrossExpenses"].sum())
    python_refunds = float(monthly["Refunds"].sum())
    source_net = round(source_expenses - source_refunds, 2)
    python_net = round(float(monthly["NetSpending"].sum()), 2)
    category_net = round(float(categories["NetSpending"].sum()), 2)
    source_rows = len(raw)
    python_rows = int(cleaned["TransactionID"].nunique())
    tie_rows = source_rows == python_rows
    tie_gross = round(source_expenses, 2) == round(python_expenses, 2)
    tie_refunds = round(source_refunds, 2) == round(python_refunds, 2)
    tie_net = source_net == python_net == category_net
    python_pass = tie_rows and tie_gross and tie_refunds and tie_net
    breached = int(comparison["BudgetStatus"].eq("Breached").sum())

    lines = [
        "# Reconciliation and validation report",
        "",
        "## Python versus source CSV",
        "",
        "| Measure | Source CSV | Python output | Result |",
        "|---|---:|---:|---|",
        f"| Transaction rows | {source_rows} | {python_rows} | {'PASS' if tie_rows else 'FAIL'} |",
        f"| Gross expenses | ₹{source_expenses:,.2f} | ₹{python_expenses:,.2f} | {'PASS' if tie_gross else 'FAIL'} |",
        f"| Refunds | ₹{source_refunds:,.2f} | ₹{python_refunds:,.2f} | {'PASS' if tie_refunds else 'FAIL'} |",
        f"| Net spending | ₹{source_net:,.2f} | ₹{python_net:,.2f} | {'PASS' if tie_net else 'FAIL'} |",
        f"| Category net total | — | ₹{category_net:,.2f} | {'PASS' if tie_net else 'FAIL'} |",
        "",
        f"Python reconciliation status: **{'PASS' if python_pass else 'FAIL'}**.",
        "",
        "## Required boundary and refund checks",
        "",
        f"- First or last day of month: {quality['BoundaryDateRows']} source transactions retained.",
        f"- Refund transactions: {quality['RefundRows']} rows reduce net spending by ₹{python_refunds:,.2f}.",
        f"- Budget breaches in the generated sample: {breached} category-month rows.",
        "- Automated tests cover uncategorised transactions, refunds, month boundaries, empty input, duplicates, zero and missing budgets, invalid dates, negative amounts, exact-budget equality, and invalid transaction types.",
        "",
        "## External-tool reconciliation",
        "",
        "- Oracle FreeSQL accepted a read-only SELECT, but rejected CREATE TABLE with ORA-01031 (insufficient privileges). It then requested sign-in to save changes. No project tables, inserts, views, or procedure tests ran, and no Oracle data totals are claimed.",
        "- Power BI Desktop was absent. The official Microsoft Store page was reachable, but the browser security review blocked opening the Store app. No installation or PBIX refresh is claimed.",
        "- The SQL and Power BI scripts use the same cleaned transaction data and the same sign convention. Run the provided report queries after loading the data to complete those environment-specific checks.",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run(project_root: Path | None = None) -> dict[str, object]:
    root = project_root or Path(__file__).resolve().parents[1]
    raw_path = root / "data" / "raw" / "expenses.csv"
    budget_path = root / "data" / "raw" / "monthly_budgets.csv"
    if not raw_path.exists() or not budget_path.exists():
        raise FileNotFoundError(
            "Raw CSV files are missing. Run python python/generate_sample_data.py first."
        )

    raw = pd.read_csv(raw_path)
    raw_budgets = pd.read_csv(budget_path)
    budgets = validate_budgets(raw_budgets)
    cleaned, quality = clean_expenses(raw)
    monthly = monthly_summary(cleaned)
    categories = category_summary(cleaned)
    comparison = budget_comparison(cleaned, budgets)
    payments = payment_summary(cleaned)

    processed_dir = root / "data" / "processed"
    processed_dir.mkdir(parents=True, exist_ok=True)
    cleaned.to_csv(processed_dir / "cleaned_expenses.csv", index=False, date_format="%Y-%m-%d")

    monthly_budget = comparison.groupby("Month", as_index=False).agg(
        TotalBudget=("BudgetAmount", "sum"),
        BudgetRemaining=("BudgetRemaining", "sum"),
        BreachCount=("BudgetStatus", lambda values: int(values.eq("Breached").sum())),
    )
    monthly = monthly.merge(monthly_budget, on="Month", how="left")
    monthly.to_csv(processed_dir / "monthly_summary.csv", index=False)
    categories.to_csv(processed_dir / "category_summary.csv", index=False)
    comparison.to_csv(processed_dir / "budget_comparison.csv", index=False)
    payments.to_csv(processed_dir / "payment_method_summary.csv", index=False)

    category_names = sorted(set(cleaned["Category"]) | set(budgets["Category"]))
    pd.DataFrame({"Category": category_names}).to_csv(processed_dir / "dim_categories.csv", index=False)
    month_names = sorted(set(cleaned["Month"]) | set(budgets["Month"]))
    month_dim = pd.DataFrame({"Month": month_names})
    month_dim["MonthStart"] = pd.to_datetime(month_dim["Month"] + "-01")
    month_dim["MonthLabel"] = month_dim["MonthStart"].dt.strftime("%b %Y")
    month_dim["Year"] = month_dim["MonthStart"].dt.year
    month_dim["MonthNumber"] = month_dim["MonthStart"].dt.month
    month_dim.to_csv(processed_dir / "dim_months.csv", index=False, date_format="%Y-%m-%d")

    pbi_expenses = cleaned.copy()
    pbi_expenses["MonthStart"] = pd.to_datetime(pbi_expenses["Month"] + "-01")
    pbi_expenses.to_csv(processed_dir / "pbi_expenses.csv", index=False, date_format="%Y-%m-%d")
    pbi_budgets = budgets.copy()
    pbi_budgets["MonthStart"] = pd.to_datetime(pbi_budgets["Month"] + "-01")
    pbi_budgets.to_csv(processed_dir / "pbi_budgets.csv", index=False, date_format="%Y-%m-%d")

    report_dir = root / "reports"
    report_dir.mkdir(parents=True, exist_ok=True)
    _write_data_quality_report(report_dir / "data_quality_report.md", quality, cleaned)
    _write_insights(report_dir / "analysis_insights.md", monthly, categories, payments, comparison)
    _write_validation_report(
        report_dir / "validation_report.md", raw, cleaned, monthly, categories, comparison, quality
    )
    (report_dir / "data_quality_report.json").write_text(
        json.dumps(quality, indent=2), encoding="utf-8"
    )

    chart_paths = make_charts(monthly, categories, comparison, payments, report_dir / "charts")
    sql_path = export_oracle_inserts(cleaned, raw_budgets, root / "sql" / "02_insert_data.sql")

    return {
        "rows_read": len(raw),
        "rows_cleaned": len(cleaned),
        "gross_expenses": round(float(monthly["GrossExpenses"].sum()), 2),
        "refunds": round(float(monthly["Refunds"].sum()), 2),
        "net_spending": round(float(monthly["NetSpending"].sum()), 2),
        "budget_breaches": int(comparison["BudgetStatus"].eq("Breached").sum()),
        "charts": [str(path) for path in chart_paths],
        "sql_insert_script": str(sql_path),
        "quality": quality,
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
