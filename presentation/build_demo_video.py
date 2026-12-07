"""Build an HD MP4 demo video showcasing the dataset, Python pipeline, and live frontend dashboard."""

from __future__ import annotations

import csv
import shutil
import subprocess
from pathlib import Path

import imageio.v2 as imageio
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SCRATCH = ROOT / "presentation" / ".build" / "video_frames"
CHROME = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
SIZE = (1280, 720)


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def capture_dashboard_views() -> dict[str, Path]:
    """Capture live screenshots of the ExpensePulse dashboard using headless Chrome."""
    SCRATCH.mkdir(parents=True, exist_ok=True)
    views = {
        "overview_light": "http://127.0.0.1:8050/?tab=overview&theme=light",
        "categories": "http://127.0.0.1:8050/?tab=categories&theme=light",
        "budgets": "http://127.0.0.1:8050/?tab=budgets&theme=light",
        "transactions": "http://127.0.0.1:8050/?tab=transactions&theme=light",
        "overview_dark": "http://127.0.0.1:8050/?tab=overview&theme=dark",
    }
    captured: dict[str, Path] = {}
    for name, url in views.items():
        out_path = SCRATCH / f"{name}.png"
        cmd = [
            str(CHROME),
            "--headless=new",
            "--disable-gpu",
            "--window-size=1440,900",
            "--virtual-time-budget=3500",
            f"--screenshot={out_path}",
            url,
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        captured[name] = out_path
    return captured


def _make_cover_slide() -> Image.Image:
    img = Image.new("RGB", SIZE, "#0F172A")
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, 1280, 10], fill="#4F46E5")
    draw.rounded_rectangle([80, 110, 1200, 610], radius=24, fill="#1E293B", outline="#334155", width=2)
    draw.text((130, 165), "PERSONAL EXPENSE TRACKER & BUDGET DASHBOARD", font=_font(18, True), fill="#818CF8")
    draw.text((130, 210), "End-to-End Analytics & ExpensePulse UI", font=_font(44, True), fill="#F8FAFC")
    draw.text(
        (130, 285),
        "Python Cleaning  •  Oracle SQL & PL/SQL  •  Interactive Web Dashboard  •  Power BI",
        font=_font(22),
        fill="#CBD5E1",
    )
    stats = [
        ("270", "Transactions (Apr–Sep 2026)"),
        ("₹4,44,036.88", "Gross Expenses"),
        ("₹9,008.37", "Refunds Credited"),
        ("₹4,35,028.51", "Net Spending"),
    ]
    x = 130
    for val, label in stats:
        draw.rounded_rectangle([x, 385, x + 235, 515], radius=16, fill="#0F172A", outline="#4F46E5", width=2)
        draw.text((x + 20, 412), val, font=_font(26, True), fill="#34D399")
        draw.text((x + 20, 460), label, font=_font(14), fill="#94A3B8")
        x += 255
    return img


def _make_dataset_slide() -> Image.Image:
    img = Image.new("RGB", SIZE, "#F4F7FB")
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, 1280, 82], fill="#4F46E5")
    draw.text((48, 22), "Dataset Overview — data/raw/expenses.csv (270 Rows, Apr–Sep 2026)", font=_font(26, True), fill="#FFFFFF")

    with (ROOT / "data" / "raw" / "expenses.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    # Pick interesting rows: normal, blank category, refund, boundary date
    sample = [r for r in rows if r["TransactionID"] in {"2001", "2012", "2019", "2078", "2089", "2138", "2196", "2265"}][:8]
    cols = ["TransactionID", "TransactionDate", "Description", "Amount", "Category", "PaymentMethod", "TransactionType"]
    widths = [110, 145, 290, 130, 150, 155, 160]

    y = 115
    x = 65
    draw.rounded_rectangle([55, 105, 1225, 580], radius=16, fill="#FFFFFF", outline="#E2E8F0", width=2)
    for col, w in zip(cols, widths):
        draw.text((x + 8, y + 6), col, font=_font(15, True), fill="#475569")
        x += w
    draw.line([65, y + 36, 1215, y + 36], fill="#CBD5E1", width=2)

    y += 48
    for row in sample:
        x = 65
        is_blank = row["Category"] == ""
        is_refund = row["TransactionType"] == "Refund"
        if is_blank:
            draw.rectangle([60, y - 4, 1220, y + 34], fill="#FEF3C7")
        elif is_refund:
            draw.rectangle([60, y - 4, 1220, y + 34], fill="#D1FAE5")
        for col, w in zip(cols, widths):
            val = row[col] if row[col] != "" else "<BLANK -> Rule>"
            color = "#B45309" if (col == "Category" and is_blank) else ("#047857" if is_refund else "#0F172A")
            draw.text((x + 8, y + 4), val[:26], font=_font(15, is_blank or is_refund), fill=color)
            x += w
        y += 48

    draw.rounded_rectangle([55, 600, 1225, 680], radius=14, fill="#EEF2FF", outline="#C7D2FE", width=1)
    draw.text(
        (80, 626),
        "Edge Cases Included:  9 Blank Categories (7 keyword-matched + 2 defaulted to Other)  •  10 Refunds  •  12 Boundary Dates (1st & Last Day)",
        font=_font(17, True),
        fill="#3730A3",
    )
    return img


def _make_pipeline_slide() -> Image.Image:
    img = Image.new("RGB", SIZE, "#0F172A")
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, 1280, 82], fill="#059669")
    draw.text((48, 22), "Python Cleaning, Reconciliation & Oracle SQL Pipeline", font=_font(26, True), fill="#FFFFFF")

    draw.rounded_rectangle([60, 115, 1220, 445], radius=16, fill="#1E293B", outline="#334155", width=2)
    lines = [
        "$ python python/generate_sample_data.py",
        "  -> Created data/raw/expenses.csv (270 rows) & monthly_budgets.csv (60 rows)",
        "",
        "$ python python/main.py",
        "  -> Rows Read: 270  |  Rows Cleaned: 270  |  Reconciliation: PASS",
        "  -> Gross Expenses: INR 444,036.88  |  Refunds: INR 9,008.37  |  Net: INR 435,028.51",
        "  -> Budget Breaches Flagged: 36  |  Exported sql/02_insert_data.sql",
        "",
        "$ python -m pytest -q",
        "  -> 11 passed in 5.93s (uncategorised rules, refunds, boundaries, zero/missing budgets)",
    ]
    y = 140
    for line in lines:
        color = "#34D399" if "PASS" in line or "11 passed" in line else ("#818CF8" if line.startswith("$") else "#E2E8F0")
        draw.text((90, y), line, font=_font(18, line.startswith("$")), fill=color)
        y += 28

    draw.rounded_rectangle([60, 475, 1220, 660], radius=16, fill="#1E293B", outline="#4F46E5", width=2)
    draw.text((90, 500), "Oracle SQL & PL/SQL Deliverables Ready", font=_font(22, True), fill="#818CF8")
    draw.text(
        (90, 542),
        "01_create_tables.sql  →  02_insert_data.sql  →  03_analysis_queries.sql  →  04_create_views.sql  →  05_budget_check_procedure.sql",
        font=_font(17),
        fill="#F8FAFC",
    )
    draw.text(
        (90, 588),
        "CHECK_MONTHLY_BUDGET(P_MONTH, P_CATEGORY_NAME) enforces strict Net Spending > BudgetAmount breach detection.",
        font=_font(16),
        fill="#94A3B8",
    )
    return img


def _frame_screenshot(shot_path: Path, title: str, subtitle: str) -> Image.Image:
    canvas = Image.new("RGB", SIZE, "#0F172A")
    shot = Image.open(shot_path).convert("RGB")
    shot_resized = shot.resize((1240, 620), Image.Resampling.LANCZOS)
    canvas.paste(shot_resized, (20, 16))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([0, 646, 1280, 720], fill="#1E293B")
    draw.rectangle([0, 646, 1280, 650], fill="#4F46E5")
    draw.text((28, 658), title, font=_font(20, True), fill="#F8FAFC")
    draw.text((28, 688), subtitle, font=_font(15), fill="#94A3B8")
    return canvas


def _make_outro_slide() -> Image.Image:
    img = Image.new("RGB", SIZE, "#0F172A")
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, 1280, 10], fill="#10B981")
    draw.text((120, 210), "All Deliverables Verified & Ready", font=_font(44, True), fill="#F8FAFC")
    draw.text(
        (120, 285),
        "Dataset  •  Python Pipeline  •  Oracle SQL & PL/SQL  •  ExpensePulse Dashboard  •  Power BI",
        font=_font(22),
        fill="#34D399",
    )
    draw.rounded_rectangle([120, 370, 1160, 470], radius=16, fill="#1E293B", outline="#334155", width=2)
    draw.text((150, 405), "GitHub Repository: https://github.com/UttamUpadhyay/HCL-Project.git", font=_font(22, True), fill="#818CF8")
    return img


def build_video() -> None:
    shots = capture_dashboard_views()
    slides = [
        (_make_cover_slide(), 3.5),
        (_make_dataset_slide(), 4.5),
        (_make_pipeline_slide(), 4.5),
        (_frame_screenshot(shots["overview_light"], "Live Frontend Dashboard — Financial Overview", "Spending Snapshot story banner, Budget Health meter, 6 KPIs, and 4 interactive Chart.js visuals"), 5.5),
        (_frame_screenshot(shots["categories"], "Live Frontend Dashboard — Category Insights", "Category ranking bar chart and breakdown matrix with colour-coded budget utilisation bars"), 5.0),
        (_frame_screenshot(shots["budgets"], "Live Frontend Dashboard — Budget & PL/SQL Monitor", "Category actual vs budget comparison, top overspends, and interactive CHECK_MONTHLY_BUDGET simulator"), 5.0),
        (_frame_screenshot(shots["transactions"], "Live Frontend Dashboard — Transaction Ledger & Data Quality", "Data-quality summary cards, searchable 270-row ledger, and transparent categorisation rule badges"), 5.0),
        (_frame_screenshot(shots["overview_dark"], "Live Frontend Dashboard — Dark Mode Theme", "One-click Dark/Light theme toggle with full slicer reactivity across all views"), 4.0),
        (_make_outro_slide(), 3.0),
    ]

    fps = 24
    fade_frames = 8
    out_main = ROOT / "presentation" / "demo_video.mp4"
    out_sub = ROOT / "submission" / "HCL_Personal_Expense_Tracker_Demo.mp4"

    arrays = [(np.asarray(img), secs) for img, secs in slides]
    writer = imageio.get_writer(str(out_main), fps=fps, codec="libx264", quality=8)
    try:
        for idx, (arr, secs) in enumerate(arrays):
            hold = max(1, int(secs * fps) - (fade_frames if idx < len(arrays) - 1 else 0))
            for _ in range(hold):
                writer.append_data(arr)
            if idx < len(arrays) - 1:
                next_arr = arrays[idx + 1][0]
                for step in range(1, fade_frames + 1):
                    alpha = step / (fade_frames + 1)
                    blended = ((1 - alpha) * arr + alpha * next_arr).astype(np.uint8)
                    writer.append_data(blended)
    finally:
        writer.close()

    shutil.copy2(out_main, out_sub)
    print(f"Created {out_main} and {out_sub}")


if __name__ == "__main__":
    build_video()
