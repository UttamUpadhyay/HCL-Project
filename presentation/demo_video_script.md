# Demo video narration guide

## Video format

`demo_video.mp4` is a 50-second silent slide walkthrough rendered from the final 10-slide project presentation. Each slide remains visible for five seconds. It is not a recording of Power BI Desktop; the actual PBIX build is still an external-tool step.

## Suggested voice-over

1. **Cover:** This academic project tracks personal expenses, applies categories and compares net spending with monthly budgets using synthetic INR data.
2. **Problem:** Blank categories, refunds and budget limits can make totals hard to interpret. The project uses one shared definition from input to report.
3. **Dataset:** The deterministic sample has 240 transactions over six months, 10 categories, 60 category-month budgets, eight refunds and six initially blank categories.
4. **Python:** Python validates the records, applies transparent category rules, calculates the summaries and writes reports, charts and Oracle insert statements.
5. **Oracle:** The table design and PL/SQL budget procedure are prepared. FreeSQL allowed a read-only query but rejected table creation with ORA-01031, so no Oracle totals are claimed.
6. **Financial logic:** Expenses increase spending, refunds reduce it, and budget breaches occur only when net spending is greater than the budget.
7. **Power BI:** The datasets, DAX measures, theme and page layout are ready. Power BI Desktop was absent and the Store handoff was blocked by the browser security review, so a genuine PBIX still needs to be built.
8. **Findings:** In this synthetic sample, net spending rose 12.2% from January to June. Travel was the largest category and June had the highest monthly total.
9. **Validation:** Python totals reconcile to the generated CSV and the automated suite passes 11 tests. Oracle and Power BI execution remain unverified.
10. **Close:** Run the data generator and pipeline, show the reports and tests, then explain the Oracle and Power BI steps that still need external access.

## Presenter command sequence

```powershell
python python/generate_sample_data.py
python python/main.py
python -m pytest -q
```
