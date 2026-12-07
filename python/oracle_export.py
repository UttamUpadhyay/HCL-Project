"""Create a portable Oracle INSERT script from the processed CSV files."""

from __future__ import annotations

from pathlib import Path

import pandas as pd


def _sql_text(value: object) -> str:
    if pd.isna(value) or str(value) == "":
        return "NULL"
    return "'" + str(value).replace("'", "''") + "'"


def export_oracle_inserts(
    expenses: pd.DataFrame,
    budgets: pd.DataFrame,
    output_path: Path,
) -> Path:
    """Write INSERT statements in dependency order for SQL Developer or SQL*Plus."""
    categories = sorted(set(expenses["Category"].dropna()) | set(budgets["Category"].dropna()))
    category_ids = {name: index for index, name in enumerate(categories, start=1)}
    statements = [
        "-- Generated from the processed expense file and the raw budget file.",
        "-- Run sql/01_create_tables.sql first, then run this script once.",
        "SET DEFINE OFF",
        "SET SERVEROUTPUT ON",
        "",
    ]
    for category, category_id in category_ids.items():
        statements.append(
            f"INSERT INTO CATEGORIES (CATEGORY_ID, CATEGORY_NAME) VALUES ({category_id}, {_sql_text(category)});"
        )

    for row in expenses.itertuples(index=False):
        tx_date = pd.Timestamp(row.TransactionDate).date().isoformat()
        amount = f"{float(row.Amount):.2f}"
        category_id = category_ids[row.Category]
        statements.append(
            "INSERT INTO EXPENSES "
            "(TRANSACTION_ID, TRANSACTION_DATE, DESCRIPTION, AMOUNT, CATEGORY_ID, "
            "PAYMENT_METHOD, TRANSACTION_TYPE, NOTES) VALUES "
            f"({int(row.TransactionID)}, DATE '{tx_date}', {_sql_text(row.Description)}, {amount}, "
            f"{category_id}, {_sql_text(row.PaymentMethod)}, "
            f"{_sql_text(str(row.TransactionType).upper())}, {_sql_text(row.Notes)});"
        )

    for row in budgets.itertuples(index=False):
        month_start = pd.Period(str(row.Month), freq="M").start_time.date().isoformat()
        amount = f"{float(row.BudgetAmount):.2f}"
        category_id = category_ids[row.Category]
        statements.append(
            "INSERT INTO MONTHLY_BUDGETS "
            "(BUDGET_ID, MONTH_START, CATEGORY_ID, BUDGET_AMOUNT) VALUES "
            f"({int(row.BudgetID)}, DATE '{month_start}', {category_id}, {amount});"
        )

    statements.extend(["", "COMMIT;", ""])
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(statements), encoding="utf-8")
    return output_path
