"""Validation and transparent rule-based cleaning for expense records."""

from __future__ import annotations

from collections import Counter
from typing import Any

import pandas as pd


REQUIRED_COLUMNS = [
    "TransactionID",
    "TransactionDate",
    "Description",
    "Amount",
    "Category",
    "PaymentMethod",
    "TransactionType",
    "Notes",
]

CATEGORIES = [
    "Food",
    "Groceries",
    "Transport",
    "Shopping",
    "Education",
    "Entertainment",
    "Healthcare",
    "Bills",
    "Travel",
    "Other",
]

CATEGORY_KEYWORDS = {
    "Food": ("cafe", "coffee", "restaurant", "canteen", "dosa", "breakfast", "lunch", "dinner"),
    "Groceries": ("grocery", "groceries", "supermarket", "vegetable", "milk"),
    "Transport": ("metro", "bus", "cab", "fuel", "auto rickshaw", "train ticket"),
    "Shopping": ("apparel", "household", "footwear", "electronics", "online order"),
    "Education": ("textbook", "course", "study material", "exam", "registration"),
    "Entertainment": ("movie", "music", "streaming", "game"),
    "Healthcare": ("pharmacy", "medicine", "clinic", "dental", "health"),
    "Bills": ("electricity", "internet", "mobile bill", "water bill"),
    "Travel": ("hotel", "flight", "weekend trip", "intercity"),
    "Other": ("stationery", "contribution", "gift", "tailoring", "donation"),
}

CLEAN_COLUMNS = REQUIRED_COLUMNS + [
    "OriginalCategory",
    "CategorisationMethod",
    "Month",
    "MonthStart",
]


def categorize_transaction(description: Any, category: Any) -> tuple[str, str]:
    """Keep valid source categories; infer blanks from description; otherwise use Other."""
    original = "" if pd.isna(category) else str(category).strip()
    category_lookup = {name.casefold(): name for name in CATEGORIES}
    if original.casefold() in category_lookup:
        return category_lookup[original.casefold()], "Provided"

    text = "" if pd.isna(description) else str(description).casefold()
    for category_name, keywords in CATEGORY_KEYWORDS.items():
        if any(keyword in text for keyword in keywords):
            method = "Description rule" if not original else "Invalid category mapped by description rule"
            return category_name, method
    method = "Unmatched description defaulted to Other"
    if original:
        method = "Invalid category defaulted to Other"
    return "Other", method


def _empty_clean_frame() -> pd.DataFrame:
    return pd.DataFrame(columns=CLEAN_COLUMNS)


def clean_expenses(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    """Validate, drop invalid rows with counts, and fill categories using explicit rules.

    Amounts must be positive magnitudes for both Expense and Refund rows. A Refund's
    negative effect is applied in analysis, not by changing the source Amount.
    """
    empty_report = {
        "RowsRead": 0,
        "RowsCleaned": 0,
        "DuplicateTransactionIDs": 0,
        "InvalidDateRows": 0,
        "InvalidAmountRows": 0,
        "NegativeOrZeroAmountRows": 0,
        "InvalidTransactionTypeRows": 0,
        "MissingRequiredFieldRows": 0,
        "InvalidCategoryRows": 0,
        "UncategorisedBeforeRules": 0,
        "CategorisedByDescriptionRule": 0,
        "DefaultedToOther": 0,
        "RowsExcluded": 0,
        "BoundaryDateRows": 0,
        "RefundRows": 0,
        "ExpenseRows": 0,
    }
    if raw.empty and len(raw.columns) == 0:
        return _empty_clean_frame(), empty_report

    missing_columns = [column for column in REQUIRED_COLUMNS if column not in raw.columns]
    if missing_columns:
        raise ValueError(f"Missing required columns: {', '.join(missing_columns)}")

    frame = raw[REQUIRED_COLUMNS].copy()
    report = empty_report.copy()
    report["RowsRead"] = int(len(frame))
    frame["OriginalCategory"] = frame["Category"]
    frame["_parsed_date"] = pd.to_datetime(frame["TransactionDate"], errors="coerce", format="mixed")
    frame["_parsed_amount"] = pd.to_numeric(frame["Amount"], errors="coerce")
    frame["_normalized_type"] = frame["TransactionType"].astype("string").str.strip().str.casefold()

    duplicate_mask = frame["TransactionID"].duplicated(keep="first")
    invalid_date = frame["_parsed_date"].isna()
    invalid_amount = frame["_parsed_amount"].isna()
    nonpositive_amount = frame["_parsed_amount"].le(0).fillna(False)
    invalid_type = ~frame["_normalized_type"].isin(["expense", "refund"])
    missing_fields = (
        frame["TransactionID"].isna()
        | frame["Description"].isna()
        | frame["Description"].astype("string").str.strip().eq("").fillna(True)
        | frame["PaymentMethod"].isna()
        | frame["PaymentMethod"].astype("string").str.strip().eq("").fillna(True)
    )
    excluded = duplicate_mask | invalid_date | invalid_amount | nonpositive_amount | invalid_type | missing_fields

    report["DuplicateTransactionIDs"] = int(duplicate_mask.sum())
    report["InvalidDateRows"] = int(invalid_date.sum())
    report["InvalidAmountRows"] = int(invalid_amount.sum())
    report["NegativeOrZeroAmountRows"] = int(nonpositive_amount.sum())
    report["InvalidTransactionTypeRows"] = int(invalid_type.sum())
    report["MissingRequiredFieldRows"] = int(missing_fields.sum())
    report["RowsExcluded"] = int(excluded.sum())

    frame = frame.loc[~excluded].copy()
    frame["TransactionDate"] = frame["_parsed_date"].dt.normalize()
    frame["Amount"] = frame["_parsed_amount"].round(2)
    frame["TransactionType"] = frame["_normalized_type"].map({"expense": "Expense", "refund": "Refund"})
    frame["PaymentMethod"] = frame["PaymentMethod"].astype("string").str.strip()
    frame["Description"] = frame["Description"].astype("string").str.strip()
    frame["Notes"] = frame["Notes"].fillna("").astype("string").str.strip()

    original_category_text = frame["OriginalCategory"].fillna("").astype("string").str.strip()
    report["UncategorisedBeforeRules"] = int(original_category_text.eq("").sum())
    known = {name.casefold() for name in CATEGORIES}
    report["InvalidCategoryRows"] = int(
        (~original_category_text.eq("") & ~original_category_text.str.casefold().isin(known)).sum()
    )

    categorised = [
        categorize_transaction(description, category)
        for description, category in zip(frame["Description"], frame["OriginalCategory"])
    ]
    frame["Category"] = [item[0] for item in categorised]
    frame["CategorisationMethod"] = [item[1] for item in categorised]
    report["CategorisedByDescriptionRule"] = int(
        sum(method == "Description rule" for _, method in categorised)
    )
    report["DefaultedToOther"] = int(
        sum("defaulted to Other" in method for _, method in categorised)
    )
    frame["Month"] = frame["TransactionDate"].dt.strftime("%Y-%m")
    frame["MonthStart"] = frame["TransactionDate"].dt.to_period("M").dt.to_timestamp()
    report["BoundaryDateRows"] = int(
        (frame["TransactionDate"].dt.day.eq(1) | frame["TransactionDate"].dt.is_month_end).sum()
    )
    report["RefundRows"] = int(frame["TransactionType"].eq("Refund").sum())
    report["ExpenseRows"] = int(frame["TransactionType"].eq("Expense").sum())
    report["RowsCleaned"] = int(len(frame))

    frame = frame[CLEAN_COLUMNS].reset_index(drop=True)
    return frame, report


def validate_budgets(budgets: pd.DataFrame) -> pd.DataFrame:
    """Return a normalized budget frame or raise an error for invalid inputs."""
    required = ["BudgetID", "Month", "Category", "BudgetAmount"]
    missing = [column for column in required if column not in budgets.columns]
    if missing:
        raise ValueError(f"Missing budget columns: {', '.join(missing)}")
    result = budgets[required].copy()
    result["Month"] = pd.to_datetime(result["Month"], format="%Y-%m", errors="coerce").dt.strftime("%Y-%m")
    result["BudgetAmount"] = pd.to_numeric(result["BudgetAmount"], errors="coerce")
    invalid = (
        result["Month"].isna()
        | result["BudgetAmount"].isna()
        | result["BudgetAmount"].lt(0)
        | result["Category"].isna()
    )
    if invalid.any():
        raise ValueError(f"Found {int(invalid.sum())} invalid budget row(s)")
    if result.duplicated(["Month", "Category"]).any():
        raise ValueError("Budget rows must be unique by Month and Category")
    return result
