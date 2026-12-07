# Power BI dashboard build guide

## Model files

Import these prepared files from data/processed:

- pbi_expenses.csv as Expenses
- pbi_budgets.csv as Monthly_Budgets
- dim_categories.csv as DimCategory
- dim_months.csv as DimMonth

Set TransactionDate and MonthStart to Date, Amount and BudgetAmount to Decimal Number, and transaction IDs to Whole Number. Keep Month and Category as text. Import powerbi/theme.json through View, Themes, Browse for themes.

## Relationships

Create one-to-many relationships with single-direction filtering:

- DimCategory[Category] to Expenses[Category]
- DimCategory[Category] to Monthly_Budgets[Category]
- DimMonth[MonthStart] to Expenses[MonthStart]
- DimMonth[MonthStart] to Monthly_Budgets[MonthStart]

Sort DimMonth[MonthLabel] by DimMonth[MonthStart]. Mark the month dimension as a date table using MonthStart if required by the Power BI version.

The payment method slicer filters expense measures. Budgets are not split by payment method, so the slicer does not change budget amounts.

## Measures

Create the measures in measures.dax. Format currency measures as Indian Rupees with two decimal places. Format Budget Utilisation % as a percentage with one decimal place. Use Budget Breach Count as a whole number.

## Page 1: Financial Overview

- Place six KPI cards across the top: Total Transactions, Gross Expenses, Total Refunds, Net Spending, Total Budget, and Budget Remaining.
- Add a line chart below left. Axis: DimMonth[MonthLabel]. Values: Net Spending and Total Budget.
- Add a donut chart below right. Legend: DimCategory[Category]. Values: Net Spending.
- Add a clustered column chart across the lower section. Axis: DimMonth[MonthLabel]. Values: Net Spending and Total Budget.
- Add Month, Category, and Payment Method slicers along the left rail. Sync Month and Category slicers across the report.

## Page 2: Category Analysis

- Use a horizontal bar chart for Net Spending by Category, sorted descending.
- Use a donut for category share of Net Spending.
- Add a matrix with Category, Gross Expenses, Total Refunds, Net Spending, Total Budget, Budget Remaining, and Budget Utilisation %.
- Display Highest Spending Category as a card.
- Enable drill-through to the Transaction Detail page on Category.

## Page 3: Budget Monitoring

- Use a clustered bar chart with Category on the axis and Net Spending and Total Budget as values. Month slicer selects the review month.
- Add cards for Total Budget, Net Spending, Budget Remaining, Budget Utilisation %, and Budget Breach Count.
- Add a matrix by Month and Category with budget, actual, remaining amount, and utilisation.
- Apply red conditional formatting to breached values and teal formatting to within-budget values.

## Drill-through page: Transaction Detail

Create a detail page with TransactionDate, Description, Category, Amount, TransactionType, PaymentMethod, and Notes. Add Category and Month to the Drill-through filters pane. Keep a back button on the page.

## Slicer and calculation checks

- Verify a month selection changes expenses and budgets for that month.
- Verify a category selection changes both facts.
- Verify a payment method selection changes transaction measures while budget remains unchanged.
- Confirm refunds decrease Net Spending.
- Confirm Budget Breach Count uses strict greater-than, so exact equality remains within budget.
- Confirm zero budgets return blank utilisation through DIVIDE and flag positive spending as a breach.
- Cross-check the totals against reports/validation_report.md after refresh.

## Desktop file status

This guide, the processed Power BI inputs, theme, and DAX measures are ready. The current workstation did not have Power BI Desktop installed during the project build. The official Store page was reachable, but a browser security review blocked opening the Store app, so installation could not proceed through this session. A genuine PBIX is not present, and no Power BI refresh or visual validation is claimed. Install Power BI Desktop, complete the build above, and save it as powerbi/Personal_Expense_Dashboard.pbix.
