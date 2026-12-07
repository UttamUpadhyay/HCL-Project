"""Create the deterministic synthetic source data used by this project."""

from __future__ import annotations

import calendar
import random
from pathlib import Path

import pandas as pd


SEED = 42
MONTHS = pd.period_range("2026-04", "2026-09", freq="M")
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
PAYMENT_METHODS = ["UPI", "Debit Card", "Credit Card", "Cash"]

DESCRIPTIONS = {
    "Food": [
        "Campus lunch",
        "South Indian breakfast",
        "Coffee shop visit",
        "Family restaurant dinner",
        "Evening cafe snack",
    ],
    "Groceries": [
        "Fresh vegetable market",
        "Monthly supermarket haul",
        "Milk and dairy groceries",
        "Quick grocery delivery",
    ],
    "Transport": [
        "Metro smart card recharge",
        "Monthly city bus pass",
        "Late evening cab ride",
        "Petrol fuel refill",
        "Auto rickshaw fare",
    ],
    "Shopping": [
        "Seasonal apparel order",
        "Kitchen household items",
        "Running footwear purchase",
        "USB electronics hub",
    ],
    "Education": [
        "Semester textbook order",
        "Online certification course",
        "Lab study materials",
        "University exam fee",
    ],
    "Entertainment": [
        "Weekend movie tickets",
        "Music streaming plan",
        "OTT streaming renewal",
        "Indie game purchase",
    ],
    "Healthcare": [
        "Local pharmacy medicines",
        "General clinic check-up",
        "Routine dental visit",
        "First-aid health kit",
    ],
    "Bills": [
        "Home electricity bill",
        "Fiber internet bill",
        "Postpaid mobile bill",
        "Municipal water bill",
    ],
    "Travel": [
        "Intercity express train ticket",
        "Weekend hotel stay",
        "Domestic flight booking",
        "Hill-station weekend trip",
    ],
    "Other": [
        "Notebook stationery pack",
        "Society welfare contribution",
        "Birthday gift wrap",
        "Local tailoring alteration",
    ],
}

AMOUNT_RANGES = {
    "Food": (120, 880),
    "Groceries": (400, 2_350),
    "Transport": (80, 1_350),
    "Shopping": (450, 5_400),
    "Education": (600, 8_200),
    "Entertainment": (150, 2_400),
    "Healthcare": (250, 4_200),
    "Bills": (300, 3_400),
    "Travel": (1_100, 11_500),
    "Other": (120, 1_950),
}

MONTHLY_BUDGETS = {
    "Food": 3_800,
    "Groceries": 5_600,
    "Transport": 4_200,
    "Shopping": 14_000,
    "Education": 7_000,
    "Entertainment": 3_600,
    "Healthcare": 4_000,
    "Bills": 7_800,
    "Travel": 15_500,
    "Other": 4_000,
}


def build_expenses() -> pd.DataFrame:
    """Return 270 plausible, reproducible transactions from Apr to Sep 2026."""
    rng = random.Random(SEED)
    rows: list[dict[str, object]] = []
    transaction_id = 2001
    category_counts = {
        "Food": 7,
        "Groceries": 6,
        "Transport": 7,
        "Shopping": 5,
        "Education": 3,
        "Entertainment": 3,
        "Healthcare": 2,
        "Bills": 5,
        "Travel": 2,
        "Other": 5,
    }
    blank_category_ids = {2012, 2051, 2094, 2138, 2175, 2219, 2254}
    unmatched_blank_ids = {2078, 2196}
    refund_ids = {2019, 2058, 2089, 2124, 2159, 2184, 2207, 2231, 2248, 2265}

    for month in MONTHS:
        year = month.year
        month_number = month.month
        last_day = calendar.monthrange(year, month_number)[1]
        dates = [month.start_time.date(), month.end_time.date()]
        dates.extend(
            pd.Timestamp(year, month_number, rng.randint(2, last_day - 1)).date()
            for _ in range(43)
        )
        rng.shuffle(dates)

        monthly_categories = [
            category
            for category, count in category_counts.items()
            for _ in range(count)
        ]
        rng.shuffle(monthly_categories)

        for index, (category, transaction_date) in enumerate(zip(monthly_categories, dates)):
            description = rng.choice(DESCRIPTIONS[category])
            if transaction_id in unmatched_blank_ids:
                description = "Miscellaneous local errand"
            amount = round(rng.uniform(*AMOUNT_RANGES[category]), 2)
            transaction_type = "Refund" if transaction_id in refund_ids else "Expense"
            if transaction_type == "Refund":
                # A refund reverses part of a prior purchase. Keep the stored amount positive.
                amount = round(min(amount, max(35, amount * rng.uniform(0.20, 0.65))), 2)
            original_category = "" if (transaction_id in blank_category_ids or transaction_id in unmatched_blank_ids) else category
            note = "Merchant refund credit" if transaction_type == "Refund" else ""

            rows.append(
                {
                    "TransactionID": transaction_id,
                    "TransactionDate": transaction_date.isoformat(),
                    "Description": description,
                    "Amount": amount,
                    "Category": original_category,
                    "PaymentMethod": rng.choices(
                        PAYMENT_METHODS, weights=[55, 22, 15, 8], k=1
                    )[0],
                    "TransactionType": transaction_type,
                    "Notes": note,
                }
            )
            transaction_id += 1

    return pd.DataFrame(rows)


def build_budgets() -> pd.DataFrame:
    """Return one monthly budget for each of the ten expense categories."""
    rows = []
    budget_id = 1
    for month in MONTHS:
        for category in CATEGORIES:
            rows.append(
                {
                    "BudgetID": budget_id,
                    "Month": str(month),
                    "Category": category,
                    "BudgetAmount": float(MONTHLY_BUDGETS[category]),
                }
            )
            budget_id += 1
    return pd.DataFrame(rows)


def generate_files(project_root: Path | None = None) -> tuple[Path, Path]:
    root = project_root or Path(__file__).resolve().parents[1]
    raw_dir = root / "data" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    expenses_path = raw_dir / "expenses.csv"
    budgets_path = raw_dir / "monthly_budgets.csv"
    build_expenses().to_csv(expenses_path, index=False)
    build_budgets().to_csv(budgets_path, index=False)
    return expenses_path, budgets_path


if __name__ == "__main__":
    for path in generate_files():
        print(f"Created {path}")
