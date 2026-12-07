"""Financial summaries and chart generation for the expense tracker."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


COLORS = {
    "navy": "#0F172A",
    "teal": "#4F46E5",
    "blue": "#10B981",
    "gold": "#F59E0B",
    "red": "#EF4444",
    "gray": "#64748B",
    "light": "#E2E8F0",
}


def _financial_amounts(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.copy()
    result["GrossExpenses"] = result["Amount"].where(result["TransactionType"].eq("Expense"), 0.0)
    result["Refunds"] = result["Amount"].where(result["TransactionType"].eq("Refund"), 0.0)
    result["NetSpending"] = result["GrossExpenses"] - result["Refunds"]
    return result


def monthly_summary(expenses: pd.DataFrame) -> pd.DataFrame:
    """Return one row per calendar month, with refunds reducing net spending."""
    if expenses.empty:
        return pd.DataFrame(
            columns=["Month", "TransactionCount", "GrossExpenses", "Refunds", "NetSpending"]
        )
    amounts = _financial_amounts(expenses)
    summary = (
        amounts.groupby("Month", as_index=False)
        .agg(
            TransactionCount=("TransactionID", "nunique"),
            GrossExpenses=("GrossExpenses", "sum"),
            Refunds=("Refunds", "sum"),
            NetSpending=("NetSpending", "sum"),
        )
        .sort_values("Month")
    )
    return _round_money(summary)


def category_summary(expenses: pd.DataFrame) -> pd.DataFrame:
    """Return category totals and each category's share of total net spending."""
    if expenses.empty:
        return pd.DataFrame(
            columns=[
                "Category",
                "TransactionCount",
                "GrossExpenses",
                "Refunds",
                "NetSpending",
                "NetSpendSharePct",
            ]
        )
    amounts = _financial_amounts(expenses)
    summary = (
        amounts.groupby("Category", as_index=False)
        .agg(
            TransactionCount=("TransactionID", "nunique"),
            GrossExpenses=("GrossExpenses", "sum"),
            Refunds=("Refunds", "sum"),
            NetSpending=("NetSpending", "sum"),
        )
        .sort_values("NetSpending", ascending=False)
    )
    total = summary["NetSpending"].sum()
    summary["NetSpendSharePct"] = (
        summary["NetSpending"].div(total).mul(100).round(2) if total else 0.0
    )
    return _round_money(summary)


def budget_comparison(expenses: pd.DataFrame, budgets: pd.DataFrame) -> pd.DataFrame:
    """Compare net actuals with budgets and retain actuals lacking a budget row."""
    if expenses.empty:
        actuals = pd.DataFrame(
            columns=["Month", "Category", "TransactionCount", "GrossExpenses", "Refunds", "NetSpending"]
        )
    else:
        amounts = _financial_amounts(expenses)
        actuals = (
            amounts.groupby(["Month", "Category"], as_index=False)
            .agg(
                TransactionCount=("TransactionID", "nunique"),
                GrossExpenses=("GrossExpenses", "sum"),
                Refunds=("Refunds", "sum"),
                NetSpending=("NetSpending", "sum"),
            )
        )

    budget_frame = budgets[["Month", "Category", "BudgetAmount"]].copy()
    combined = actuals.merge(budget_frame, how="outer", on=["Month", "Category"], indicator=True)
    combined["BudgetPresent"] = combined["_merge"].ne("left_only")
    combined["TransactionCount"] = combined["TransactionCount"].fillna(0).astype(int)
    for column in ["GrossExpenses", "Refunds", "NetSpending"]:
        combined[column] = combined[column].fillna(0.0)
    combined["BudgetRemaining"] = combined["BudgetAmount"] - combined["NetSpending"]
    combined["BudgetUtilisationPct"] = (
        combined["NetSpending"].div(combined["BudgetAmount"]).mul(100).where(
            combined["BudgetPresent"] & combined["BudgetAmount"].gt(0)
        )
    )
    combined["BudgetStatus"] = "Missing Budget"
    has_budget = combined["BudgetPresent"]
    combined.loc[has_budget & combined["NetSpending"].gt(combined["BudgetAmount"]), "BudgetStatus"] = "Breached"
    combined.loc[has_budget & combined["NetSpending"].le(combined["BudgetAmount"]), "BudgetStatus"] = "Within Budget"
    combined = combined.drop(columns="_merge").sort_values(["Month", "Category"]).reset_index(drop=True)
    return _round_money(combined)


def _round_money(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.copy()
    for column in ["GrossExpenses", "Refunds", "NetSpending", "BudgetAmount", "BudgetRemaining"]:
        if column in result.columns:
            result[column] = result[column].round(2)
    if "BudgetUtilisationPct" in result.columns:
        result["BudgetUtilisationPct"] = result["BudgetUtilisationPct"].round(2)
    return result


def payment_summary(expenses: pd.DataFrame) -> pd.DataFrame:
    """Summarize net spending by payment method."""
    if expenses.empty:
        return pd.DataFrame(columns=["PaymentMethod", "TransactionCount", "NetSpending"])
    amounts = _financial_amounts(expenses)
    result = (
        amounts.groupby("PaymentMethod", as_index=False)
        .agg(
            TransactionCount=("TransactionID", "nunique"),
            NetSpending=("NetSpending", "sum"),
        )
        .sort_values("NetSpending", ascending=False)
    )
    return _round_money(result)


def make_charts(
    monthly: pd.DataFrame,
    categories: pd.DataFrame,
    comparison: pd.DataFrame,
    payments: pd.DataFrame,
    chart_dir: Path,
) -> list[Path]:
    """Write four legible analysis charts and return their paths."""
    chart_dir.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "axes.edgecolor": "#D8E0E8",
            "axes.labelcolor": COLORS["navy"],
            "xtick.color": COLORS["gray"],
            "ytick.color": COLORS["gray"],
            "text.color": COLORS["navy"],
            "figure.facecolor": "white",
            "axes.facecolor": "white",
        }
    )
    paths: list[Path] = []

    if not monthly.empty:
        month_budget = comparison.groupby("Month", as_index=False)["BudgetAmount"].sum(min_count=1)
        trend = monthly.merge(month_budget, on="Month", how="left")
        fig, ax = plt.subplots(figsize=(9, 4.8), constrained_layout=True)
        x = range(len(trend))
        ax.plot(x, trend["NetSpending"], marker="o", linewidth=2.7, color=COLORS["teal"], label="Net spending")
        ax.plot(x, trend["BudgetAmount"], marker="o", linewidth=2, color=COLORS["gold"], label="Total budget")
        ax.set_xticks(list(x), trend["Month"])
        ax.set_ylabel("INR")
        ax.set_title("Monthly net spending and budget", loc="left", fontsize=15, fontweight="bold", color=COLORS["navy"])
        ax.grid(axis="y", color=COLORS["light"], linewidth=0.8)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.legend(frameon=False, ncol=2, loc="upper left")
        path = chart_dir / "monthly_spending_trend.png"
        fig.savefig(path, dpi=160, bbox_inches="tight")
        plt.close(fig)
        paths.append(path)

    if not categories.empty:
        fig, ax = plt.subplots(figsize=(8, 5.3), constrained_layout=True)
        palette = ["#4F46E5", "#10B981", "#F59E0B", "#EC4899", "#06B6D4",
                   "#8B5CF6", "#F97316", "#EF4444", "#14B8A6", "#64748B"]
        wedges, _, labels = ax.pie(
            categories["NetSpending"],
            startangle=90,
            counterclock=False,
            colors=palette[: len(categories)],
            wedgeprops={"width": 0.44, "edgecolor": "white", "linewidth": 1.5},
            autopct=lambda pct: f"{pct:.0f}%" if pct >= 5 else "",
            pctdistance=0.78,
            textprops={"fontsize": 9, "color": COLORS["navy"]},
        )
        ax.text(0, 0.06, "Net", ha="center", va="center", fontsize=12, color=COLORS["gray"])
        ax.text(0, -0.14, f"₹{categories['NetSpending'].sum():,.0f}", ha="center", va="center",
                fontsize=13, fontweight="bold", color=COLORS["navy"])
        ax.legend(
            wedges,
            [f"{row.Category}  ₹{row.NetSpending:,.0f}" for row in categories.itertuples()],
            frameon=False,
            loc="center left",
            bbox_to_anchor=(1.0, 0.5),
            fontsize=8.5,
        )
        ax.set_title("Net spending by category", loc="left", fontsize=15, fontweight="bold", color=COLORS["navy"])
        path = chart_dir / "category_spending_donut.png"
        fig.savefig(path, dpi=160, bbox_inches="tight")
        plt.close(fig)
        paths.append(path)

    if not monthly.empty:
        month_budget = comparison.groupby("Month", as_index=False)["BudgetAmount"].sum(min_count=1)
        chart_data = monthly.merge(month_budget, on="Month", how="left")
        fig, ax = plt.subplots(figsize=(9, 4.8), constrained_layout=True)
        positions = list(range(len(chart_data)))
        width = 0.36
        ax.bar([p - width / 2 for p in positions], chart_data["NetSpending"], width,
               color=COLORS["teal"], label="Net actual")
        ax.bar([p + width / 2 for p in positions], chart_data["BudgetAmount"], width,
               color=COLORS["gold"], label="Budget")
        ax.set_xticks(positions, chart_data["Month"])
        ax.set_ylabel("INR")
        ax.set_title("Monthly net actual versus budget", loc="left", fontsize=15, fontweight="bold", color=COLORS["navy"])
        ax.grid(axis="y", color=COLORS["light"], linewidth=0.8)
        ax.set_axisbelow(True)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.legend(frameon=False, ncol=2, loc="upper left")
        path = chart_dir / "monthly_budget_comparison.png"
        fig.savefig(path, dpi=160, bbox_inches="tight")
        plt.close(fig)
        paths.append(path)

    if not payments.empty:
        fig, ax = plt.subplots(figsize=(8, 4.8), constrained_layout=True)
        data = payments.sort_values("NetSpending")
        ax.barh(data["PaymentMethod"], data["NetSpending"], color=COLORS["blue"])
        ax.set_xlabel("Net spending (INR)")
        ax.set_title("Net spending by payment method", loc="left", fontsize=15, fontweight="bold", color=COLORS["navy"])
        ax.grid(axis="x", color=COLORS["light"], linewidth=0.8)
        ax.set_axisbelow(True)
        ax.spines[["top", "right", "left"]].set_visible(False)
        path = chart_dir / "payment_method_spending.png"
        fig.savefig(path, dpi=160, bbox_inches="tight")
        plt.close(fig)
        paths.append(path)

    return paths
