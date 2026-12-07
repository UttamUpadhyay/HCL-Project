from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))

from data_cleaning import clean_expenses
from expense_analysis import budget_comparison, monthly_summary


def expense_row(
    transaction_id: int = 1,
    date: str = "2026-01-15",
    amount: float = 100.0,
    category: str = "Food",
    transaction_type: str = "Expense",
    description: str = "Restaurant meal",
) -> dict[str, object]:
    return {
        "TransactionID": transaction_id,
        "TransactionDate": date,
        "Description": description,
        "Amount": amount,
        "Category": category,
        "PaymentMethod": "UPI",
        "TransactionType": transaction_type,
        "Notes": "",
    }


def test_uncategorised_expense_uses_description_rule() -> None:
    raw = pd.DataFrame([expense_row(category="", description="Cafe lunch")])
    cleaned, report = clean_expenses(raw)
    assert cleaned.loc[0, "Category"] == "Food"
    assert cleaned.loc[0, "CategorisationMethod"] == "Description rule"
    assert report["UncategorisedBeforeRules"] == 1
    assert report["CategorisedByDescriptionRule"] == 1


def test_refund_reduces_net_spending() -> None:
    raw = pd.DataFrame(
        [
            expense_row(transaction_id=1, amount=100.0, transaction_type="Expense"),
            expense_row(transaction_id=2, amount=30.0, transaction_type="Refund"),
        ]
    )
    cleaned, _ = clean_expenses(raw)
    summary = monthly_summary(cleaned)
    assert summary.loc[0, "GrossExpenses"] == 100.0
    assert summary.loc[0, "Refunds"] == 30.0
    assert summary.loc[0, "NetSpending"] == 70.0


def test_month_end_and_first_day_belong_to_correct_months() -> None:
    raw = pd.DataFrame(
        [
            expense_row(transaction_id=1, date="2026-01-31"),
            expense_row(transaction_id=2, date="2026-02-01"),
        ]
    )
    cleaned, report = clean_expenses(raw)
    assert cleaned["Month"].tolist() == ["2026-01", "2026-02"]
    assert report["BoundaryDateRows"] == 2


def test_empty_dataset_returns_empty_output_and_zero_counts() -> None:
    raw = pd.DataFrame(columns=[
        "TransactionID", "TransactionDate", "Description", "Amount", "Category",
        "PaymentMethod", "TransactionType", "Notes",
    ])
    cleaned, report = clean_expenses(raw)
    assert cleaned.empty
    assert report["RowsRead"] == 0
    assert report["RowsCleaned"] == 0
    assert monthly_summary(cleaned).empty


def test_duplicate_transaction_id_keeps_first_row() -> None:
    raw = pd.DataFrame(
        [
            expense_row(transaction_id=1, amount=100),
            expense_row(transaction_id=1, amount=200),
        ]
    )
    cleaned, report = clean_expenses(raw)
    assert len(cleaned) == 1
    assert cleaned.loc[0, "Amount"] == 100
    assert report["DuplicateTransactionIDs"] == 1
    assert report["RowsExcluded"] == 1


def test_zero_budget_flags_positive_spending_and_avoids_division_by_zero() -> None:
    cleaned, _ = clean_expenses(pd.DataFrame([expense_row(amount=50)]))
    budgets = pd.DataFrame(
        [{"BudgetID": 1, "Month": "2026-01", "Category": "Food", "BudgetAmount": 0}]
    )
    result = budget_comparison(cleaned, budgets)
    assert result.loc[0, "BudgetStatus"] == "Breached"
    assert result.loc[0, "BudgetRemaining"] == -50
    assert pd.isna(result.loc[0, "BudgetUtilisationPct"])


def test_missing_budget_is_reported_separately_from_breach() -> None:
    cleaned, _ = clean_expenses(pd.DataFrame([expense_row(amount=50)]))
    budgets = pd.DataFrame(columns=["BudgetID", "Month", "Category", "BudgetAmount"])
    result = budget_comparison(cleaned, budgets)
    assert result.loc[0, "BudgetStatus"] == "Missing Budget"
    assert pd.isna(result.loc[0, "BudgetAmount"])


def test_invalid_date_is_counted_and_excluded() -> None:
    raw = pd.DataFrame([expense_row(date="2026-02-30")])
    cleaned, report = clean_expenses(raw)
    assert cleaned.empty
    assert report["InvalidDateRows"] == 1
    assert report["RowsExcluded"] == 1


def test_negative_amount_is_counted_and_not_changed_to_positive() -> None:
    raw = pd.DataFrame([expense_row(amount=-25)])
    cleaned, report = clean_expenses(raw)
    assert cleaned.empty
    assert report["NegativeOrZeroAmountRows"] == 1
    assert report["RowsExcluded"] == 1


def test_exact_budget_equality_is_within_budget() -> None:
    cleaned, _ = clean_expenses(pd.DataFrame([expense_row(amount=100)]))
    budgets = pd.DataFrame(
        [{"BudgetID": 1, "Month": "2026-01", "Category": "Food", "BudgetAmount": 100}]
    )
    result = budget_comparison(cleaned, budgets)
    assert result.loc[0, "BudgetStatus"] == "Within Budget"
    assert result.loc[0, "BudgetRemaining"] == 0
    assert result.loc[0, "BudgetUtilisationPct"] == 100


def test_invalid_transaction_type_is_excluded() -> None:
    raw = pd.DataFrame([expense_row(transaction_type="Transfer")])
    cleaned, report = clean_expenses(raw)
    assert cleaned.empty
    assert report["InvalidTransactionTypeRows"] == 1

