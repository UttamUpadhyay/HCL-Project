# Problem statement

## Background

Manual expense lists can be difficult to review when descriptions vary, some categories are missing, and refunds appear beside purchases. Monthly budgets also need a consistent comparison with actual net spending.

## Problem

The project needs a simple way to validate sample personal expense data, assign categories, calculate monthly and category totals, identify budget breaches, and present the results in a dashboard-ready format.

## Objective

Build an understandable Python, Oracle SQL, PL/SQL, and Power BI workflow using a self-generated synthetic CSV. Apply a consistent rule across the project: net spending equals gross expenses minus refunds.

## Scope

The analysis covers 270 synthetic transactions and 60 category-month budgets over April to September 2026. Python generates and cleans the data. Oracle scripts define the relational tables and reports. A PL/SQL procedure checks one month's category budget. An interactive web dashboard (`dashboard/`) and Power BI inputs, DAX, theme, and layout instructions provide a multi-page dashboard with slicers and transaction drill-down.

## Exclusions

The project does not connect to a bank, use real personal information, forecast future spending, or classify transactions with machine learning. Oracle and Power BI execution depend on external software or credentials not present in the project environment.
