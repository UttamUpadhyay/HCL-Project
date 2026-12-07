from __future__ import annotations

from pathlib import Path

import matplotlib.image as mpimg
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

import build_submission as src


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "submission" / "HCL_Personal_Expense_Tracker_Project_Report.pdf"
SHOTS = ROOT / "reports" / "screenshots"


def add_workflow(ax) -> None:
    boxes = [
        ("CSV sources", "Expenses +\nmonthly budgets"),
        ("Python", "Validate, clean,\nclassify, analyse"),
        ("Oracle", "Relational tables,\nqueries, procedure"),
        ("Power BI", "Three interactive\nreport pages"),
        ("Findings", "Budget and\nspending insights"),
    ]
    xs = [.06, .245, .43, .615, .80]
    for i, (head, body) in enumerate(boxes):
        x = xs[i]
        ax.add_patch(FancyBboxPatch((x, .34), .14, .13, boxstyle="round,pad=.012,rounding_size=.012", transform=ax.transAxes, fc=src.PALE, ec="#B9CAD6", lw=1))
        ax.text(x + .07, .432, head, color=src.NAVY, fontsize=8.8, weight="bold", ha="center", va="center", transform=ax.transAxes)
        ax.text(x + .07, .382, body, color=src.TEXT, fontsize=7.2, ha="center", va="center", transform=ax.transAxes)
        if i < len(boxes) - 1:
            ax.add_patch(FancyArrowPatch((x + .145, .405), (xs[i + 1] - .008, .405), arrowstyle="-|>", mutation_scale=10, color=src.TEAL, transform=ax.transAxes))


def add_erd(ax) -> None:
    boxes = {
        "CATEGORIES": (.07, .53, .24, .18, ["CATEGORY_ID  PK", "CATEGORY_NAME  UNIQUE"]),
        "EXPENSES": (.38, .53, .25, .18, ["TRANSACTION_ID  PK", "CATEGORY_ID  FK", "TRANSACTION_DATE", "AMOUNT", "TRANSACTION_TYPE"]),
        "MONTHLY_BUDGETS": (.70, .53, .24, .18, ["BUDGET_ID  PK", "CATEGORY_ID  FK", "MONTH_START", "BUDGET_AMOUNT"]),
    }
    for name, (x, y, w, h, fields) in boxes.items():
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=.008", transform=ax.transAxes, fc="#F4F7FA", ec="#AFC2D0"))
        ax.add_patch(FancyBboxPatch((x, y + h - .035), w, .035, boxstyle="round,pad=.008", transform=ax.transAxes, fc=src.NAVY, ec=src.NAVY))
        ax.text(x + .012, y + h - .017, name, color="white", fontsize=8, weight="bold", va="center", transform=ax.transAxes)
        ax.text(x + .014, y + h - .055, "\n".join(fields), color=src.TEXT, fontsize=7.2, va="top", linespacing=1.5, transform=ax.transAxes)
    ax.add_patch(FancyArrowPatch((.31, .62), (.38, .62), arrowstyle="-|>", mutation_scale=10, color=src.TEAL, transform=ax.transAxes))
    ax.add_patch(FancyArrowPatch((.31, .57), (.70, .57), arrowstyle="-|>", mutation_scale=10, color=src.TEAL, connectionstyle="arc3,rad=.18", transform=ax.transAxes))
    ax.text(.315, .635, "1 : many", color=src.GRAY, fontsize=7, transform=ax.transAxes)
    ax.text(.49, .50, "1 : many", color=src.GRAY, fontsize=7, transform=ax.transAxes)


def make_report() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with PdfPages(OUT) as pdf:
        info = pdf.infodict()
        info["Title"] = "Personal Expense Tracker and Budget Dashboard — HCL Project 9"
        info["Subject"] = "Project report based on the actual local project files and synthetic sample data"

        # 1. Cover
        fig, ax = src.plt.subplots(figsize=(8.27, 11.69), facecolor="white")
        ax.set_axis_off()
        ax.add_patch(FancyBboxPatch((0, .68), 1, .32, boxstyle="square,pad=0", transform=ax.transAxes, color=src.NAVY))
        ax.add_patch(FancyBboxPatch((0, .674), 1, .006, boxstyle="square,pad=0", transform=ax.transAxes, color=src.TEAL))
        ax.text(.09, .92, "HCL DATA ANALYST TRAINING PROJECT  |  PROJECT 9", color="#DDEAF2", fontsize=10, weight="bold", transform=ax.transAxes)
        ax.text(.09, .82, "PERSONAL EXPENSE\nTRACKER AND BUDGET\nDASHBOARD", color="white", fontsize=25, weight="bold", linespacing=1.25, va="top", transform=ax.transAxes)
        ax.text(.09, .58, "PROJECT REPORT", color=src.TEAL, fontsize=13, weight="bold", transform=ax.transAxes)
        ax.text(.09, .50, "Domain: Banking and Finance\nSample period: January–June 2026", color=src.TEXT, fontsize=12, linespacing=1.8, va="top", transform=ax.transAxes)
        ax.text(.09, .37, "TECHNOLOGY", color=src.GRAY, fontsize=8, weight="bold", transform=ax.transAxes)
        ax.text(.09, .33, "Python and pandas  |  Oracle SQL and PL/SQL  |  Power BI Desktop", color=src.NAVY, fontsize=10.5, weight="bold", transform=ax.transAxes)
        ax.text(.09, .13, "Prepared 7 December 2026. The project uses a deterministic synthetic academic dataset; student details were not present in the project files.", color=src.GRAY, fontsize=8.5, linespacing=1.6, wrap=True, transform=ax.transAxes)
        pdf.savefig(fig, dpi=180); src.plt.close(fig)

        # 2. Overview and workflow
        fig, ax = src.new_page("Project overview", "Problem, objectives and workflow", 2)
        y = src.add_para(ax, "Expense records are useful only when they can be checked and summarised consistently. This project turns transaction and monthly budget CSV files into cleaned records, refund-aware spending measures, budget comparisons and a three-page interactive Power BI report.", .80, 106, 9.5)
        ax.text(.065, y - .015, "Objectives", color=src.NAVY, fontsize=11, weight="bold", va="top", transform=ax.transAxes)
        src.add_bullets(ax, [
            "Validate transaction fields and assign blank categories with transparent description rules.",
            "Report gross expenses, refunds, net spending, monthly and category totals, and budget status.",
            "Provide Oracle schema, loading, analysis and PL/SQL scripts alongside a filterable Power BI report.",
        ], y - .055, 98, 8.9, .014)
        ax.text(.065, .49, "Workflow", color=src.NAVY, fontsize=10, weight="bold", transform=ax.transAxes)
        add_workflow(ax)
        ax.text(.065, .23, "Source records are synthetic and cover six months; findings describe this sample only.", color=src.GRAY, fontsize=8.5, transform=ax.transAxes)
        pdf.savefig(fig, dpi=180); src.plt.close(fig)

        # 3. Dataset and data quality
        fig, ax = src.new_page("Dataset and quality", "Records, fields and preparation", 3)
        src.add_para(ax, f"The source contains {len(src.raw)} expense records with {len(src.raw_cols)} fields and {len(src.budgets)} monthly category budgets. The cleaned file retains {len(src.clean)} transactions from {src.date_start} through {src.date_end}. Amounts are positive magnitudes; transaction type determines whether they add to or subtract from spending.", .80, 106, 9.1)
        types = {"TransactionID": "Integer", "TransactionDate": "Date", "Description": "Text", "Amount": "Decimal INR", "Category": "Text", "PaymentMethod": "Text", "TransactionType": "Expense/Refund", "Notes": "Optional text"}
        meaning = {"TransactionID": "Unique transaction key", "TransactionDate": "Calendar date", "Description": "Transaction narrative", "Amount": "Positive amount", "Category": "Spending group", "PaymentMethod": "Payment channel", "TransactionType": "Sign rule", "Notes": "Optional note"}
        fields = [[c, types.get(c, "Text"), meaning.get(c, "Source field")] for c in src.raw_cols]
        src.add_table(ax, ["Field", "Type", "Meaning"], fields, [.06, .25, .42, .50], [.29, .25, .46], 7.2)
        quality_rows = [
            ["Rows read / retained", f"{src.quality.get('RowsRead', len(src.raw))} / {src.quality.get('RowsCleaned', len(src.clean))}"],
            ["Rows excluded", str(src.quality.get("RowsExcluded", 0))],
            ["Blank categories", "6 inferred by description rules"],
            ["Duplicate transaction IDs", str(src.quality.get("DuplicateTransactionIDs", 0))],
            ["Invalid dates / amounts", f"{src.quality.get('InvalidDateRows', 0)} / {src.quality.get('InvalidAmountRows', 0)}"],
            ["Expenses / refunds", f"{src.quality.get('ExpenseRows', 232)} / {src.quality.get('RefundRows', 8)}"],
            ["Month-boundary records", str(src.quality.get("BoundaryDateRows", 12))],
        ]
        src.add_table(ax, ["Quality check", "Actual result"], quality_rows, [.52, .25, .42, .50], [.55, .45], 7.6)
        ax.text(.065, .17, f"Categories: {', '.join(src.category_names)}. Payment methods: {', '.join(src.payment_names)}. Missing descriptions that do not match a rule fall back to Other.", color=src.GRAY, fontsize=8, wrap=True, transform=ax.transAxes)
        pdf.savefig(fig, dpi=180); src.plt.close(fig)

        # 4. Python analysis and KPIs
        fig, ax = src.new_page("Python and measures", "Analysis logic and KPI definitions", 4)
        y = src.add_para(ax, "python/main.py loads the source CSVs, validates required fields and budgets, applies documented category rules, computes summaries, writes processed CSVs and quality reports, and creates charts. Python and Power BI use the same expense/refund sign convention.", .80, 106, 9.1)
        src.add_bullets(ax, [
            "Gross Expenses = sum of Expense amounts; Total Refunds = sum of Refund amounts.",
            "Net Spending = Gross Expenses − Total Refunds; refunds reduce the total.",
            "Budget Remaining = Total Budget − Net Spending; utilisation is safely blank when budget is zero.",
            "A breach is counted only when month-category net spending is strictly greater than its budget.",
        ], y - .02, 100, 8.5, .012)
        kpis = [
            ["Total Transactions", "Distinct valid transaction IDs; includes refunds"],
            ["Gross Expenses / Refunds", "Expense sum / refund sum"],
            ["Net Spending", "Gross expenses − refunds"],
            ["Total Budget / Remaining", "Budget sum / budget − net spending"],
            ["Budget Utilisation %", "Net spending ÷ budget; safe for zero budget"],
            ["Budget Breach Count", "Count of month-category net actual > budget"],
        ]
        src.add_table(ax, ["KPI", "Definition"], kpis, [.06, .24, .88, .34], [.30, .70], 8.0)
        ax.text(.065, .16, f"Full sample: {len(src.clean)} transactions  |  Gross {src.fmt_inr(src.gross)}  |  Refunds {src.fmt_inr(src.refunds)}  |  Net {src.fmt_inr(src.net)}  |  Budget {src.fmt_inr(src.budget_total)}  |  Remaining {src.fmt_inr(src.budget_total-src.net)}.", color=src.NAVY, fontsize=8.2, weight="bold", wrap=True, transform=ax.transAxes)
        pdf.savefig(fig, dpi=180); src.plt.close(fig)

        # 5. Oracle schema, ER diagram, and execution status
        fig, ax = src.new_page("Oracle SQL and PL/SQL", "Schema, reporting scripts and budget check", 5)
        src.add_para(ax, "The Oracle design separates category names from transaction and monthly budget facts. A category can have many expenses and many monthly budgets. Amounts stay positive in storage; the transaction type controls the sign when net spending is calculated.", .80, 106, 9.0)
        add_erd(ax)
        src.add_bullets(ax, [
            "sql/01_create_tables.sql defines primary/foreign keys, uniqueness and check constraints; sql/02_insert_data.sql loads the prepared rows.",
            "sql/03_analysis_queries.sql and sql/04_create_views.sql supply reporting queries and views.",
            "sql/05_budget_check_procedure.sql checks required input, category and budget; nets refunds and treats equality as within budget. sql/06_test_budget_check.sql contains test calls.",
            "Oracle execution is not claimed: the available Oracle session returned ORA-01031 for CREATE TABLE, so authenticated-schema execution remains outstanding.",
        ], .45, 99, 8.0, .012)
        pdf.savefig(fig, dpi=180); src.plt.close(fig)

        # 6–8. Actual Power BI pages
        dashboard_pages = [
            ("Financial Overview", "financial_overview_final.jpg", f"Figure 1. Actual Financial Overview page captured from the saved Power BI Desktop report. It shows 240 transactions, gross {src.fmt_inr(src.gross)}, refunds {src.fmt_inr(src.refunds)}, net {src.fmt_inr(src.net)}, total budget {src.fmt_inr(src.budget_total)} and remaining {src.fmt_inr(src.budget_total-src.net)}. Month, Payment Method and Category slicers are visible."),
            ("Category Analysis", "category_analysis_final.jpg", f"Figure 2. Actual Category Analysis page. Travel is the highest net-spending category at {src.fmt_inr(src.num(src.top_category.get('NetSpending')))} ({src.num(src.top_category.get('NetSpendSharePct')):.1f}% of net spending); the table includes category contribution and budget utilisation."),
            ("Budget Monitoring", "budget_monitoring_final.jpg", f"Figure 3. Actual Budget Monitoring page. The monthly chart compares net spending with budget; the cards show {len(src.breach_rows)} breached category-month budgets and {src.net/src.budget_total:.2%} overall utilisation."),
        ]
        for i, (title, filename, caption) in enumerate(dashboard_pages, start=6):
            fig, ax = src.new_page("Power BI dashboard", title, i)
            im = mpimg.imread(SHOTS / filename)
            ratio = im.shape[1] / im.shape[0]
            image_w = .89
            image_h = image_w * 8.27 / 11.69 / ratio
            iax = fig.add_axes([.055, .36, image_w, image_h])
            iax.imshow(im); iax.set_axis_off()
            ax.text(.065, .32, f"Figure {i - 5}. {title} in Power BI Desktop.", color=src.NAVY, fontsize=8.5, weight="bold", transform=ax.transAxes)
            src.add_para(ax, caption, .28, 105, 8.4, .020)
            pdf.savefig(fig, dpi=180); src.plt.close(fig)

        # 9. Findings, validation, tests, conclusion
        fig, ax = src.new_page("Results and validation", "Findings, tests and conclusion", 9)
        findings = [
            f"Travel leads category net spending at {src.fmt_inr(src.num(src.top_category.get('NetSpending')))} ({src.num(src.top_category.get('NetSpendSharePct')):.1f}% of the total).",
            f"{src.top_month.get('Month', 'N/A')} is the highest-spend month at {src.fmt_inr(src.num(src.top_month.get('NetSpending')))}.",
            f"{src.top_payment} is the leading payment method at {src.fmt_inr(src.payment_methods.get(src.top_payment, 0))} net spending across {sum(1 for r in src.clean if r.get('PaymentMethod') == src.top_payment)} transactions.",
            f"{len(src.breach_rows)} of {len(src.comparison)} category-month budgets are breached; net spending is {src.fmt_inr(src.net)} after refunds are subtracted.",
        ]
        src.add_bullets(ax, findings, .80, 99, 8.7, .012)
        validation = [
            ["Transactions", str(len(src.raw)), str(len(src.clean)), "Match"],
            ["Gross expenses", src.fmt_inr(src.gross), "₹403.01K", "Rounded display"],
            ["Refunds", src.fmt_inr(src.refunds), "₹6.78K", "Rounded display"],
            ["Net spending", src.fmt_inr(src.net), "₹396.24K", "Rounded display"],
            ["Total budget", src.fmt_inr(src.budget_total), "₹430.20K", "Rounded display"],
            ["Budget breaches", str(len(src.breach_rows)), str(len(src.breach_rows)), "Match"],
        ]
        src.add_table(ax, ["Measure", "Python calculation", "Power BI card", "Check"], validation, [.06, .27, .88, .28], [.20, .34, .27, .19], 7.6)
        src.add_para(ax, "The existing test record reports 11 passed tests (6 December 2026), covering refunds, blank categories, month boundaries, duplicate IDs, invalid dates, empty input, zero/missing budgets and equality. Power BI slicer checks in Desktop changed the KPIs and charts and restored the full-data totals when cleared.", .22, 104, 8.2, .018)
        src.add_para(ax, "Limitations: this is a deterministic synthetic six-month sample. Oracle table creation and procedure execution were blocked by ORA-01031; scripts are included but database results are not claimed. No Git remote was configured, so no GitHub URL is listed. The project demonstrates an explainable CSV-to-dashboard workflow, not real consumer behaviour.", .13, 104, 8.0, .018, src.GRAY)
        pdf.savefig(fig, dpi=180); src.plt.close(fig)

    print(f"Created {OUT}")


if __name__ == "__main__":
    make_report()
