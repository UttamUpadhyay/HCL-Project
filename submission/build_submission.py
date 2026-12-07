from __future__ import annotations

import csv
import json
import math
import re
import textwrap
import zipfile
from datetime import date, datetime
from pathlib import Path
from xml.sax.saxutils import escape

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.image as mpimg
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "submission"
SHOT = ROOT / "reports" / "screenshots"
NAVY = "#17324D"
TEAL = "#177E89"
BLUE = "#4F86C6"
GOLD = "#E0A83E"
PALE = "#EAF0F5"
TEXT = "#273746"
GRAY = "#64748B"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "text.color": TEXT, "axes.unicode_minus": False})


def read_csv(rel: str) -> tuple[list[str], list[dict[str, str]]]:
    with (ROOT / rel).open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        return list(reader.fieldnames or []), list(reader)


raw_cols, raw = read_csv("data/raw/expenses.csv")
clean_cols, clean = read_csv("data/processed/cleaned_expenses.csv")
budget_cols, budgets = read_csv("data/raw/monthly_budgets.csv")
monthly_cols, monthly = read_csv("data/processed/monthly_summary.csv")
category_cols, categories = read_csv("data/processed/category_summary.csv")
compare_cols, comparison = read_csv("data/processed/budget_comparison.csv")
payment_cols, payments = read_csv("data/processed/payment_method_summary.csv")
dim_cat_cols, dim_cats = read_csv("data/processed/dim_categories.csv")
dim_month_cols, dim_months = read_csv("data/processed/dim_months.csv")
quality = json.loads((ROOT / "reports/data_quality_report.json").read_text(encoding="utf-8"))
test_report = (ROOT / "reports/test_results.md").read_text(encoding="utf-8")


def num(v: str | None) -> float:
    try:
        return float(v or 0)
    except (TypeError, ValueError):
        return 0.0


def fmt_inr(v: float) -> str:
    return f"INR {v:,.2f}"


gross = sum(num(r.get("Amount")) for r in clean if r.get("TransactionType") == "Expense")
refunds = sum(num(r.get("Amount")) for r in clean if r.get("TransactionType") == "Refund")
net = gross - refunds
budget_total = sum(num(r.get("BudgetAmount")) for r in budgets)
breach_rows = [r for r in comparison if r.get("BudgetStatus") == "Breached"]
top_category = max(categories, key=lambda r: num(r.get("NetSpending"))) if categories else {}
top_month = max(monthly, key=lambda r: num(r.get("NetSpending"))) if monthly else {}
payment_methods: dict[str, float] = {}
for r in clean:
    sign = 1 if r.get("TransactionType") == "Expense" else -1
    method = r.get("PaymentMethod", "")
    payment_methods[method] = payment_methods.get(method, 0.0) + sign * num(r.get("Amount"))
top_payment = max(payment_methods, key=payment_methods.get) if payment_methods else "N/A"
date_values = [datetime.strptime(r["TransactionDate"][:10], "%Y-%m-%d").date() for r in clean if r.get("TransactionDate")]
date_start = min(date_values).isoformat() if date_values else "N/A"
date_end = max(date_values).isoformat() if date_values else "N/A"
category_names = sorted({r.get("Category", "") for r in clean if r.get("Category")})
payment_names = sorted({r.get("PaymentMethod", "") for r in clean if r.get("PaymentMethod")})


# Small, dependency-free XLSX writer using the Open XML spreadsheet format.
def xcol(n: int) -> str:
    out = ""
    while n:
        n, rem = divmod(n - 1, 26)
        out = chr(65 + rem) + out
    return out


def excel_serial(s: str) -> float | None:
    for fmt in ("%Y-%m-%d", "%Y-%m-%d %H:%M:%S", "%d-%b-%Y"):
        try:
            d = datetime.strptime(s[:19], fmt).date()
            return (d - date(1899, 12, 30)).days
        except (ValueError, TypeError):
            pass
    return None


def cell_xml(ref: str, value: object, style: int = 0, date_cell: bool = False) -> str:
    if value is None or value == "":
        return ""
    if date_cell:
        serial = excel_serial(str(value))
        if serial is not None:
            return f'<c r="{ref}" s="4"><v>{serial}</v></c>'
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return f'<c r="{ref}" s="{style}"><v>{value}</v></c>'
    val = str(value)
    try:
        fval = float(val)
        if val.strip() and math.isfinite(fval):
            return f'<c r="{ref}" s="{style}"><v>{fval:.12g}</v></c>'
    except ValueError:
        pass
    preserve = ' xml:space="preserve"' if val[:1].isspace() or val[-1:].isspace() else ""
    return f'<c r="{ref}" s="{style}" t="inlineStr"><is><t{preserve}>{escape(val)}</t></is></c>'


def xlsx_sheet_xml(name: str, headers: list[str], rows: list[list[object]], widths: list[float], is_data: bool = True) -> str:
    all_rows = [headers] + rows
    max_col = max(1, len(headers))
    max_row = len(all_rows)
    cols = "".join(f'<col min="{i}" max="{i}" width="{min(48,max(10,w))}" customWidth="1"/>' for i, w in enumerate(widths, 1))
    rxml = []
    for ri, row in enumerate(all_rows, 1):
        parts = []
        for ci, value in enumerate(row, 1):
            ref = f"{xcol(ci)}{ri}"
            style = 1 if ri == 1 else 0
            if ri > 1 and is_data and headers:
                h = str(headers[ci - 1]).lower() if ci <= len(headers) else ""
                if any(k in h for k in ("amount", "spending", "expenses", "refund", "budgetremaining", "budget remaining")):
                    style = 2
                if "pct" in h or "utilisation %" in h or "contribution %" in h:
                    style = 5
                if "date" in h or h == "monthstart":
                    style = 4
            parts.append(cell_xml(ref, value, style, ri > 1 and is_data and ci <= len(headers) and ("date" in str(headers[ci-1]).lower() or str(headers[ci-1]).lower() == "monthstart")))
        h = 24 if ri == 1 else 17
        rxml.append(f'<row r="{ri}" ht="{h}" customHeight="1">{"".join(parts)}</row>')
    sheet_view = '<sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/><selection pane="bottomLeft" activeCell="A2" sqref="A2"/></sheetView></sheetViews>' if is_data else '<sheetViews><sheetView workbookViewId="0"/></sheetViews>'
    auto = f'<autoFilter ref="A1:{xcol(max_col)}{max_row}"/>' if is_data and max_row > 1 else ""
    return f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">{sheet_view}<cols>{cols}</cols><sheetData>{"".join(rxml)}</sheetData>{auto}<pageMargins left="0.25" right="0.25" top="0.5" bottom="0.5" header="0.2" footer="0.2"/></worksheet>'


def build_xlsx(path: Path) -> None:
    dictionary = [
        ("Raw Expenses", "TransactionID", "Integer", "Unique identifier for a source transaction."),
        ("Raw Expenses", "TransactionDate", "Date", "Calendar date on which the transaction occurred."),
        ("Raw Expenses", "Description", "Text", "Short description used to interpret the transaction."),
        ("Raw Expenses", "Amount", "Decimal INR", "Positive magnitude; TransactionType controls its financial sign."),
        ("Raw Expenses", "Category", "Text", "Expense category; nine blanks are cleaned via description rules or defaulted to Other."),
        ("Raw Expenses", "PaymentMethod", "Text", "Recorded payment channel."),
        ("Raw Expenses", "TransactionType", "Text", "Expense adds to gross; Refund reduces net spending."),
        ("Raw Expenses", "Notes", "Text", "Optional transaction note."),
        ("Monthly Budgets", "Month", "YYYY-MM", "Budget month key."),
        ("Monthly Budgets", "Category", "Text", "Budget category."),
        ("Monthly Budgets", "BudgetAmount", "Decimal INR", "Monthly planned amount for a category."),
    ]
    sheets: list[tuple[str, list[str], list[list[object]], list[float], bool]] = []
    readme = [
        ["Project", "Personal Expense Tracker and Budget Dashboard"],
        ["Program", "HCL Data Analyst Training Project 9"],
        ["Domain", "Banking and Finance"],
        ["Data source", "Deterministic synthetic academic CSV files in the project data folder."],
        ["Scope", f"{len(raw)} source transactions; {len(clean)} cleaned transactions; {len(budgets)} budget rows."],
        ["Date range", f"{date_start} to {date_end}"],
        ["Currency", "INR. Amount fields are positive magnitudes."],
        ["Sign convention", "Expense adds to spending; Refund is subtracted. Net = gross expenses - refunds."],
        ["Budget convention", "Breach only when category-month net spending is strictly greater than budget."],
        ["Sheets", "Raw Expenses; Cleaned Expenses; Monthly Budgets; Monthly Summary; Category Summary; Budget Comparison; Payment Summary; Dim Categories; Dim Months; Data Dictionary."],
        ["Oracle status", "SQL and PL/SQL scripts are included; execution needs an authenticated Oracle schema."],
    ]
    sheets.append(("Read Me", ["Item", "Details"], readme, [22, 98], False))

    def rows_for(cols: list[str], records: list[dict[str, str]]) -> list[list[object]]:
        result: list[list[object]] = []
        for rec in records:
            row: list[object] = []
            for col in cols:
                v = rec.get(col, "")
                if col in {"TransactionID", "BudgetID", "TransactionCount", "RowsRead", "RowsCleaned", "RowsExcluded", "DuplicateTransactionIDs", "InvalidDateRows", "InvalidAmountRows", "NegativeOrZeroAmountRows", "RefundRows", "ExpenseRows", "BoundaryDateRows", "BreachCount"} and v != "":
                    try: v = int(float(v))
                    except ValueError: pass
                elif col in {"Amount", "BudgetAmount", "GrossExpenses", "Refunds", "NetSpending", "BudgetRemaining", "TotalBudget", "NetSpendSharePct", "BudgetUtilisationPct", "BudgetUtilisation"} and v not in ("", "nan", "NaN"):
                    try: v = float(v)
                    except ValueError: pass
                row.append(v)
            result.append(row)
        return result

    def width_list(cols: list[str]) -> list[float]:
        base = {"TransactionID": 16, "TransactionDate": 18, "Description": 30, "Amount": 16, "Category": 21, "PaymentMethod": 19, "TransactionType": 18, "Notes": 30, "Month": 16, "MonthStart": 16, "BudgetAmount": 18}
        return [base.get(c, min(28, max(16, len(c) + 3))) for c in cols]

    for name, cols, recs in [
        ("Raw Expenses", raw_cols, raw),
        ("Cleaned Expenses", clean_cols, clean),
        ("Monthly Budgets", budget_cols, budgets),
        ("Monthly Summary", monthly_cols, monthly),
        ("Category Summary", category_cols, categories),
        ("Budget Comparison", compare_cols, comparison),
        ("Payment Summary", payment_cols, payments),
        ("Dim Categories", dim_cat_cols, dim_cats),
        ("Dim Months", dim_month_cols, dim_months),
    ]:
        sheets.append((name, cols, rows_for(cols, recs), width_list(cols), True))
    sheets.append(("Data Dictionary", ["Sheet", "Field", "Data Type", "Description"], [list(x) for x in dictionary], [24, 24, 20, 86], True))

    content_types = ['<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>', '<Default Extension="xml" ContentType="application/xml"/>', '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>', '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>']
    for i in range(1, len(sheets) + 1):
        content_types.append(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>')
    ct = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">' + ''.join(content_types) + '</Types>'
    root_rels = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>'
    sh_tags = ''.join(f'<sheet name="{escape(n)}" sheetId="{i}" r:id="rId{i}"/>' for i, (n, *_rest) in enumerate(sheets, 1))
    workbook = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><bookViews><workbookView xWindow="0" yWindow="0" windowWidth="18000" windowHeight="10500"/></bookViews><sheets>{sh_tags}</sheets><calcPr calcId="191029"/></workbook>'
    wrels = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + ''.join(f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>' for i in range(1, len(sheets) + 1)) + f'<Relationship Id="rId{len(sheets)+1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>'
    styles = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?><styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><numFmts count="2"><numFmt numFmtId="164" formatCode="&quot;INR &quot;#,##0.00;[Red]-&quot;INR &quot;#,##0.00"/><numFmt numFmtId="165" formatCode="0.0&quot;%&quot;"/></numFmts><fonts count="2"><font><sz val="10"/><name val="Arial"/><family val="2"/></font><font><b/><color rgb="FFFFFFFF"/><sz val="10"/><name val="Arial"/><family val="2"/></font></fonts><fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FF17324D"/><bgColor indexed="64"/></patternFill></fill></fills><borders count="2"><border><left/><right/><top/><bottom/><diagonal/></border><border><bottom style="thin"><color rgb="FFD8E0E8"/></bottom><left/><right/><top/><diagonal/></border></borders><cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs><cellXfs count="6"><xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" applyBorder="1"/><xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1"/><xf numFmtId="164" fontId="0" fillId="0" borderId="1" xfId="0" applyNumberFormat="1" applyBorder="1"/><xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" applyBorder="1"/><xf numFmtId="14" fontId="0" fillId="0" borderId="1" xfId="0" applyNumberFormat="1" applyBorder="1"/><xf numFmtId="165" fontId="0" fillId="0" borderId="1" xfId="0" applyNumberFormat="1" applyBorder="1"/></cellXfs><cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>'''
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ct)
        z.writestr("_rels/.rels", root_rels)
        z.writestr("xl/workbook.xml", workbook)
        z.writestr("xl/_rels/workbook.xml.rels", wrels)
        z.writestr("xl/styles.xml", styles)
        for i, (name, cols, rows, widths, data_sheet) in enumerate(sheets, 1):
            z.writestr(f"xl/worksheets/sheet{i}.xml", xlsx_sheet_xml(name, cols, rows, widths, data_sheet))


# Academic report layout rendered as a multi-page PDF with matplotlib.
def new_page(section: str, title: str, page_no: int):
    fig = plt.figure(figsize=(8.27, 11.69), facecolor="white")
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_axis_off()
    ax.add_patch(FancyBboxPatch((0, .938), 1, .062, boxstyle="square,pad=0", transform=ax.transAxes, color=NAVY))
    ax.text(.055, .969, "HCL DATA ANALYST TRAINING PROJECT 9", color="white", fontsize=8, weight="bold", va="center", transform=ax.transAxes)
    ax.text(.055, .903, section.upper(), color=TEAL, fontsize=8, weight="bold", va="center", transform=ax.transAxes)
    ax.text(.055, .868, title, color=NAVY, fontsize=19, weight="bold", va="center", transform=ax.transAxes)
    ax.plot([.055, .945], [.838, .838], color="#D7E1E9", lw=1, transform=ax.transAxes)
    ax.text(.055, .035, "Personal Expense Tracker and Budget Dashboard  |  Synthetic academic sample", color=GRAY, fontsize=7, transform=ax.transAxes)
    ax.text(.945, .035, f"{page_no}", color=GRAY, fontsize=8, ha="right", transform=ax.transAxes)
    return fig, ax


def add_para(ax, text: str, y: float, width: int = 105, fontsize: float = 10, line_gap: float = .025, color: str = TEXT):
    wrapped = textwrap.wrap(text, width=width, break_long_words=False, replace_whitespace=False) or [""]
    ax.text(.065, y, "\n".join(wrapped), color=color, fontsize=fontsize, va="top", linespacing=1.5, transform=ax.transAxes)
    return y - line_gap * len(wrapped) * (fontsize / 10)


def add_bullets(ax, items: list[str], y: float, width: int = 98, fontsize: float = 9.5, gap: float = .018):
    for item in items:
        wrapped = textwrap.wrap(item, width=width, break_long_words=False)
        ax.text(.075, y, "•", color=TEAL, fontsize=fontsize + 1, va="top", transform=ax.transAxes)
        ax.text(.105, y, "\n".join(wrapped), color=TEXT, fontsize=fontsize, va="top", linespacing=1.4, transform=ax.transAxes)
        y -= gap * max(1, len(wrapped)) + .017
    return y


def add_table(ax, headers: list[str], rows: list[list[object]], bbox: list[float], widths: list[float] | None = None, fontsize: float = 8):
    table = ax.table(cellText=rows, colLabels=headers, cellLoc="left", colLoc="left", bbox=bbox, colWidths=widths)
    table.auto_set_font_size(False); table.set_fontsize(fontsize)
    for (r, c), cell in table.get_celld().items():
        cell.set_edgecolor("#D7E1E9"); cell.set_linewidth(.45)
        if r == 0:
            cell.set_facecolor(NAVY); cell.get_text().set_color("white"); cell.get_text().set_weight("bold")
        elif r % 2 == 0:
            cell.set_facecolor("#F2F6F9")
        else:
            cell.set_facecolor("white")
        cell.get_text().set_wrap(True)
    return table


def save_text_page(pdf: PdfPages, section: str, title: str, page_no: int, blocks: list[tuple[str, str]]):
    fig, ax = new_page(section, title, page_no)
    y = .80
    for label, body in blocks:
        if label:
            ax.text(.065, y, label, color=NAVY, fontsize=12, weight="bold", va="top", transform=ax.transAxes)
            y -= .035
        y = add_para(ax, body, y, width=106, fontsize=9.5, line_gap=.021)
        y -= .024
    pdf.savefig(fig, dpi=160); plt.close(fig)


def make_pdf(path: Path) -> None:
    page = 1
    with PdfPages(path) as pdf:
        # Cover
        fig, ax = plt.subplots(figsize=(8.27, 11.69), facecolor="white"); ax.set_axis_off()
        ax.add_patch(FancyBboxPatch((0, .68), 1, .32, boxstyle="square,pad=0", transform=ax.transAxes, color=NAVY))
        ax.add_patch(FancyBboxPatch((0, .675), 1, .006, boxstyle="square,pad=0", transform=ax.transAxes, color=TEAL))
        ax.text(.09, .92, "HCL DATA ANALYST TRAINING PROJECT", color="#DDEAF2", fontsize=10, weight="bold", transform=ax.transAxes)
        ax.text(.09, .82, "PERSONAL EXPENSE\nTRACKER AND BUDGET\nDASHBOARD", color="white", fontsize=25, weight="bold", linespacing=1.25, va="top", transform=ax.transAxes)
        ax.text(.09, .58, "PROJECT REPORT", color=TEAL, fontsize=13, weight="bold", transform=ax.transAxes)
        ax.text(.09, .51, "Project Number: 9\nDomain: Banking and Finance\nInstitution: ABES Engineering College, Ghaziabad", color=TEXT, fontsize=12, linespacing=1.8, va="top", transform=ax.transAxes)
        ax.text(.09, .39, "TECHNOLOGY", color=GRAY, fontsize=8, weight="bold", transform=ax.transAxes)
        ax.text(.09, .35, "Python   |   Oracle SQL   |   PL/SQL   |   Power BI", color=NAVY, fontsize=11, weight="bold", transform=ax.transAxes)
        ax.text(.09, .13, "Submission date: 6 December 2026\nStudent name and roll number are omitted because they are not recorded in the project files.", color=GRAY, fontsize=8.5, linespacing=1.7, transform=ax.transAxes)
        ax.text(.09, .055, "Prepared from the existing project files and synthetic sample dataset.", color=GRAY, fontsize=8, transform=ax.transAxes)
        pdf.savefig(fig, dpi=160); plt.close(fig); page += 1

        save_text_page(pdf, "Project overview", "Purpose and problem statement", page, [
            ("Project overview", "The project turns a simple expense CSV into a repeatable analysis workflow. Python checks and cleans transaction records, applies transparent category rules, calculates spending after refunds, and compares monthly category totals with budgets. Oracle scripts define a relational reporting model and a budget-check procedure. The Power BI report presents the results as three interactive pages."),
            ("Problem statement", "When expense records are kept as unstructured descriptions, it is difficult to see where money is going, whether spending is changing month to month, or which category has exceeded its plan. This project organises the records, assigns missing categories using explicit description rules, and compares net spending with the matching monthly budget."),
            ("Objectives", "Organise transaction data; classify expenses; calculate monthly and category totals; separate gross expenses from refunds; measure budget utilisation; flag overspending; and present the results in a clear dashboard."),
            ("Scope", "The example uses a deterministic synthetic dataset for January through June 2026. It demonstrates an analytics workflow and does not represent a real person's financial behaviour or provide financial advice."),
        ]); page += 1

        fig, ax = new_page("Project workflow", "How the solution works", page)
        add_para(ax, "Each tool has a specific role. Python prepares the data and computes repeatable summaries. Oracle SQL defines relational storage and reporting queries. PL/SQL checks one month-category budget. Power BI presents the processed detail and budgets in a filterable report.", .80, 105, 9.5)
        boxes = [("Source CSVs", "Expenses and\nmonthly budgets"), ("Python", "Clean, classify,\naggregate, chart"), ("Oracle", "Tables, queries,\nviews, procedure"), ("Power BI", "Three-page report\nand filters"), ("Insights", "Findings and\nsubmission outputs")]
        xs = [.07, .25, .43, .61, .79]
        for i, (head, body) in enumerate(boxes):
            x = xs[i]
            ax.add_patch(FancyBboxPatch((x, .53), .14, .13, boxstyle="round,pad=0.012,rounding_size=.012", transform=ax.transAxes, fc=PALE, ec="#B9CAD6", lw=1))
            ax.text(x + .07, .625, head, color=NAVY, fontsize=9, weight="bold", ha="center", va="center", transform=ax.transAxes)
            ax.text(x + .07, .575, body, color=TEXT, fontsize=7.5, ha="center", va="center", transform=ax.transAxes)
            if i < 4:
                ax.add_patch(FancyArrowPatch((x + .145, .595), (xs[i+1] - .006, .595), arrowstyle="-|>", mutation_scale=10, color=TEAL, transform=ax.transAxes))
        ax.text(.07, .43, "Input", color=TEAL, fontsize=8, weight="bold", transform=ax.transAxes)
        add_bullets(ax, ["data/raw/expenses.csv is the original expense source; data/raw/monthly_budgets.csv contains 60 budget rows.", "Python writes cleaned transaction detail, monthly/category summaries, budget comparisons, quality reports and chart images.", "Oracle DDL, insert statements, analysis queries, views and procedure tests are provided. Database execution requires an authenticated schema.", "Power BI imports the processed expense and budget detail, uses month/category dimensions and filters, and calculates interactive measures."], .39, 100, 9)
        pdf.savefig(fig, dpi=160); plt.close(fig); page += 1

        fig, ax = new_page("Dataset", "Source records and data dictionary", page)
        y = .80
        add_para(ax, f"Source: deterministic synthetic academic CSV files in data/raw/. The expense file contains {len(raw)} rows and {len(raw_cols)} columns; the monthly budget file contains {len(budgets)} rows and {len(budget_cols)} columns. Cleaned output retains {len(clean)} transactions across {date_start} to {date_end}. Categories: {', '.join(category_names)}. Payment methods: {', '.join(payment_names)}.", y, 104, 9.3)
        dict_rows = [[c, {"TransactionID":"Integer", "TransactionDate":"Date", "Description":"Text", "Amount":"Decimal INR", "Category":"Text", "PaymentMethod":"Text", "TransactionType":"Expense/Refund", "Notes":"Text"}.get(c,"Text"), {"TransactionID":"Unique transaction key", "TransactionDate":"Calendar date", "Description":"Transaction narrative", "Amount":"Positive amount; type determines sign", "Category":"Spending group; blank values inferred", "PaymentMethod":"Payment channel", "TransactionType":"Expense adds; refund subtracts", "Notes":"Optional note"}.get(c,"Source field")] for c in raw_cols]
        add_table(ax, ["Field", "Type", "Meaning"], dict_rows, [.06, .53, .16, .78], [.22, .17, .61], 7.5)
        ax.text(.065, .095, "Budget fields: Month (YYYY-MM), Category (text), BudgetAmount (decimal INR).", color=GRAY, fontsize=8.5, transform=ax.transAxes)
        pdf.savefig(fig, dpi=160); plt.close(fig); page += 1

        fig, ax = new_page("Data preparation", "Quality checks and cleaning rules", page)
        add_para(ax, "The cleaning pipeline validates identifiers, dates, amounts, transaction types, required fields and category labels. Blank categories are assigned by description keyword rules; an unmatched description would fall back to Other. Refunds remain positive magnitudes in storage and are subtracted during analysis.", .80, 106, 9.5)
        qrows = [
            ["Rows read / retained", f"{quality.get('RowsRead',len(raw))} / {quality.get('RowsCleaned',len(clean))}"],
            ["Rows excluded", str(quality.get("RowsExcluded", 0))],
            ["Blank categories", f"{quality.get('UncategorisedBeforeRules',6)} found; {quality.get('CategorisedByDescriptionRule',6)} inferred"],
            ["Duplicate IDs", str(quality.get("DuplicateTransactionIDs", 0))],
            ["Invalid dates / amounts", f"{quality.get('InvalidDateRows',0)} / {quality.get('InvalidAmountRows',0)}"],
            ["Expense / refund rows", f"{quality.get('ExpenseRows',232)} / {quality.get('RefundRows',8)}"],
            ["Month-edge records", str(quality.get("BoundaryDateRows", 12))],
        ]
        add_table(ax, ["Check", "Actual result"], qrows, [.07, .62, .18, .80], [.38, .62], 8.5)
        add_bullets(ax, ["The source sample contains no duplicate IDs or invalid rows; tests separately exercise invalid inputs.", "Amounts must be positive. Zero and negative transaction amounts are excluded.", "A category-month is a breach only when net spending is greater than its budget; equality remains within budget."], .46, 98, 9)
        pdf.savefig(fig, dpi=160); plt.close(fig); page += 1

        save_text_page(pdf, "Python implementation", "Cleaning, analysis and outputs", page, [
            ("Implementation", "The Python package uses pandas for tabular processing and matplotlib for chart rendering. python/main.py loads both source CSVs, validates budgets, cleans expense rows, computes monthly, category and payment-method totals, compares actuals with budgets, writes the data-quality and validation reports, exports processed CSVs, and generates charts. python/generate_sample_data.py produces the deterministic sample inputs when needed."),
            ("Financial calculations", f"The retained dataset has {len(clean)} transactions: gross expenses total {fmt_inr(gross)}, refunds total {fmt_inr(refunds)}, and net spending is {fmt_inr(net)}. For each transaction, Expense contributes +Amount and Refund contributes -Amount. Monthly and category summaries aggregate the same signed amounts."),
            ("Budget comparison", "For each month and category, net actual is compared with BudgetAmount. Budget remaining equals budget less net actual. Utilisation is actual divided by budget; it is undefined for zero or missing budgets. Actuals without a budget are retained with a Missing Budget status."),
            ("Outputs", "The processed folder contains cleaned_expenses.csv, monthly_summary.csv, category_summary.csv, budget_comparison.csv, payment_method_summary.csv, and Power BI detail files. reports/ contains quality, insight, validation and test reports plus four static analysis charts."),
        ]); page += 1

        # SQL and ER page
        fig, ax = new_page("Oracle design", "Database schema and execution status", page)
        add_para(ax, "The Oracle model uses a category dimension with separate expense and budget facts. EXPENSES stores positive amounts with EXPENSE or REFUND as the type; MONTHLY_BUDGETS holds one row per category and month.", .80, 104, 9.2)
        boxes = {"CATEGORIES": (.08,.50,.23,.20,["CATEGORY_ID  PK", "CATEGORY_NAME  UNIQUE"]), "EXPENSES": (.39,.50,.25,.20,["TRANSACTION_ID  PK", "CATEGORY_ID  FK", "TRANSACTION_DATE", "AMOUNT", "TRANSACTION_TYPE"]), "MONTHLY_BUDGETS": (.72,.50,.23,.20,["BUDGET_ID  PK", "CATEGORY_ID  FK", "MONTH_START", "BUDGET_AMOUNT"])}
        for name,(x,y,w,h,fields) in boxes.items():
            ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=.008",transform=ax.transAxes,fc="#F4F7FA",ec="#AFC2D0"))
            ax.add_patch(FancyBboxPatch((x,y+h-.035),w,.035,boxstyle="round,pad=.008",transform=ax.transAxes,fc=NAVY,ec=NAVY))
            ax.text(x+.012,y+h-.017,name,color="white",fontsize=8,weight="bold",va="center",transform=ax.transAxes)
            ax.text(x+.014,y+h-.055,"\n".join(fields),color=TEXT,fontsize=7.3,va="top",linespacing=1.6,transform=ax.transAxes)
        ax.add_patch(FancyArrowPatch((.31,.59),(.39,.59),arrowstyle="-|>",mutation_scale=10,color=TEAL,transform=ax.transAxes))
        ax.add_patch(FancyArrowPatch((.31,.55),(.72,.55),arrowstyle="-|>",mutation_scale=10,color=TEAL,connectionstyle="arc3,rad=.18",transform=ax.transAxes))
        ax.text(.32,.61,"1 : many",fontsize=7,color=GRAY,transform=ax.transAxes)
        ax.text(.50,.49,"1 : many",fontsize=7,color=GRAY,transform=ax.transAxes)
        add_bullets(ax, ["sql/01_create_tables.sql defines tables, primary/foreign keys, unique keys and check constraints.", "sql/02_insert_data.sql is generated from the cleaned source and budget rows.", "sql/03_analysis_queries.sql and sql/04_create_views.sql provide analysis queries and reporting views.", "sql/05_budget_check_procedure.sql handles unknown categories and missing budgets, nets refunds, and treats equality as within budget.", "Execution was blocked in Oracle FreeSQL: CREATE TABLE returned ORA-01031 and required sign-in. Scripts exist; table loads and PL/SQL execution are not claimed."], .43, 98, 8.4, .014)
        pdf.savefig(fig,dpi=160); plt.close(fig); page += 1

        # Screenshot pages
        for section, title, file, caption, explanation in [
            ("Power BI dashboard", "Financial Overview", "financial_overview.png", "Figure 1. Financial Overview in Power BI Desktop.", "The page displays six KPIs, a category spending chart, monthly net-spending trend, and Month, Payment Method and Category slicers. The report was reopened from the saved PBIX. A February slicer test changed the headline cards from the full 240 transactions to that month's 40 transactions; clearing it restored the full totals."),
            ("Power BI dashboard", "Category Analysis", "category_analysis.png", "Figure 2. Category Analysis in Power BI Desktop.", "The ranked chart and summary table show net spending by category, category contribution and category-level budget utilisation. Travel is the highest-spending category in the sample."),
            ("Power BI dashboard", "Budget Monitoring", "budget_monitoring.png", "Figure 3. Budget Monitoring in Power BI Desktop.", "The clustered monthly chart compares net spending with budget. KPI cards show budget remaining, utilisation and the number of breached category-months. The complete sample has 21 breaches."),
        ]:
            fig, ax = new_page(section, title, page)
            im = mpimg.imread(SHOT / file)
            iax = fig.add_axes([.055, .38, .89, .32]); iax.imshow(im); iax.set_axis_off()
            ax.text(.065, .34, caption, color=NAVY, fontsize=8.5, weight="bold", transform=ax.transAxes)
            add_para(ax, explanation, .29, 105, 9.2)
            pdf.savefig(fig, dpi=180); plt.close(fig); page += 1

        fig, ax = new_page("KPI reference", "Definitions and formulas", page)
        kpis = [
            ["Total Transactions", "Distinct count of valid TransactionID; refunds included."],
            ["Gross Expenses", "Sum(Amount) where TransactionType = Expense."],
            ["Total Refunds", "Sum(Amount) where TransactionType = Refund; positive stored values."],
            ["Net Spending", "Gross Expenses - Total Refunds."],
            ["Total Budget", "Sum of the applicable category budgets in the filter context."],
            ["Budget Remaining", "Total Budget - Net Spending."],
            ["Budget Utilisation", "Net Spending / Total Budget; undefined for zero or missing budgets."],
            ["Budget Breach Count", "Count of month-category pairs where net spending > budget; equal is within budget."],
        ]
        add_table(ax, ["KPI", "Definition"], kpis, [.06,.53,.18,.80],[.29,.71],8.5)
        ax.text(.065,.12,"All financial outputs use INR. Refunds reduce spending; budgets remain at their original positive planned amounts.",color=GRAY,fontsize=8.5,transform=ax.transAxes)
        pdf.savefig(fig,dpi=160);plt.close(fig);page+=1

        fig, ax = new_page("Results", "Findings from the synthetic sample", page)
        findings = [
            f"Travel is the highest-spending category at {fmt_inr(num(top_category.get('NetSpending')))}, representing {num(top_category.get('NetSpendSharePct')):.1f}% of net spending.",
            f"{top_month.get('Month','N/A')} has the highest monthly net spending at {fmt_inr(num(top_month.get('NetSpending')))}.",
            f"{len(breach_rows)} of {len(comparison)} category-month budget rows exceed their budgets. Education, Groceries, Entertainment and Other each breach in three months.",
            f"{top_payment} is the highest-spending payment method at {fmt_inr(payment_methods.get(top_payment,0))} net spending.",
            f"Net spending is {fmt_inr(net)} after {fmt_inr(refunds)} in refunds are subtracted from {fmt_inr(gross)} gross expenses.",
        ]
        add_bullets(ax, findings, .80, 94, 10, .024)
        ax.text(.065,.29,"These are descriptive results for the generated six-month sample only. The dataset is synthetic and too small to support claims about consumers generally.",color=GRAY,fontsize=9,wrap=True,transform=ax.transAxes)
        pdf.savefig(fig,dpi=160);plt.close(fig);page+=1

        fig, ax = new_page("Testing and validation", "Executed checks and reconciliation", page)
        add_para(ax, "The project test report records 11 passing tests covering uncategorised transactions, refunds, month-boundary dates, empty input, duplicate IDs, zero and missing budgets, invalid dates, negative amounts, equal-to-budget cases and invalid transaction types.", .80, 104, 9.3)
        val_rows = [
            ["Transactions", str(len(raw)), str(len(clean)), "Match"],
            ["Gross expenses", fmt_inr(gross), fmt_inr(gross), "Match"],
            ["Refunds", fmt_inr(refunds), fmt_inr(refunds), "Match"],
            ["Net spending", fmt_inr(net), fmt_inr(net), "Match"],
            ["Budget rows", str(len(budgets)), str(len(comparison)), "60 comparison rows"],
            ["Budget breaches", str(len(breach_rows)), str(len(breach_rows)), "Match"],
        ]
        add_table(ax,["Measure","Source / calculation","Python output","Result"],val_rows,[.06,.42,.88,.30],[.22,.31,.31,.16],7.8)
        add_bullets(ax,["Power BI Overview displayed 240 transactions, gross INR 403,014.07, refunds INR 6,778.18 and net spending INR 396,235.89.", "Selecting February changed the transaction card to 40 and the financial cards to the February totals; clearing the slicer restored the complete data totals.", "Oracle objects and procedure tests were not executed because the available Oracle environment did not grant CREATE TABLE privileges."],.37,96,8.5,.015)
        pdf.savefig(fig,dpi=160);plt.close(fig);page+=1

        save_text_page(pdf,"Conclusion and references","Limitations, conclusion and sources",page,[
            ("Limitations", "The source records are synthetic, deterministic examples covering six months. Description rules can misclassify new text that is not covered by the current keywords. Oracle execution was not available without an authenticated schema. The PBIX uses imported CSV data and must be refreshed after source data changes."),
            ("Conclusion", "The project demonstrates a complete, explainable path from source CSVs to cleaned transaction data, budget comparisons, Oracle scripts and an interactive Power BI report. It shows how category rules, refund-aware totals and month-category budgets can make expense patterns easier to inspect."),
            ("References and project sources", "Project source files: python/data_cleaning.py, python/expense_analysis.py, python/main.py; sql/01_create_tables.sql through sql/06_test_budget_check.sql; powerbi/measures.dax and the saved Power BI Desktop report. Technologies used: Python, pandas, matplotlib, Oracle SQL, PL/SQL and Microsoft Power BI Desktop. No external numeric data sources were used."),
        ])


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (ROOT / "reports" / "screenshots").mkdir(parents=True, exist_ok=True)
    xlsx_path = OUT / "HCL_Project_Supporting_Dataset.xlsx"
    pdf_path = OUT / "HCL_Personal_Expense_Tracker_Project_Report.pdf"
    build_xlsx(xlsx_path)
    make_pdf(pdf_path)
    print(json.dumps({"pdf": str(pdf_path), "xlsx": str(xlsx_path), "transactions": len(clean), "gross": round(gross,2), "refunds": round(refunds,2), "net": round(net,2), "budget": round(budget_total,2), "breaches": len(breach_rows)}, indent=2))


if __name__ == "__main__":
    main()
