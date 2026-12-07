import fs from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const ROOT = process.cwd();
const PRESENTATION_DIR = path.join(ROOT, 'presentation');
const BUILD_DIR = path.join(PRESENTATION_DIR, '.build');
const RENDER_DIR = path.join(BUILD_DIR, 'renders');
const FINAL_PPTX = path.join(PRESENTATION_DIR, 'project_presentation.pptx');
const VALIDATION_WORKSPACE = path.join(process.env.TEMP ?? path.join(ROOT, '.tmp'), `ExpenseTrackerPresentation-${Date.now()}`);
const VALIDATION_CANDIDATE = path.join(VALIDATION_WORKSPACE, 'candidate.pptx');
const VALIDATION_FINAL = path.join(VALIDATION_WORKSPACE, 'output/project_presentation.pptx');
const VALIDATION_RECEIPT = path.join(VALIDATION_WORKSPACE, 'validation/project_presentation.validation.json');
const RUNTIME = 'C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1201-1055-0_26.1201.1055.0_x64__3k8sg7r9htsxt/dependencies';
const NODE_MODULES = path.join(RUNTIME, 'node/node_modules');
const ARTIFACT_MODULE = path.join(NODE_MODULES, '@oai/artifact-tool/dist/artifact_tool.mjs');
const SKILL_DIR = 'C:/Users/tusha/.codex/plugins/cache/openai-primary-runtime/presentations/26.1201.11735/skills/presentations';
const PYTHON = path.join(RUNTIME, 'python/python.exe');
process.env.RUNTIME_NODE = path.join(RUNTIME, 'node/bin/node.exe');
process.env.RUNTIME_NODE_MODULES = NODE_MODULES;
process.env.RUNTIME_BIN_DIR = path.join(RUNTIME, 'bin');
process.env.RUNTIME_PYTHON = PYTHON;

const { Presentation, PresentationFile } = await import(pathToFileURL(ARTIFACT_MODULE).href);
const helpers = await import(pathToFileURL(path.join(SKILL_DIR, 'container_tools/artifact_tool_utils.mjs')).href);
const layoutHelpers = await import(pathToFileURL(path.join(SKILL_DIR, 'container_tools/native_layout_slots.mjs')).href);
const { resolvePresentationFont, applyPresentationChartFont, resolvePresentationSlideCount } = helpers;
const { defineLayoutSlot, fillLayoutSlot, addSlideNumber } = layoutHelpers;

const FONT = resolvePresentationFont();
const COLORS = {
  ink: '#17324D',
  muted: '#596B78',
  teal: '#2A8C82',
  tealLight: '#E4F2EF',
  amber: '#D6A043',
  coral: '#CE765C',
  green: '#5E9C78',
  pale: '#F7F7F2',
  white: '#FFFFFF',
  line: '#E0E5E2',
  redPale: '#F7E9E5',
  bluePale: '#E9EFF4',
};

function parseCsv(text) {
  const rows = [];
  let row = [];
  let cell = '';
  let quoted = false;
  for (let i = 0; i < text.length; i += 1) {
    const char = text[i];
    if (quoted && char === '"' && text[i + 1] === '"') {
      cell += '"';
      i += 1;
    } else if (char === '"') {
      quoted = !quoted;
    } else if (char === ',' && !quoted) {
      row.push(cell);
      cell = '';
    } else if ((char === '\n' || char === '\r') && !quoted) {
      if (char === '\r' && text[i + 1] === '\n') i += 1;
      row.push(cell);
      if (row.some(value => value !== '')) rows.push(row);
      row = [];
      cell = '';
    } else {
      cell += char;
    }
  }
  if (cell !== '' || row.length) {
    row.push(cell);
    rows.push(row);
  }
  const headers = rows.shift() ?? [];
  return rows.map(values => Object.fromEntries(headers.map((header, index) => [header, values[index] ?? ''])));
}

async function readCsv(relativePath) {
  return parseCsv(await fs.readFile(path.join(ROOT, relativePath), 'utf8'));
}

function num(row, key) {
  return Number(row[key] ?? 0);
}

const monthly = await readCsv('data/processed/monthly_summary.csv');
const categories = await readCsv('data/processed/category_summary.csv');
const comparison = await readCsv('data/processed/budget_comparison.csv');
const payments = await readCsv('data/processed/payment_method_summary.csv');
const quality = JSON.parse(await fs.readFile(path.join(ROOT, 'reports/data_quality_report.json'), 'utf8'));

const gross = monthly.reduce((sum, row) => sum + num(row, 'GrossExpenses'), 0);
const refunds = monthly.reduce((sum, row) => sum + num(row, 'Refunds'), 0);
const net = monthly.reduce((sum, row) => sum + num(row, 'NetSpending'), 0);
const totalBudget = monthly.reduce((sum, row) => sum + num(row, 'TotalBudget'), 0);
const breaches = comparison.filter(row => row.BudgetStatus === 'Breached').length;
const txCount = monthly.reduce((sum, row) => sum + num(row, 'TransactionCount'), 0);
const topCategory = categories[0];
const topMonth = [...monthly].sort((a, b) => num(b, 'NetSpending') - num(a, 'NetSpending'))[0];
const topPayment = [...payments].sort((a, b) => num(b, 'NetSpending') - num(a, 'NetSpending'))[0];
const firstMonth = monthly[0];
const lastMonth = monthly.at(-1);
const change = num(lastMonth, 'NetSpending') - num(firstMonth, 'NetSpending');
const changePct = change / num(firstMonth, 'NetSpending') * 100;
const breachPct = breaches / comparison.length * 100;
const categoryBudget = new Map();
for (const row of comparison) {
  const existing = categoryBudget.get(row.Category) ?? { actual: 0, budget: 0 };
  existing.actual += num(row, 'NetSpending');
  existing.budget += num(row, 'BudgetAmount');
  categoryBudget.set(row.Category, existing);
}

const money = value => `₹${Number(value).toLocaleString('en-IN', { maximumFractionDigits: 0 })}`;
const money2 = value => `₹${Number(value).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;

const presentation = Presentation.create({ slideSize: { width: 1280, height: 720 } });
const master = presentation.masters.add('Expense tracker content master');
const bodyLayout = presentation.layouts.add('Expense tracker body');
bodyLayout.setParentLayoutId(master.id);
const titleSlot = defineLayoutSlot(bodyLayout, {
  name: 'Slide title', type: 'title', index: 0,
  position: { left: 72, top: 42, width: 1120, height: 50 },
  style: { typeface: FONT, fontSize: '30pt', color: COLORS.ink, bold: true, insets: 0, verticalAlignment: 'middle' },
});
const subtitleSlot = defineLayoutSlot(bodyLayout, {
  name: 'Slide subtitle', type: 'subtitle', index: 1,
  position: { left: 74, top: 100, width: 1120, height: 42 },
  style: { typeface: FONT, fontSize: '14pt', color: COLORS.muted, insets: 0, verticalAlignment: 'top' },
});
addSlideNumber(master, {
  position: { left: 1182, top: 674, width: 34, height: 22 },
  style: { typeface: FONT, fontSize: '10pt', color: COLORS.muted, alignment: 'right', insets: 0 },
});

function addText(slide, name, x, y, w, h, text, size = 14, color = COLORS.ink, options = {}) {
  const shape = slide.shapes.add({
    geometry: 'textbox', name,
    position: { left: x, top: y, width: w, height: h },
    fill: 'none', line: { style: 'solid', fill: 'none', width: 0 },
  });
  shape.text = String(text);
  shape.text.style = {
    typeface: FONT,
    fontSize: `${size}pt`,
    color,
    insets: 0,
    verticalAlignment: options.verticalAlignment ?? 'middle',
    alignment: options.alignment ?? 'left',
    bold: options.bold ?? false,
    italic: options.italic ?? false,
    ...options.style,
  };
  return shape;
}

function addRect(slide, name, x, y, w, h, fill, options = {}) {
  return slide.shapes.add({
    geometry: options.geometry ?? 'roundRect', name,
    position: { left: x, top: y, width: w, height: h },
    fill,
    line: { style: 'solid', fill: options.stroke ?? 'none', width: options.stroke ? 1 : 0 },
  });
}

function addCard(slide, name, x, y, w, h, fill = COLORS.white, stroke = COLORS.line) {
  addRect(slide, name, x, y, w, h, fill, { stroke });
}

function addPill(slide, name, x, y, w, text, fill, textColor = COLORS.ink) {
  addRect(slide, `${name}-surface`, x, y, w, 30, fill);
  addText(slide, `${name}-label`, x + 10, y + 1, w - 20, 28, text, 10, textColor, { bold: true, alignment: 'center' });
}

function addKpi(slide, name, x, y, w, h, label, value, note, accent = COLORS.teal) {
  addCard(slide, `${name}-card`, x, y, w, h);
  addRect(slide, `${name}-accent`, x, y, 7, h, accent, { geometry: 'rect' });
  addText(slide, `${name}-label`, x + 20, y + 13, w - 36, 22, label.toUpperCase(), 10, COLORS.muted, { bold: true });
  addText(slide, `${name}-value`, x + 20, y + 39, w - 36, 38, value, 23, COLORS.ink, { bold: true });
  if (note) addText(slide, `${name}-note`, x + 20, y + h - 30, w - 36, 20, note, 10, COLORS.muted);
}

function addBullet(slide, name, x, y, w, text, color = COLORS.ink, bulletColor = COLORS.teal, size = 13) {
  addRect(slide, `${name}-bullet`, x, y + 8, 8, 8, bulletColor, { geometry: 'ellipse' });
  addText(slide, `${name}-text`, x + 20, y, w - 20, 39, text, size, color, { verticalAlignment: 'top' });
}

function addConnector(slide, name, x1, y1, x2, y2, color = COLORS.line) {
  return slide.shapes.add({
    geometry: 'line', name,
    position: { left: Math.min(x1, x2), top: Math.min(y1, y2), width: Math.abs(x2 - x1), height: Math.abs(y2 - y1) },
    fill: 'none', line: { style: 'solid', fill: color, width: 2 },
  });
}

function bodySlide(title, subtitle, notes) {
  const slide = presentation.slides.add({ layoutId: bodyLayout.id, background: { fill: COLORS.pale } });
  fillLayoutSlot(slide, titleSlot, title);
  fillLayoutSlot(slide, subtitleSlot, subtitle);
  addRect(slide, 'Header accent', 74, 150, 58, 4, COLORS.teal, { geometry: 'rect' });
  addText(slide, 'Project footer', 72, 674, 780, 20, 'PERSONAL EXPENSE TRACKER  •  SYNTHETIC ACADEMIC SAMPLE', 8, COLORS.muted, { bold: true });
  slide.speakerNotes.text = notes;
  return slide;
}

function chartCommon(chart) {
  chart.chartFill = 'none';
  chart.chartLine = { style: 'solid', fill: 'none', width: 0 };
  chart.plotAreaFill = 'none';
  applyPresentationChartFont(chart, { fontFamily: FONT });
  return chart;
}

// 1 — Cover
{
  const slide = presentation.slides.add({ background: { fill: '#F5EBDD' } });
  const cover = path.join(PRESENTATION_DIR, 'assets/expense-tracker-cover.png');
  slide.images.add({ blob: new Uint8Array(await fs.readFile(cover)), contentType: 'image/png', alt: 'Illustrated phone, notebook, receipts, calculator and coin jar for personal finance tracking', fit: 'cover', position: { left: 0, top: 0, width: 1280, height: 720 } });
  addPill(slide, 'Project tag', 80, 94, 270, 'DATA ANALYTICS  ·  PROJECT 09', COLORS.tealLight, COLORS.ink);
  addText(slide, 'Cover title', 78, 190, 390, 168, 'Personal\nExpense Tracker', 34, COLORS.ink, { bold: true, verticalAlignment: 'top' });
  addRect(slide, 'Cover accent', 80, 378, 76, 5, COLORS.teal, { geometry: 'rect' });
  addText(slide, 'Cover subtitle', 80, 405, 400, 58, 'Spending and monthly budget insights', 16, COLORS.muted, { verticalAlignment: 'top' });
  addText(slide, 'Cover scope', 80, 506, 460, 52, 'Python  ·  Oracle SQL / PL/SQL  ·  Power BI build guide', 11, COLORS.ink, { bold: true, verticalAlignment: 'top' });
  addText(slide, 'Cover sample note', 80, 577, 450, 34, 'Synthetic INR dataset  |  January–June 2026', 11, COLORS.muted);
  slide.speakerNotes.text = 'Introduce this as an academic analytics project built from a deterministic synthetic dataset. Explain that Python processing and tests are complete. Oracle scripts are prepared but DDL could not run in the restricted FreeSQL schema. Power BI datasets, DAX and dashboard steps are prepared; a genuine PBIX still needs Power BI Desktop.';
}

// 2 — Problem and objective
{
  const slide = bodySlide('Why personal budgets need a clear view', 'A small analytics workflow can turn scattered transaction rows into decisions a student can explain', 'The project focuses on a familiar financial problem: expenses, refunds, categories and monthly limits are hard to compare consistently when records are spread across files. The objective is a simple end-to-end project that cleans data, applies transparent rules, produces reconciled analysis and prepares an interactive dashboard model.');
  addCard(slide, 'Problem card', 72, 184, 520, 404, COLORS.white);
  addPill(slide, 'Problem label', 98, 208, 138, 'THE PROBLEM', COLORS.bluePale);
  addText(slide, 'Problem heading', 98, 258, 438, 58, 'A total alone does not explain spending', 21, COLORS.ink, { bold: true, verticalAlignment: 'top' });
  addBullet(slide, 'Problem 1', 100, 335, 446, 'Blank or inconsistent categories make reports harder to trust.');
  addBullet(slide, 'Problem 2', 100, 390, 446, 'Refunds can be mistaken for new spending if signs are unclear.');
  addBullet(slide, 'Problem 3', 100, 445, 446, 'Monthly totals do not show whether a category exceeded its budget.');
  addBullet(slide, 'Problem 4', 100, 500, 446, 'Different tools need one shared date, category and refund definition.');
  addCard(slide, 'Objective card', 620, 184, 588, 404, '#EEF5F1');
  addPill(slide, 'Objective label', 646, 208, 155, 'THE OBJECTIVE', '#D7EBE2');
  addText(slide, 'Objective heading', 646, 258, 505, 58, 'Build a traceable path from CSV to insight', 21, COLORS.ink, { bold: true, verticalAlignment: 'top' });
  const stages = [
    ['01', 'Clean', 'validate records'], ['02', 'Analyze', 'net spend + budgets'], ['03', 'Model', 'Oracle-ready data'], ['04', 'Present', 'Power BI build guide'],
  ];
  stages.forEach((stage, i) => {
    const x = 650 + i * 132;
    addRect(slide, `Objective stage ${i + 1}`, x, 370, 112, 106, COLORS.white, { stroke: '#D8E4DE' });
    addText(slide, `Objective stage ${i + 1} number`, x + 13, 383, 86, 22, stage[0], 10, COLORS.teal, { bold: true });
    addText(slide, `Objective stage ${i + 1} title`, x + 13, 414, 86, 27, stage[1], 15, COLORS.ink, { bold: true });
    addText(slide, `Objective stage ${i + 1} text`, x + 13, 444, 88, 28, stage[2], 9, COLORS.muted, { verticalAlignment: 'top' });
  });
  addText(slide, 'Objective note', 650, 510, 500, 38, 'Each output is reproducible from the included sample inputs.', 12, COLORS.muted);
}

// 3 — Dataset scope
{
  const slide = bodySlide('A reproducible six month dataset', 'The project creates its own realistic sample; no personal or external transaction data is used', 'Dataset counts and dates come from the generated raw CSVs and quality report. The sample generator is deterministic. Six rows start without categories and receive rule-based labels during cleaning.');
  const cards = [
    ['Transactions', String(txCount), '40 per month'],
    ['Coverage', '6 months', 'Jan–Jun 2026'],
    ['Categories', String(categories.length), 'including Other'],
    ['Budget rows', String(comparison.length), '10 categories × 6 months'],
    ['Refund rows', String(quality.RefundRows), 'positive stored amount'],
    ['Blank categories', String(quality.UncategorisedBeforeRules), 'assigned by rules'],
  ];
  const positions = [[72, 192], [452, 192], [832, 192], [72, 370], [452, 370], [832, 370]];
  cards.forEach((card, i) => addKpi(slide, `Dataset KPI ${i + 1}`, positions[i][0], positions[i][1], 348, 142, card[0], card[1], card[2], [COLORS.teal, COLORS.amber, COLORS.coral, COLORS.green, COLORS.teal, COLORS.amber][i]));
  addText(slide, 'Dataset footer note', 74, 552, 1080, 56, 'Fields include date, description, amount, category, payment method, transaction type and notes. Values are INR magnitudes; transaction type determines whether they raise or reduce net spending.', 12, COLORS.muted, { verticalAlignment: 'top' });
}

// 4 — Python workflow and data quality
{
  const slide = bodySlide('Python turns raw rows into verified summaries', 'The pipeline keeps its rules visible, produces reusable files and tests important edge cases', 'Python scripts use pandas and matplotlib. Cleaning validates required values and IDs, applies description keywords to missing categories and records exclusions. Analysis calculates expense, refund, net, budget and chart outputs. The generated sample contains no invalid rows, so invalid record handling is additionally covered by tests.');
  const steps = [
    ['01', 'Read', 'raw CSVs'], ['02', 'Validate', 'dates · IDs · amounts'], ['03', 'Classify', 'keyword rules'], ['04', 'Calculate', 'monthly · category · budget'], ['05', 'Export', 'reports · charts · SQL'],
  ];
  const startX = 74;
  steps.forEach((step, i) => {
    const x = startX + i * 226;
    addCard(slide, `Workflow ${i + 1}`, x, 202, 194, 114, i === 2 ? '#E4F2EF' : COLORS.white);
    addText(slide, `Workflow ${i + 1} number`, x + 16, 218, 160, 18, step[0], 10, COLORS.teal, { bold: true });
    addText(slide, `Workflow ${i + 1} title`, x + 16, 245, 164, 26, step[1], 15, COLORS.ink, { bold: true });
    addText(slide, `Workflow ${i + 1} detail`, x + 16, 276, 164, 32, step[2], 10, COLORS.muted, { verticalAlignment: 'top' });
    if (i < steps.length - 1) addConnector(slide, `Workflow connector ${i + 1}`, x + 196, 259, x + 219, 259, COLORS.teal);
  });
  addCard(slide, 'Quality panel', 74, 354, 552, 220);
  addText(slide, 'Quality panel title', 98, 375, 490, 34, 'Quality report for this run', 17, COLORS.ink, { bold: true });
  addPill(slide, 'Quality pass', 98, 420, 110, '0 EXCLUDED', COLORS.tealLight, COLORS.teal);
  addText(slide, 'Quality retained', 98, 474, 210, 42, `${txCount} / ${txCount} rows retained`, 15, COLORS.ink, { bold: true });
  addText(slide, 'Quality boundary', 98, 518, 470, 30, `${quality.BoundaryDateRows} transactions fall on a month boundary date`, 11, COLORS.muted);
  addCard(slide, 'Python outputs panel', 654, 354, 554, 220, COLORS.white);
  addText(slide, 'Python outputs title', 680, 375, 500, 34, 'Outputs for review or reuse', 17, COLORS.ink, { bold: true });
  const outputs = ['Cleaned transaction CSV', 'Monthly / category / payment summaries', 'Budget comparison + quality report', 'Four charts + Oracle INSERT script'];
  outputs.forEach((item, i) => addBullet(slide, `Python output ${i + 1}`, 680, 423 + i * 36, 485, item, COLORS.ink, COLORS.green, 11));
}

// 5 — Oracle model and procedural logic
{
  const slide = bodySlide('Oracle model and budget check logic', 'The scripts are genuine Oracle SQL and PL/SQL; execution requires a schema with DDL privileges', 'The database design has CATEGORIES, EXPENSES and MONTHLY_BUDGETS with primary and foreign keys. Reporting views and queries are included. The PL/SQL procedure calculates net spending and compares it with the budget, handling invalid and missing values. Oracle FreeSQL accepted a read-only SELECT but rejected CREATE TABLE with ORA-01031; no project tables, insert script, views or procedure were executed.');
  const tables = [
    { x: 72, y: 204, w: 310, title: 'CATEGORIES', fields: ['CategoryID  ·  primary key', 'CategoryName  ·  unique'], fill: '#E9EFF4' },
    { x: 72, y: 370, w: 310, title: 'EXPENSES', fields: ['TransactionID  ·  primary key', 'TransactionDate  ·  DATE', 'CategoryID  ·  foreign key', 'Amount + TransactionType'], fill: '#E4F2EF' },
    { x: 416, y: 286, w: 320, title: 'MONTHLY_BUDGETS', fields: ['BudgetID  ·  primary key', 'Month + CategoryID', 'BudgetAmount  ·  INR'], fill: '#F5EEDD' },
  ];
  tables.forEach((table, i) => {
    addCard(slide, `Oracle table ${i + 1}`, table.x, table.y, table.w, 132, table.fill);
    addText(slide, `Oracle table ${i + 1} title`, table.x + 18, table.y + 14, table.w - 36, 25, table.title, 13, COLORS.ink, { bold: true });
    table.fields.forEach((field, j) => addText(slide, `Oracle table ${i + 1} field ${j + 1}`, table.x + 18, table.y + 47 + j * 20, table.w - 36, 18, field, 10, COLORS.muted));
  });
  addConnector(slide, 'Oracle relation category expenses', 382, 336, 384, 370, COLORS.teal);
  addConnector(slide, 'Oracle relation budgets category', 382, 269, 416, 328, COLORS.teal);
  addCard(slide, 'Procedure panel', 778, 204, 430, 300, COLORS.white);
  addText(slide, 'Procedure title', 804, 226, 374, 34, 'Budget check procedure', 17, COLORS.ink, { bold: true });
  const proc = ['Accept month + category', 'Sum expenses and subtract refunds', 'Fetch the matching monthly budget', 'Print within limit or breached', 'Handle invalid input / missing budget'];
  proc.forEach((item, i) => addBullet(slide, `Procedure step ${i + 1}`, 806, 276 + i * 38, 370, item, COLORS.ink, COLORS.teal, 11));
  addCard(slide, 'Oracle status', 778, 526, 430, 76, COLORS.redPale, '#E8CDC4');
  addText(slide, 'Oracle status title', 798, 537, 385, 21, 'Execution status: blocked by schema privilege', 11, '#8A4334', { bold: true });
  addText(slide, 'Oracle status body', 798, 562, 385, 25, 'FreeSQL CREATE TABLE returned ORA-01031; no totals claimed.', 9, '#8A4334');
}

// 6 — Financial definitions and mix
{
  const slide = bodySlide('A consistent sign convention drives every KPI', 'Expenses increase spending; refunds reduce it. The same definition is used in Python, SQL and the prepared Power BI measures', 'Totals and category mix are from the Python output. Refund amounts are stored as positive magnitudes, then subtracted. Budget utilisation is net spending divided by the corresponding budget. These are generated sample values only.');
  addKpi(slide, 'Gross expenses', 72, 184, 252, 112, 'Gross expenses', money2(gross), 'expense transactions', COLORS.teal);
  addKpi(slide, 'Refund total', 342, 184, 252, 112, 'Refunds', money2(refunds), 'reduce net spending', COLORS.coral);
  addKpi(slide, 'Net spending total', 612, 184, 252, 112, 'Net spending', money2(net), 'gross less refunds', COLORS.ink);
  addKpi(slide, 'Budget sum', 882, 184, 326, 112, 'Six month budget', money2(totalBudget), '60 category-month budgets', COLORS.amber);
  addCard(slide, 'Category mix card', 72, 322, 552, 286);
  addText(slide, 'Category mix title', 96, 338, 490, 28, 'Where net spending is concentrated', 16, COLORS.ink, { bold: true });
  const sortedCategories = [...categories].sort((a, b) => num(b, 'NetSpending') - num(a, 'NetSpending'));
  const topFive = sortedCategories.slice(0, 5);
  const topFiveTotal = topFive.reduce((sum, row) => sum + num(row, 'NetSpending'), 0);
  const restTotal = net - topFiveTotal;
  const mixLabels = [...topFive.map(row => row.Category), 'Other'];
  const mixValues = [...topFive.map(row => Number((num(row, 'NetSpending') / net).toFixed(6))), Number((restTotal / net).toFixed(6))];
  const mixPalette = [COLORS.ink, COLORS.teal, COLORS.amber, COLORS.coral, COLORS.green, '#9AAFB9'];
  const mix = slide.charts.add('bar', {
    position: { left: 96, top: 378, width: 492, height: 202 },
    categories: mixLabels,
    series: [{ name: 'Net spending share', values: mixValues, points: mixPalette.map((fill, idx) => ({ idx, fill })) }],
    hasLegend: false,
    barOptions: { direction: 'column', grouping: 'clustered', varyColors: true, gapWidth: 50 },
    dataLabels: { visible: true, showPercent: false, showValue: true, showCategoryName: false, numberFormatCode: '0.0%', position: 'top', textStyle: { typeface: FONT, fontSize: 16, fill: COLORS.ink } },
    xAxis: { textStyle: { typeface: FONT, fontSize: 14, fill: COLORS.muted }, line: { style: 'solid', fill: COLORS.line, width: 1 }, majorGridlines: null },
    yAxis: { numberFormatCode: '0%', min: 0, max: 0.3, majorUnit: 0.1, textStyle: { typeface: FONT, fontSize: 14, fill: COLORS.muted }, line: { style: 'solid', fill: 'none', width: 0 }, majorGridlines: { style: 'solid', fill: '#E8ECEA', width: 1 } },
  });
  chartCommon(mix);
  addText(slide, 'Category share note', 98, 581, 480, 16, 'Top five categories shown separately; remaining categories are grouped as Other.', 8, COLORS.muted);
  addCard(slide, 'Financial rules card', 654, 322, 554, 286, COLORS.white);
  addText(slide, 'Financial rules title', 680, 338, 500, 28, 'Shared calculation rules', 16, COLORS.ink, { bold: true });
  addText(slide, 'Formula gross', 680, 386, 480, 34, 'Gross = sum of Expense amounts', 13, COLORS.ink, { bold: true });
  addText(slide, 'Formula refunds', 680, 426, 480, 34, 'Refunds = sum of Refund amounts', 13, COLORS.ink, { bold: true });
  addRect(slide, 'Formula net box', 680, 472, 485, 55, COLORS.tealLight);
  addText(slide, 'Formula net', 699, 482, 445, 35, 'Net spending = gross − refunds', 16, COLORS.ink, { bold: true });
  addText(slide, 'Formula budget', 680, 540, 492, 45, 'Utilisation = net ÷ budget  ·  Breach when net > budget', 11, COLORS.muted, { verticalAlignment: 'top' });
}

// 7 — Power BI model and completion status
{
  const slide = bodySlide('Power BI is prepared for a manual final build', 'The dashboard specification, model inputs, theme and DAX are ready; this project does not include a PBIX', 'Power BI Desktop was not installed. The official Microsoft Store page was reachable, but the browser security review rejected opening the Store app. No alternate installation route was attempted. Therefore no model relationships, DAX execution, slicer behavior or rendered report were verified in Power BI. Use the included dashboard guide and four processed CSVs to complete the genuine PBIX in Desktop.');
  const pages = [
    { title: '01  Financial overview', text: 'KPI cards\nMonthly trend\nCategory mix\nActual vs budget', color: '#E4F2EF' },
    { title: '02  Category analysis', text: 'Spend contribution\nCategory budget use\nHighest category\nPayment method view', color: '#E9EFF4' },
    { title: '03  Budget monitoring', text: 'Breached categories\nBudget remaining\nMonthly comparison\nUtilisation %', color: '#F5EEDD' },
  ];
  pages.forEach((page, i) => {
    const x = 72 + i * 386;
    addCard(slide, `Power BI page ${i + 1}`, x, 194, 354, 202, page.color);
    addText(slide, `Power BI page ${i + 1} title`, x + 22, 213, 310, 32, page.title, 15, COLORS.ink, { bold: true });
    addText(slide, `Power BI page ${i + 1} contents`, x + 22, 259, 305, 108, page.text, 13, COLORS.muted, { verticalAlignment: 'top' });
  });
  addCard(slide, 'Power BI interactions', 72, 420, 536, 154, COLORS.white);
  addText(slide, 'Power BI interactions title', 96, 439, 470, 28, 'Model interactions specified', 15, COLORS.ink, { bold: true });
  addPill(slide, 'Month slicer', 98, 486, 104, 'MONTH', COLORS.bluePale);
  addPill(slide, 'Category slicer', 217, 486, 120, 'CATEGORY', COLORS.tealLight);
  addPill(slide, 'Payment slicer', 352, 486, 170, 'PAYMENT METHOD', '#F5EEDD');
  addText(slide, 'Power BI drill note', 98, 527, 468, 30, 'Transaction drill-through is described in the build guide.', 10, COLORS.muted);
  addCard(slide, 'Power BI status', 638, 420, 570, 154, COLORS.redPale, '#E8CDC4');
  addText(slide, 'Power BI status title', 662, 439, 522, 28, 'External tool step remains open', 15, '#8A4334', { bold: true });
  addText(slide, 'Power BI status body', 662, 480, 520, 66, 'Desktop was absent. Store handoff was rejected by the browser security review. A real PBIX still needs to be created and refreshed in Power BI Desktop.', 11, '#8A4334', { verticalAlignment: 'top' });
}

// 8 — Findings and trend
{
  const slide = bodySlide('Sample insights show where spending concentrates', 'These are findings from the deterministic academic sample, not claims about real consumer behavior', 'Source: data/processed/monthly_summary.csv, category_summary.csv and payment_method_summary.csv. Net spending increased by 12.2% from January to June. June is the highest net month. Travel is the largest category. UPI is the largest payment method.');
  addCard(slide, 'Monthly trend card', 72, 190, 744, 390, COLORS.white);
  addText(slide, 'Monthly trend chart title', 98, 208, 680, 30, 'Monthly net spending (INR)', 16, COLORS.ink, { bold: true });
  const trend = slide.charts.add('line', {
    position: { left: 92, top: 250, width: 700, height: 300 },
    categories: monthly.map((row, index) => ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun'][index]),
    series: [{ name: 'Net spending', values: monthly.map(row => Number(num(row, 'NetSpending').toFixed(2))), line: { style: 'solid', fill: COLORS.teal, width: 3 }, marker: { symbol: 'circle', size: 7, fill: COLORS.teal, line: { style: 'solid', fill: COLORS.white, width: 1 } } }],
    hasLegend: false,
    lineOptions: { smooth: false },
    xAxis: { textStyle: { typeface: FONT, fontSize: 16, fill: COLORS.muted }, line: { style: 'solid', fill: COLORS.line, width: 1 }, majorGridlines: null },
    yAxis: { numberFormatCode: '₹#,##0', textStyle: { typeface: FONT, fontSize: 16, fill: COLORS.muted }, line: { style: 'solid', fill: 'none', width: 0 }, majorGridlines: { style: 'solid', fill: '#E8ECEA', width: 1 } },
  });
  chartCommon(trend);
  addKpi(slide, 'Net change KPI', 842, 190, 366, 110, 'Jan → Jun change', `${changePct >= 0 ? '+' : ''}${changePct.toFixed(1)}%`, `${money2(change)} net change`, COLORS.teal);
  addKpi(slide, 'Highest month KPI', 842, 318, 366, 110, 'Highest net month', topMonth.Month, money2(num(topMonth, 'NetSpending')), COLORS.amber);
  addKpi(slide, 'Top category KPI', 842, 446, 366, 110, 'Largest category', topCategory.Category, `${money2(num(topCategory, 'NetSpending'))}  ·  ${num(topCategory, 'NetSpendSharePct').toFixed(1)}%`, COLORS.coral);
  addText(slide, 'Trend insight note', 96, 552, 680, 22, `UPI leads payment methods at ${money2(num(topPayment, 'NetSpending'))} net across ${num(topPayment, 'TransactionCount')} transactions.`, 10, COLORS.muted);
}

// 9 — Budget and verification
{
  const slide = bodySlide('Budget breaches are measurable and testable', 'A budget breach means net spending is strictly greater than the category-month budget', 'The comparison groups six months of actual net spending and budget by category for the chart. Monthly breach count is 21 of 60 category-month rows. The automated test suite covers uncategorised data, refund handling, month boundary dates, equality, missing/zero budgets, invalid dates, negative amounts, duplicates, empty input and invalid transaction types. Python totals reconcile to the generated CSV; Oracle and Power BI execution are not claimed.');
  addCard(slide, 'Budget chart card', 72, 190, 750, 392, COLORS.white);
  addText(slide, 'Budget chart title', 98, 207, 700, 30, 'Six month actual vs budget by category', 16, COLORS.ink, { bold: true });
  const budgetCats = [...categoryBudget.entries()].sort((a, b) => a[0].localeCompare(b[0]));
  const budgetChart = slide.charts.add('bar', {
    position: { left: 91, top: 246, width: 708, height: 314 },
    categories: budgetCats.map(([name]) => name),
    series: [
      { name: 'Actual net', values: budgetCats.map(([, values]) => Number(values.actual.toFixed(2))), fill: COLORS.teal },
      { name: 'Budget', values: budgetCats.map(([, values]) => Number(values.budget.toFixed(2))), fill: '#C9D6DD' },
    ],
    barOptions: { direction: 'bar', grouping: 'clustered', gapWidth: 55 },
    hasLegend: true,
    legend: { position: 'bottom', textStyle: { typeface: FONT, fontSize: 14, fill: COLORS.muted } },
    xAxis: { numberFormatCode: '₹#,##0', textStyle: { typeface: FONT, fontSize: 12, fill: COLORS.muted }, line: { style: 'solid', fill: COLORS.line, width: 1 }, majorGridlines: { style: 'solid', fill: '#E8ECEA', width: 1 } },
    yAxis: { textStyle: { typeface: FONT, fontSize: 14, fill: COLORS.ink }, line: { style: 'solid', fill: 'none', width: 0 }, majorGridlines: null },
  });
  chartCommon(budgetChart);
  addKpi(slide, 'Budget breach KPI', 850, 190, 358, 110, 'Breached rows', `${breaches} / ${comparison.length}`, `${breachPct.toFixed(1)}% of budget rows`, COLORS.coral);
  addCard(slide, 'Validation status panel', 850, 322, 358, 260, COLORS.white);
  addText(slide, 'Validation status title', 874, 342, 300, 30, 'Validation status', 16, COLORS.ink, { bold: true });
  addPill(slide, 'Python reconciliation pill', 874, 392, 174, 'PYTHON  ·  PASS', COLORS.tealLight, COLORS.teal);
  addText(slide, 'Python reconciliation detail', 874, 432, 300, 38, `${txCount} rows · gross, refunds and net reconcile`, 10, COLORS.muted, { verticalAlignment: 'top' });
  addPill(slide, 'Oracle unverified pill', 874, 480, 156, 'ORACLE  ·  NOT RUN', COLORS.redPale, '#8A4334');
  addPill(slide, 'Power BI pending pill', 1040, 480, 146, 'PBIX  ·  PENDING', '#F5EEDD', '#826528');
  addText(slide, 'Validation caveat', 874, 526, 300, 42, 'External-tool totals need a final run after setup.', 10, COLORS.muted, { verticalAlignment: 'top' });
}

// 10 — Demo sequence and close
{
  const slide = bodySlide('A concise route to a live demonstration', 'Show the working Python outputs first, then explain the prepared external-tool deliverables honestly', 'Suggested presenter sequence: regenerate the deterministic inputs; run the Python pipeline; show the cleaned data and insights; explain the Oracle table and budget procedure scripts and their access limitation; open the Power BI guide and describe the remaining manual PBIX build. Close by restating the shared refund sign convention and the test coverage.');
  const demoSteps = [
    ['01', 'Run the project', 'python python/generate_sample_data.py\npython python/main.py'],
    ['02', 'Explain the results', 'Open reports/analysis_insights.md\nShow the four generated charts'],
    ['03', 'Show the safeguards', 'Run python -m pytest -q\nReview reports/validation_report.md'],
    ['04', 'Present what remains', 'Open the Oracle scripts\nReview the Power BI build guide'],
  ];
  demoSteps.forEach((step, i) => {
    const x = 72 + i * 285;
    addCard(slide, `Demo step ${i + 1}`, x, 200, 258, 230, i === 3 ? '#F5EEDD' : COLORS.white);
    addText(slide, `Demo step ${i + 1} number`, x + 20, 220, 218, 24, step[0], 11, COLORS.teal, { bold: true });
    addText(slide, `Demo step ${i + 1} title`, x + 20, 258, 218, 31, step[1], 16, COLORS.ink, { bold: true });
    addText(slide, `Demo step ${i + 1} details`, x + 20, 306, 218, 96, step[2], 10, COLORS.muted, { verticalAlignment: 'top' });
  });
  addCard(slide, 'Closing point', 72, 466, 1136, 102, COLORS.ink, COLORS.ink);
  addText(slide, 'Closing point title', 100, 484, 1060, 31, 'One dataset. One financial definition. Clear limits on what was verified.', 20, COLORS.white, { bold: true });
  addText(slide, 'Closing point body', 100, 523, 1050, 26, 'Python pipeline + 11 passing tests  ·  Oracle scripts prepared  ·  genuine Power BI PBIX still needs Desktop', 11, '#D7E3E8');
}

await fs.mkdir(BUILD_DIR, { recursive: true });
await fs.mkdir(RENDER_DIR, { recursive: true });
await fs.mkdir(VALIDATION_WORKSPACE, { recursive: true });
await fs.mkdir(path.dirname(VALIDATION_FINAL), { recursive: true });
await fs.mkdir(path.dirname(VALIDATION_RECEIPT), { recursive: true });
const candidatePath = path.join(BUILD_DIR, 'candidate.pptx');
await (await PresentationFile.exportPptx(presentation)).save(candidatePath);

const rendered = await presentation.render();
let images;
if (Array.isArray(rendered)) images = rendered;
else if (rendered?.slides && Array.isArray(rendered.slides)) images = rendered.slides;
else if (rendered && typeof rendered[Symbol.iterator] === 'function') images = [...rendered];
else throw new Error(`Unexpected presentation.render result: ${Object.keys(rendered ?? {}).join(', ')}`);
for (let index = 0; index < images.length; index += 1) {
  const item = images[index];
  const blob = item?.blob ?? item?.data ?? item;
  const bytes = Buffer.from(await blob.arrayBuffer());
  await fs.writeFile(path.join(RENDER_DIR, `slide-${String(index + 1).padStart(2, '0')}.png`), bytes);
}

const requirements = {
  requestedSlideCount: 9,
  requiredNativeChartOwnerSlides: [6, 8, 9],
  nativeChartContracts: ['6:1:percent-distribution'],
  materializeLiteralChartWorkbooks: true,
  chartSources: {
    'ppt/slides/charts/chart1.xml': 'Values derived from data/processed/category_summary.csv. The top five category net spending shares are shown separately and remaining category shares are grouped as Other. Percent of total net spending is calculated by the Python analysis pipeline.',
    'ppt/slides/charts/chart2.xml': 'Monthly net spending values copied from data/processed/monthly_summary.csv, generated by python/main.py from the deterministic synthetic expense and budget inputs.',
    'ppt/slides/charts/chart3.xml': 'Category net spending and six-month summed budgets aggregated from data/processed/budget_comparison.csv, generated by python/main.py from the deterministic synthetic inputs.',
  },
};
const fontPolicy = { basis: 'default' };
const expectedSlideSizeEmu = '12192000,6858000';
await fs.copyFile(candidatePath, VALIDATION_CANDIDATE);
const { finalizePresentation } = await import(pathToFileURL(path.join(SKILL_DIR, 'container_tools/artifact_tool_utils.mjs')).href);
const result = await finalizePresentation({
  ...requirements,
  workspaceDir: VALIDATION_WORKSPACE,
  candidatePath: VALIDATION_CANDIDATE,
  finalPath: VALIDATION_FINAL,
  pythonExecutable: PYTHON,
  integrityValidatorPath: path.join(SKILL_DIR, 'container_tools/inspect_presentation_package_integrity.py'),
  layoutValidatorPath: path.join(SKILL_DIR, 'container_tools/inspect_presentation_layout_geometry.py'),
  layoutArgs: ['--expected-slide-size-emu', expectedSlideSizeEmu, '--validate-bullet-geometry'],
  fontPolicy,
  verifyArtifactToolImport: true,
  receiptPath: VALIDATION_RECEIPT,
});
await fs.copyFile(VALIDATION_FINAL, FINAL_PPTX);

const slideCount = resolvePresentationSlideCount({ requestedSlideCount: 9 });
console.log(JSON.stringify({ font: FONT, slideCount, renderCount: images.length, finalPath: FINAL_PPTX, result }, null, 2));
