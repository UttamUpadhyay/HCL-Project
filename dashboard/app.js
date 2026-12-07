"use strict";

const PALETTE = [
  "#4F46E5",
  "#10B981",
  "#F59E0B",
  "#EC4899",
  "#06B6D4",
  "#8B5CF6",
  "#F97316",
  "#EF4444",
  "#14B8A6",
  "#64748B",
];

const CAT_ICONS = {
  Food: "🍽️",
  Groceries: "🛒",
  Transport: "🚇",
  Shopping: "🛍️",
  Education: "📚",
  Entertainment: "🎬",
  Healthcare: "🩺",
  Bills: "💡",
  Travel: "✈️",
  Other: "📦",
};

const PAY_ICONS = {
  UPI: "📱",
  "Debit Card": "🏦",
  "Credit Card": "💳",
  Cash: "💵",
};

const state = {
  raw: null,
  activeTab: "overview",
  filters: {
    month: "ALL",
    category: "ALL",
    payment: "ALL",
    type: "ALL",
    search: "",
  },
  charts: {},
};

const fmtINR = (value) =>
  `₹${Number(value || 0).toLocaleString("en-IN", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}`;

const fmtShortINR = (value) =>
  `₹${Math.round(Number(value || 0)).toLocaleString("en-IN")}`;

const fmtHumanDate = (iso) => {
  if (!iso) return "—";
  const d = new Date(`${iso.slice(0, 10)}T00:00:00`);
  return d.toLocaleDateString("en-IN", { day: "2-digit", month: "short", year: "numeric" });
};

const catLabel = (cat) => `${CAT_ICONS[cat] || "•"} ${cat}`;
const payLabel = (pay) => `${PAY_ICONS[pay] || "•"} ${pay}`;

const num = (value) => {
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : 0;
};

function getChartThemeColors() {
  const isLight = document.documentElement.getAttribute("data-theme") === "light";
  return {
    text: isLight ? "#334155" : "#cbd5e1",
    grid: isLight ? "rgba(15, 23, 42, 0.07)" : "rgba(148, 163, 184, 0.14)",
    accent: isLight ? "#4f46e5" : "#818cf8",
    emerald: isLight ? "#059669" : "#34d399",
    amber: isLight ? "#d97706" : "#fbbf24",
    rose: isLight ? "#e11d48" : "#fb7185",
  };
}

async function init() {
  const params = new URLSearchParams(window.location.search);
  const reqTheme = params.get("theme");
  if (reqTheme === "dark" || reqTheme === "light") {
    document.documentElement.setAttribute("data-theme", reqTheme);
    document.getElementById("themeToggleBtn").textContent =
      reqTheme === "light" ? "🌙 Switch to Dark Mode" : "☀️ Switch to Light Mode";
  }

  const response = await fetch("/api/dashboard-data");
  state.raw = await response.json();

  populateSlicers();
  renderQualityCards();
  bindEvents();
  renderAll();

  const reqTab = params.get("tab");
  if (reqTab && ["overview", "categories", "budgets", "transactions"].includes(reqTab)) {
    switchTab(reqTab);
  }
}

function populateSlicers() {
  const { dim_months, dim_categories, payment_summary } = state.raw;

  const monthSelect = document.getElementById("monthFilter");
  const plsqlMonth = document.getElementById("plsqlMonth");
  dim_months.forEach((m) => {
    monthSelect.add(new Option(`${m.MonthLabel} (${m.Month})`, m.Month));
    plsqlMonth.add(new Option(`${m.MonthLabel} (${m.Month})`, m.Month));
  });

  const catSelect = document.getElementById("categoryFilter");
  const plsqlCat = document.getElementById("plsqlCategory");
  dim_categories.forEach((c) => {
    catSelect.add(new Option(catLabel(c.Category), c.Category));
    plsqlCat.add(new Option(catLabel(c.Category), c.Category));
  });

  const paySelect = document.getElementById("paymentFilter");
  const methods = [...new Set(payment_summary.map((p) => p.PaymentMethod))];
  methods.forEach((method) => paySelect.add(new Option(payLabel(method), method)));

  const q = state.raw.quality || {};
  const pill = document.getElementById("reconcilePill");
  if (q.RowsRead && q.RowsRead === q.RowsCleaned) {
    pill.textContent = `✅ Reconciled: ${q.RowsCleaned}/${q.RowsRead} rows`;
  } else {
    pill.textContent = `✅ Cleaned: ${q.RowsCleaned || 0} rows`;
  }
}

function bindEvents() {
  document.querySelectorAll(".nav-btn").forEach((btn) => {
    btn.addEventListener("click", () => switchTab(btn.dataset.tab));
  });

  document.getElementById("monthFilter").addEventListener("change", (e) => {
    state.filters.month = e.target.value;
    renderAll();
  });

  document.getElementById("categoryFilter").addEventListener("change", (e) => {
    state.filters.category = e.target.value;
    renderAll();
  });

  document.getElementById("paymentFilter").addEventListener("change", (e) => {
    state.filters.payment = e.target.value;
    renderAll();
  });

  document.getElementById("typeFilter").addEventListener("change", (e) => {
    state.filters.type = e.target.value;
    renderAll();
  });

  document.getElementById("txSearch").addEventListener("input", (e) => {
    state.filters.search = e.target.value.trim().toLowerCase();
    renderTransactionsTable();
  });

  document.getElementById("resetFiltersBtn").addEventListener("click", () => {
    state.filters = { month: "ALL", category: "ALL", payment: "ALL", type: "ALL", search: "" };
    document.getElementById("monthFilter").value = "ALL";
    document.getElementById("categoryFilter").value = "ALL";
    document.getElementById("paymentFilter").value = "ALL";
    document.getElementById("typeFilter").value = "ALL";
    document.getElementById("txSearch").value = "";
    renderAll();
  });

  document.getElementById("themeToggleBtn").addEventListener("click", () => {
    const html = document.documentElement;
    const next = html.getAttribute("data-theme") === "light" ? "dark" : "light";
    html.setAttribute("data-theme", next);
    document.getElementById("themeToggleBtn").textContent =
      next === "light" ? "🌙 Switch to Dark Mode" : "☀️ Switch to Light Mode";
    renderAll();
  });

  document.getElementById("runPlsqlBtn").addEventListener("click", runPlsqlCheck);
}

function switchTab(tabId) {
  state.activeTab = tabId;
  document.querySelectorAll(".nav-btn").forEach((b) => {
    b.classList.toggle("active", b.dataset.tab === tabId);
  });
  document.querySelectorAll(".tab-panel").forEach((panel) => {
    panel.classList.toggle("active", panel.id === `tab-${tabId}`);
  });

  const titles = {
    overview: ["Your Financial Overview", "A clear look at where your money goes · Net Spending = Gross − Refunds"],
    categories: ["Category Insights", "See which areas drive your spending and how each tracks against its budget"],
    budgets: ["Budget & PL/SQL Monitor", "Track monthly budget breaches and test Oracle CHECK_MONTHLY_BUDGET rules"],
    transactions: ["Transaction Ledger & Quality", "Inspect every cleaned transaction, rule tag, and data-quality check"],
  };
  document.getElementById("pageTitle").textContent = titles[tabId][0];
  document.getElementById("pageSubtitle").textContent = titles[tabId][1];
}

function getFilteredData() {
  const { month, category, payment, type } = state.filters;

  const expenses = state.raw.expenses.filter((row) => {
    if (month !== "ALL" && row.Month !== month) return false;
    if (category !== "ALL" && row.Category !== category) return false;
    if (payment !== "ALL" && row.PaymentMethod !== payment) return false;
    if (type !== "ALL" && row.TransactionType !== type) return false;
    return true;
  });

  const budgets = state.raw.budgets.filter((row) => {
    if (month !== "ALL" && row.Month !== month) return false;
    if (category !== "ALL" && row.Category !== category) return false;
    return true;
  });

  return { expenses, budgets };
}

function computeAggregates(expenses, budgets) {
  let gross = 0;
  let refunds = 0;
  let refundCount = 0;

  const byMonth = {};
  const byCategory = {};
  const byPayment = {};
  const byMonthCat = {};

  state.raw.dim_months.forEach((m) => {
    if (state.filters.month === "ALL" || state.filters.month === m.Month) {
      byMonth[m.Month] = { month: m.Month, label: m.MonthLabel, gross: 0, refunds: 0, net: 0, budget: 0 };
    }
  });

  state.raw.dim_categories.forEach((c) => {
    if (state.filters.category === "ALL" || state.filters.category === c.Category) {
      byCategory[c.Category] = { category: c.Category, txns: 0, gross: 0, refunds: 0, net: 0, budget: 0 };
    }
  });

  expenses.forEach((row) => {
    const amt = num(row.Amount);
    const isRefund = row.TransactionType === "Refund";
    if (isRefund) {
      refunds += amt;
      refundCount += 1;
    } else {
      gross += amt;
    }

    if (byMonth[row.Month]) {
      byMonth[row.Month].gross += isRefund ? 0 : amt;
      byMonth[row.Month].refunds += isRefund ? amt : 0;
      byMonth[row.Month].net += isRefund ? -amt : amt;
    }

    if (byCategory[row.Category]) {
      byCategory[row.Category].txns += 1;
      byCategory[row.Category].gross += isRefund ? 0 : amt;
      byCategory[row.Category].refunds += isRefund ? amt : 0;
      byCategory[row.Category].net += isRefund ? -amt : amt;
    }

    if (!byPayment[row.PaymentMethod]) {
      byPayment[row.PaymentMethod] = { method: row.PaymentMethod, txns: 0, net: 0 };
    }
    byPayment[row.PaymentMethod].txns += 1;
    byPayment[row.PaymentMethod].net += isRefund ? -amt : amt;

    const key = `${row.Month}__${row.Category}`;
    if (!byMonthCat[key]) {
      byMonthCat[key] = { month: row.Month, category: row.Category, txns: 0, net: 0, budget: 0 };
    }
    byMonthCat[key].txns += 1;
    byMonthCat[key].net += isRefund ? -amt : amt;
  });

  let totalBudget = 0;
  budgets.forEach((b) => {
    const bAmt = num(b.BudgetAmount);
    totalBudget += bAmt;
    if (byMonth[b.Month]) byMonth[b.Month].budget += bAmt;
    if (byCategory[b.Category]) byCategory[b.Category].budget += bAmt;

    const key = `${b.Month}__${b.Category}`;
    if (!byMonthCat[key]) {
      byMonthCat[key] = { month: b.Month, category: b.Category, txns: 0, net: 0, budget: 0 };
    }
    byMonthCat[key].budget += bAmt;
  });

  const monthCatRows = Object.values(byMonthCat)
    .map((r) => {
      const remaining = r.budget - r.net;
      const util = r.budget > 0 ? (r.net / r.budget) * 100 : null;
      const status = r.net > r.budget ? "Breached" : "Within Budget";
      return { ...r, remaining, util, status };
    })
    .sort((a, b) => a.month.localeCompare(b.month) || a.category.localeCompare(b.category));

  const breachCount = monthCatRows.filter((r) => r.status === "Breached").length;
  const net = gross - refunds;
  const remaining = totalBudget - net;
  const utilPct = totalBudget > 0 ? (net / totalBudget) * 100 : 0;

  return {
    kpis: {
      txCount: expenses.length,
      gross,
      refunds,
      refundCount,
      net,
      totalBudget,
      remaining,
      utilPct,
      breachCount,
    },
    months: Object.values(byMonth),
    categories: Object.values(byCategory).sort((a, b) => b.net - a.net),
    payments: Object.values(byPayment).sort((a, b) => b.net - a.net),
    monthCatRows,
  };
}

function renderAll() {
  const { expenses, budgets } = getFilteredData();
  const agg = computeAggregates(expenses, budgets);

  renderTopbarChips(agg.kpis);
  renderStoryBanner(agg);
  renderKPIs(agg.kpis);
  renderOverviewCharts(agg);
  renderCategoryAnalysis(agg);
  renderBudgetMonitoring(agg);
  renderTransactionsTable();
}

function renderTopbarChips(kpis) {
  const parts = [];
  if (state.filters.month !== "ALL") parts.push(state.filters.month);
  if (state.filters.category !== "ALL") parts.push(catLabel(state.filters.category));
  if (state.filters.payment !== "ALL") parts.push(payLabel(state.filters.payment));
  if (state.filters.type !== "ALL") parts.push(state.filters.type);
  document.getElementById("activeFilterSummary").textContent =
    parts.length ? parts.join(" · ") : "Apr–Sep 2026 · All Data";
  document.getElementById("breachChip").textContent = `${kpis.breachCount} Budget Breaches`;
}

function renderStoryBanner(agg) {
  const { kpis, categories, payments } = agg;
  const topCat = categories[0];
  const topPay = payments[0];
  const storyEl = document.getElementById("storyText");

  if (kpis.txCount === 0) {
    storyEl.innerHTML = "No transactions match your current filter selection. Try resetting filters to explore your spending.";
  } else {
    const budgetPhrase =
      kpis.remaining >= 0
        ? `you still have <strong>${fmtShortINR(kpis.remaining)}</strong> of breathing room left in your plan.`
        : `spending ran <strong>${fmtShortINR(Math.abs(kpis.remaining))} over</strong> your planned budget.`;
    storyEl.innerHTML =
      `Across <strong>${kpis.txCount} transactions</strong>, your biggest category was ` +
      `<strong>${topCat ? catLabel(topCat.category) : "—"} (${topCat ? fmtShortINR(topCat.net) : "₹0"})</strong>` +
      `${topPay ? ` and most payments went through <strong>${payLabel(topPay.method)}</strong>` : ""}. ` +
      `<strong>${kpis.refundCount} refunds</strong> returned <strong>${fmtShortINR(kpis.refunds)}</strong>, and overall ${budgetPhrase}`;
  }

  const healthStatus = document.getElementById("healthStatus");
  const fill = document.getElementById("healthBarFill");
  const healthSub = document.getElementById("healthSub");
  const pct = Math.max(0, kpis.utilPct);

  fill.style.width = `${Math.min(100, pct).toFixed(1)}%`;
  healthSub.textContent = `${pct.toFixed(1)}% of planned budget used`;

  if (pct > 100) {
    healthStatus.textContent = "Over Budget";
    healthStatus.className = "health-status over";
    fill.style.background = "var(--rose)";
  } else if (pct >= 85) {
    healthStatus.textContent = "Watch Closely";
    healthStatus.className = "health-status warn";
    fill.style.background = "var(--amber)";
  } else {
    healthStatus.textContent = "On Track";
    healthStatus.className = "health-status good";
    fill.style.background = "var(--emerald)";
  }
}

function renderKPIs(kpis) {
  document.getElementById("kpiTransactions").textContent = kpis.txCount.toLocaleString("en-IN");
  document.getElementById("kpiGross").textContent = fmtINR(kpis.gross);
  document.getElementById("kpiRefunds").textContent = fmtINR(kpis.refunds);
  document.getElementById("kpiRefundCount").textContent = `${kpis.refundCount} refunds credited`;
  document.getElementById("kpiNet").textContent = fmtINR(kpis.net);
  document.getElementById("kpiBudget").textContent = fmtINR(kpis.totalBudget);

  const remEl = document.getElementById("kpiRemaining");
  remEl.textContent = fmtINR(kpis.remaining);
  remEl.className = `kpi-value ${kpis.remaining < 0 ? "rose" : "emerald"}`;
  document.getElementById("kpiUtilPct").textContent = `${kpis.utilPct.toFixed(1)}% utilised`;
}

function upsertChart(id, config) {
  if (state.charts[id]) {
    state.charts[id].destroy();
  }
  const ctx = document.getElementById(id).getContext("2d");
  state.charts[id] = new Chart(ctx, config);
}

function renderOverviewCharts(agg) {
  const theme = getChartThemeColors();

  upsertChart("trendChart", {
    type: "line",
    data: {
      labels: agg.months.map((m) => m.label),
      datasets: [
        {
          label: "Net Spending (₹)",
          data: agg.months.map((m) => Number(m.net.toFixed(2))),
          borderColor: theme.accent,
          backgroundColor: "rgba(79, 70, 229, 0.12)",
          fill: true,
          borderWidth: 3,
          tension: 0.35,
          pointRadius: 5,
          pointHoverRadius: 7,
        },
        {
          label: "Planned Budget (₹)",
          data: agg.months.map((m) => Number(m.budget.toFixed(2))),
          borderColor: theme.amber,
          backgroundColor: theme.amber,
          borderDash: [6, 4],
          borderWidth: 2.5,
          tension: 0.2,
          pointRadius: 4,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { labels: { color: theme.text, usePointStyle: true } } },
      scales: {
        x: { ticks: { color: theme.text }, grid: { color: theme.grid } },
        y: { ticks: { color: theme.text }, grid: { color: theme.grid } },
      },
    },
  });

  const nonZeroCats = agg.categories.filter((c) => c.net > 0);
  upsertChart("categoryDonutChart", {
    type: "doughnut",
    data: {
      labels: nonZeroCats.map((c) => catLabel(c.category)),
      datasets: [
        {
          data: nonZeroCats.map((c) => Number(c.net.toFixed(2))),
          backgroundColor: PALETTE.slice(0, nonZeroCats.length),
          borderWidth: 2,
          borderColor: "transparent",
          hoverOffset: 8,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: "62%",
      onClick: (_, elements) => {
        if (elements.length > 0) {
          const clickedCat = nonZeroCats[elements[0].index].category;
          state.filters.category = state.filters.category === clickedCat ? "ALL" : clickedCat;
          document.getElementById("categoryFilter").value = state.filters.category;
          renderAll();
        }
      },
      plugins: {
        legend: { position: "right", labels: { color: theme.text, boxWidth: 12, usePointStyle: true } },
      },
    },
  });

  upsertChart("monthlyBarChart", {
    type: "bar",
    data: {
      labels: agg.months.map((m) => m.label),
      datasets: [
        {
          label: "Net Actual (₹)",
          data: agg.months.map((m) => Number(m.net.toFixed(2))),
          backgroundColor: theme.accent,
          borderRadius: 8,
        },
        {
          label: "Planned Budget (₹)",
          data: agg.months.map((m) => Number(m.budget.toFixed(2))),
          backgroundColor: theme.emerald,
          borderRadius: 8,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { labels: { color: theme.text, usePointStyle: true } } },
      scales: {
        x: { ticks: { color: theme.text }, grid: { display: false } },
        y: { ticks: { color: theme.text }, grid: { color: theme.grid } },
      },
    },
  });

  upsertChart("paymentBarChart", {
    type: "bar",
    data: {
      labels: agg.payments.map((p) => payLabel(p.method)),
      datasets: [
        {
          label: "Net Spending (₹)",
          data: agg.payments.map((p) => Number(p.net.toFixed(2))),
          backgroundColor: [theme.accent, theme.emerald, theme.amber, "#EC4899"],
          borderRadius: 8,
        },
      ],
    },
    options: {
      indexAxis: "y",
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        x: { ticks: { color: theme.text }, grid: { color: theme.grid } },
        y: { ticks: { color: theme.text }, grid: { display: false } },
      },
    },
  });
}

function renderUtilBar(util) {
  if (util === null) return "—";
  const pct = Math.min(100, Math.max(0, util));
  const color = util > 100 ? "var(--rose)" : util >= 85 ? "var(--amber)" : "var(--emerald)";
  return `
    <div class="util-cell">
      <span>${util.toFixed(0)}%</span>
      <div class="mini-bar-track">
        <div class="mini-bar-fill" style="width:${pct}%; background:${color}"></div>
      </div>
    </div>
  `;
}

function renderCategoryAnalysis(agg) {
  const theme = getChartThemeColors();
  const top = agg.categories[0];
  document.getElementById("topCategoryBadge").textContent = top
    ? `Top: ${catLabel(top.category)} (${fmtShortINR(top.net)})`
    : "Top: —";

  upsertChart("categoryRankChart", {
    type: "bar",
    data: {
      labels: agg.categories.map((c) => catLabel(c.category)),
      datasets: [
        {
          label: "Net Spending (₹)",
          data: agg.categories.map((c) => Number(c.net.toFixed(2))),
          backgroundColor: PALETTE.slice(0, agg.categories.length),
          borderRadius: 8,
        },
      ],
    },
    options: {
      indexAxis: "y",
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        x: { ticks: { color: theme.text }, grid: { color: theme.grid } },
        y: { ticks: { color: theme.text }, grid: { display: false } },
      },
    },
  });

  const totalNet = agg.kpis.net || 1;
  const tbody = document.querySelector("#categoryTable tbody");
  tbody.innerHTML = "";
  agg.categories.forEach((c) => {
    const util = c.budget > 0 ? (c.net / c.budget) * 100 : 0;
    const breached = c.net > c.budget;
    const share = (c.net / totalNet) * 100;

    const tr = document.createElement("tr");
    tr.className = "clickable";
    tr.title = "Click to inspect transactions for this category";
    tr.innerHTML = `
      <td><strong>${catLabel(c.category)}</strong></td>
      <td class="num">${c.txns}</td>
      <td class="num">${fmtINR(c.gross)}</td>
      <td class="num">${fmtINR(c.refunds)}</td>
      <td class="num"><strong>${fmtINR(c.net)}</strong></td>
      <td class="num">${share.toFixed(1)}%</td>
      <td class="num">${fmtINR(c.budget)}</td>
      <td>${renderUtilBar(util)}</td>
      <td><span class="status-pill ${breached ? "breached" : "within"}">${breached ? "Breached" : "Within Budget"}</span></td>
    `;
    tr.addEventListener("click", () => {
      state.filters.category = c.category;
      document.getElementById("categoryFilter").value = c.category;
      renderAll();
      switchTab("transactions");
    });
    tbody.appendChild(tr);
  });
}

function renderBudgetMonitoring(agg) {
  const theme = getChartThemeColors();
  upsertChart("budgetCompareChart", {
    type: "bar",
    data: {
      labels: agg.categories.map((c) => catLabel(c.category)),
      datasets: [
        {
          label: "Net Actual (₹)",
          data: agg.categories.map((c) => Number(c.net.toFixed(2))),
          backgroundColor: agg.categories.map((c) => (c.net > c.budget ? theme.rose : theme.accent)),
          borderRadius: 8,
        },
        {
          label: "Planned Budget (₹)",
          data: agg.categories.map((c) => Number(c.budget.toFixed(2))),
          backgroundColor: theme.emerald,
          borderRadius: 8,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { labels: { color: theme.text, usePointStyle: true } } },
      scales: {
        x: { ticks: { color: theme.text }, grid: { display: false } },
        y: { ticks: { color: theme.text }, grid: { color: theme.grid } },
      },
    },
  });

  const breaches = agg.monthCatRows
    .filter((r) => r.status === "Breached")
    .sort((a, b) => a.remaining - b.remaining)
    .slice(0, 5);
  const breachList = document.getElementById("breachList");
  breachList.innerHTML = "";
  if (breaches.length === 0) {
    breachList.innerHTML = "<li><span>All clear! No breaches in this view</span><span>🎉</span></li>";
  } else {
    breaches.forEach((b) => {
      const li = document.createElement("li");
      li.innerHTML = `<span>${b.month} · ${catLabel(b.category)}</span><strong>Over by ${fmtINR(Math.abs(b.remaining))}</strong>`;
      breachList.appendChild(li);
    });
  }

  document.getElementById("budgetRowsBadge").textContent = `${agg.monthCatRows.length} rows`;
  const tbody = document.querySelector("#budgetMatrixTable tbody");
  tbody.innerHTML = "";
  agg.monthCatRows.forEach((r) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${r.month}</td>
      <td><strong>${catLabel(r.category)}</strong></td>
      <td class="num">${r.txns}</td>
      <td class="num">${fmtINR(r.net)}</td>
      <td class="num">${fmtINR(r.budget)}</td>
      <td class="num">${fmtINR(r.remaining)}</td>
      <td>${renderUtilBar(r.util)}</td>
      <td><span class="status-pill ${r.status === "Breached" ? "breached" : "within"}">${r.status}</span></td>
    `;
    tbody.appendChild(tr);
  });
}

function runPlsqlCheck() {
  const month = document.getElementById("plsqlMonth").value;
  const cat = document.getElementById("plsqlCategory").value;
  const budgetRow = state.raw.budgets.find((b) => b.Month === month && b.Category === cat);
  const out = document.getElementById("plsqlOutput");

  if (!budgetRow) {
    out.textContent = `No budget found for ${month} / ${cat}`;
    return;
  }

  const net = state.raw.expenses
    .filter((e) => e.Month === month && e.Category === cat)
    .reduce((acc, e) => acc + (e.TransactionType === "Refund" ? -num(e.Amount) : num(e.Amount)), 0);

  const budgetAmt = num(budgetRow.BudgetAmount);
  const status = net > budgetAmt ? "BREACHED" : "WITHIN BUDGET";
  out.textContent =
    `SQL> EXEC CHECK_MONTHLY_BUDGET(DATE '${month}-01', '${cat}');\n` +
    `${status}: ${cat} in ${month} spent ${net.toFixed(2)} against budget ${budgetAmt.toFixed(2)}`;
}

function renderQualityCards() {
  const q = state.raw.quality || {};
  const cards = [
    ["Rows Read", q.RowsRead ?? 0, "📥"],
    ["Rows Retained", q.RowsCleaned ?? 0, "✅"],
    ["Auto-Categorised", q.CategorisedByDescriptionRule ?? 0, "🏷️"],
    ["Defaulted to Other", q.DefaultedToOther ?? 0, "📦"],
    ["Boundary Dates", q.BoundaryDateRows ?? 0, "📅"],
  ];
  const grid = document.getElementById("qualityGrid");
  grid.innerHTML = cards
    .map(
      ([label, value, icon]) => `
      <article class="kpi-card">
        <div class="kpi-top">
          <span class="kpi-label">${label}</span>
          <span class="kpi-icon indigo">${icon}</span>
        </div>
        <strong class="kpi-value">${value}</strong>
      </article>`
    )
    .join("");
}

function renderTransactionsTable() {
  const { expenses } = getFilteredData();
  const q = state.filters.search;
  const filtered = q
    ? expenses.filter((r) =>
        `${r.TransactionID} ${r.Description} ${r.Category} ${r.PaymentMethod} ${r.Notes}`
          .toLowerCase()
          .includes(q)
      )
    : expenses;

  document.getElementById("txCountBadge").textContent = `${filtered.length} rows`;
  const tbody = document.querySelector("#txTable tbody");
  tbody.innerHTML = "";

  filtered.forEach((r) => {
    const isRefund = r.TransactionType === "Refund";
    const isRule = r.CategorisationMethod !== "Provided";
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>#${r.TransactionID}</td>
      <td>${fmtHumanDate(r.TransactionDate)}</td>
      <td>${r.Description}</td>
      <td><strong>${catLabel(r.Category)}</strong></td>
      <td><span class="status-pill ${isRule ? "rule" : "within"}">${r.CategorisationMethod}</span></td>
      <td>${payLabel(r.PaymentMethod)}</td>
      <td><span class="status-pill ${isRefund ? "refund" : "expense"}">${r.TransactionType}</span></td>
      <td class="num">${isRefund ? "−" : ""}${fmtINR(r.Amount)}</td>
      <td>${r.Notes || "—"}</td>
    `;
    tbody.appendChild(tr);
  });
}

init();
