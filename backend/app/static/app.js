"use strict";

const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));
const main = $("#main");
const dialog = $("#action-dialog");
const drawer = $("#mobile-nav");
const logoutButton = $("#logout-button");
const number = new Intl.NumberFormat(undefined, { maximumFractionDigits: 2 });
const utcDate = new Intl.DateTimeFormat(undefined, { month: "short", day: "numeric", timeZone: "UTC" });
const fullDate = new Intl.DateTimeFormat(undefined, { year: "numeric", month: "short", day: "numeric", timeZone: "UTC" });
const clock = new Intl.DateTimeFormat(undefined, { hour: "numeric", minute: "2-digit" });
const DAY = 86400000;
const escapeChars = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
const esc = value => String(value ?? "").replace(/[&<>"']/g, ch => escapeChars[ch]);
const fmt = value => number.format(value);
const sum = (rows, key) => rows.reduce((total, row) => total + row[key], 0);
const toMap = rows => new Map(rows.map(row => [row.id, row]));
const authScreen = $("#auth-screen");
const loginForm = $("#login-form");
const registerForm = $("#register-form");
const authMessage = $("#auth-message");
const authSwitch = $("#auth-switch");
let accessToken = null;

const drawings = {
  overview: '<rect x="3" y="3" width="7" height="7" rx="1.4"/><rect x="14" y="3" width="7" height="7" rx="1.4"/><rect x="3" y="14" width="7" height="7" rx="1.4"/><rect x="14" y="14" width="7" height="7" rx="1.4"/>',
  box: '<path d="m3 7 9-5 9 5v10l-9 5-9-5zM3 7l9 5 9-5M12 12v10M7.5 4.5l9 5v4"/>',
  warehouse: '<path d="M3 21V8l9-5 9 5v13M2 21h20M7 21V11h10v10M7 14h10M7 17h10"/>',
  suppliers: '<path d="M2 6h12v11H2zM14 10h4l4 4v3h-8"/><circle cx="6" cy="18" r="2.1"/><circle cx="18" cy="18" r="2.1"/>',
  stock: '<path d="m3 7 9-4 9 4-9 4zM3 12l9 4 9-4M3 17l9 4 9-4"/>',
  orders: '<path d="M6 3h12v18l-3-1.8-3 1.8-3-1.8L6 21zM9 7h6M9 11h6M9 15h3"/>',
  transfer: '<path d="M3 7h16m-4-4 4 4-4 4M21 17H5m4-4-4 4 4 4"/>',
  alert: '<path d="M10.5 4.2a1.7 1.7 0 0 1 3 0L21 17.8a1.8 1.8 0 0 1-1.5 2.7h-15A1.8 1.8 0 0 1 3 17.8zM12 8v5M12 16.3v.3"/>',
  analytics: '<path d="M3 3v18h18M7 17v-5m5 5V6m5 11v-7"/>',
  forecast: '<path d="M3 19V5m0 14h18M6 15l4-4 3 2 2-3M17 8l1-1m2-2 1-1" />',
  calendar: '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M7 3v5m10-5v5M3 10h18"/>',
  refresh: '<path d="M20 7a8.5 8.5 0 0 0-14-2L3 8m0-5v5h5M4 17a8.5 8.5 0 0 0 14 2l3-3m0 5v-5h-5"/>',
  workspace: '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M9 4v16"/>',
  menu: '<path d="M3 6h18M3 12h18M3 18h18"/>',
  close: '<path d="m6 6 12 12M18 6 6 18"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  search: '<circle cx="10.4" cy="10.4" r="6.3"/><path d="m15.1 15.1 5 5"/>',
  check: '<path d="m5 12 4 4 10-10"/>',
  info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5m0-9v.3"/>',
  sale: '<path d="M12 15V3m-4 4 4-4 4 4M4 12v7a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-7"/>',
  receive: '<path d="M12 3v12m-4-4 4 4 4-4M4 13v6a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-6"/>',
  history: '<path d="M3 11a9 9 0 1 1 1 6M3 5v6h6M12 7v5l3 2"/>',
  pin: '<path d="M19 10c0 5-7 11-7 11s-7-6-7-11a7 7 0 1 1 14 0z"/><circle cx="12" cy="10" r="2"/>'
};
function icon(name) {
  return `<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">${drawings[name]}</svg>`;
}

const brand = `<div class="brand"><svg class="brand-mark" viewBox="0 0 38 40" aria-hidden="true">
  <path d="m19 1 15 8.2-15 8.5L4 9.2z" fill="#249878"/>
  <path d="m3 12 14 7.9v16L3 28z" fill="#0f705b"/><path d="m35 12-14 7.9v16L35 28z" fill="#36aa80"/>
  <path d="m8.2 7 15 8.2 4.8-2.7L13 4.4z" fill="#a8dfc4"/>
  <path d="m8.2 24.6 5.5 3v3l-5.5-3z" fill="#93d7b9"/>
</svg><span>StockPilot</span></div>`;

const endpoints = {
  products: "/products", warehouses: "/warehouses", suppliers: "/suppliers",
  stock: "/stock", orders: "/orders", events: "/events", alerts: "/alerts/low-stock",
  movements: "/movements", analytics: "/analytics/movements", health: "/health"
};
const screens = {
  overview:   { label: "Overview", icon: "overview", keys: ["products", "warehouses", "stock", "alerts", "orders", "movements"] },
  products:   { label: "Products", icon: "box", keys: ["products", "stock"] },
  warehouses: { label: "Warehouses", icon: "warehouse", keys: ["warehouses", "stock", "products"] },
  suppliers:  { label: "Suppliers", icon: "suppliers", keys: ["suppliers"] },
  inventory:  { label: "Inventory", icon: "stock", keys: ["stock", "products", "warehouses"] },
  orders:     { label: "Orders", icon: "orders", keys: ["orders", "products", "warehouses", "suppliers"] },
  transfers:  { label: "Transfers", icon: "transfer", keys: ["products", "warehouses", "stock", "movements"] },
  alerts:     { label: "Low-stock alerts", icon: "alert", keys: ["alerts"] },
  analytics:  { label: "Movement analytics", icon: "analytics", keys: ["analytics", "warehouses"] },
  movements:  { label: "Movement history", icon: "history", keys: ["movements"] },
  forecast:   { label: "Forecast", icon: "forecast", keys: ["products", "warehouses"] },
  events:     { label: "Sales events", icon: "calendar", keys: ["events", "products", "warehouses"] }
};
const groups = [
  ["Workspace", ["overview", "products", "warehouses", "suppliers"]],
  ["Operations", ["inventory", "orders", "transfers"]],
  ["Insights", ["events", "alerts", "analytics", "forecast"]]
];

const filters = { period: 7, products: "", inventory: "", analytics: "", orders: "" };
let page = "overview";
let data = {};
let viewVersion = 0;
let dialogVersion = 0;
let forecastVersion = 0;
let forecastSelection = null;
let writeInProgress = false;
let noticeTimer;
const formDataSources = new WeakMap();

function navMarkup() {
  return groups.map(([title, keys]) => `<div class="nav-group"><h2 class="nav-title">${title}</h2>
    ${keys.map(key => `<button type="button" class="nav-item" data-page="${key}">${icon(screens[key].icon)}<span>${screens[key].label}</span>${key === "alerts" ? '<span class="nav-count" hidden></span>' : ""}</button>`).join("")}
  </div>`).join("");
}

const fieldNames = { product_id: "Product", warehouse_id: "Warehouse", from_warehouse_id: "Source warehouse", to_warehouse_id: "Destination warehouse", supplier_id: "Supplier", lead_days: "Lead time", reorder_level: "Reorder level", sku: "SKU", quantity: "Quantity", name: "Name", days: "Forecast days" };
function setAuthMode(mode) {
  const registering = mode === "register";
  loginForm.hidden = registering;
  registerForm.hidden = !registering;

  $("#auth-title").textContent = registering
    ? "Create manager account"
    : "Manager sign in";

  $("#auth-description").textContent = registering
    ? "Use your work email. You’ll need to verify it before signing in."
    : "Sign in to manage your inventory and sales.";

  authSwitch.textContent = registering
    ? "Already have an account? Sign in"
    : "Create a manager account";

  authMessage.textContent = "";
}

function showLogin(message = "") {
  authScreen.hidden = false;
  $(".sidebar").hidden = true;
  $(".shell").hidden = true;
  authMessage.textContent = message;
}

function showDashboard() {
  authScreen.hidden = true;
  $(".sidebar").hidden = false;
  $(".shell").hidden = false;
}
async function api(path, payload, method) {
  const options = { headers: { Accept: "application/json" }, cache: "no-store", signal: AbortSignal.timeout(20000) };
  if (accessToken && !path.startsWith("/auth/")) {
    options.headers.Authorization = `Bearer ${accessToken}`;
  }
  if (payload !== undefined) {
    options.method = method || "POST";
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(payload);
  } else if (method) {
    options.method = method;
  }
  let response;
  try {
    response = await fetch(path, options);
  } catch {
    throw new Error(payload === undefined
      ? "Couldn’t reach StockPilot. Check your connection and try again."
      : "The server did not confirm the request. Refresh the data to check whether it was saved before trying again.");
  }
  const result = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = result?.detail;
    if (Array.isArray(detail)) {
      throw new Error(detail.map(issue => {
        const field = issue.loc?.at(-1);
        return `${fieldNames[field] || field || "Field"} — ${issue.msg}`;
      }).join(". "));
    }
    if (detail === "Not enough stock for this sale") throw new Error("Not enough stock for this sale. Reduce the quantity or receive more stock at the selected warehouse.");
    if (detail === "Not enough stock at the source warehouse") throw new Error("Not enough stock at the source warehouse. Reduce the quantity or choose another source.");
    throw new Error(typeof detail === "string" ? detail : `StockPilot returned HTTP ${response.status}. Try refreshing the data.`);
  }
  if (result === null) throw new Error("StockPilot returned an unreadable response. Refresh the data to check the result.");
  return result;
}

function actionButton(label, action, primary = false, glyph = "plus", attrs = "") {
  return `<button type="button" class="button ${primary ? "primary" : "secondary"}" data-action="${action}" ${attrs}>${icon(glyph)}${esc(label)}</button>`;
}
function pageButton(label, target) {
  return `<button type="button" class="text-button" data-page="${target}">${esc(label)}</button>`;
}
function emptyState(glyph, title, description, action = "", tone = "neutral") {
  return `<div class="empty-state"><span class="state-icon ${tone}">${icon(glyph)}</span><h3>${esc(title)}</h3><p>${esc(description)}</p>${action}</div>`;
}
function loading(message) {
  return `<div class="loading-state" role="status">${esc(message)}</div>`;
}
function errorPanel(message, retry) {
  return `<section class="panel" role="alert">${emptyState("alert", "Couldn’t load this data", message, `<button class="button secondary" type="button" ${retry}>${icon("refresh")}Try again</button>`, "rose")}</section>`;
}
function notice(message) {
  clearTimeout(noticeTimer);
  $("#notices").innerHTML = `<div class="toast">${icon("check")}<span>${esc(message)}</span><button type="button" class="icon-button" data-dismiss aria-label="Dismiss message">${icon("close")}</button></div>`;
  noticeTimer = setTimeout(() => $("#notices").replaceChildren(), 6500);
}
function heading(title, description, actions = "") {
  return `<header class="page-heading"><div><h1>${esc(title)}</h1><p>${esc(description)}</p></div><div class="button-row">${actions}</div></header>`;
}
function panelHead(title, subtitle = "", tools = "") {
  return `<div class="panel-head"><div><h2>${esc(title)}</h2>${subtitle ? `<p>${esc(subtitle)}</p>` : ""}</div>${tools}</div>`;
}
function metric(label, value, note, glyph, color, target = "", good = false) {
  const tag = target ? "button" : "div";
  const attrs = target ? `type="button" data-page="${target}"` : "";
  return `<${tag} class="metric" ${attrs}><span class="metric-head"><span class="metric-label">${esc(label)}</span><span class="icon-tile ${color}">${icon(glyph)}</span></span>
    <strong class="metric-value">${fmt(value)}</strong>${note ? `<span class="metric-note ${good ? "good" : ""}">${esc(note)}</span>` : ""}</${tag}>`;
}
function item(name, glyph, color = "neutral", sub = "") {
  return `<div class="item"><span class="item-icon ${color}">${icon(glyph)}</span><span class="name">${esc(name)}${sub ? `<small class="meta">${esc(sub)}</small>` : ""}</span></div>`;
}
function badge(label, tone, glyph = "") {
  return `<span class="tag ${tone}">${glyph ? icon(glyph) : ""}${esc(label)}</span>`;
}
function table(label, columns, rows) {
  return `<div class="table-scroll" role="region" aria-label="${esc(label)}" tabindex="0"><table><caption class="visually-hidden">${esc(label)}</caption><thead><tr>${columns.map(column => {
    const [title, align] = Array.isArray(column) ? column : [column, ""];
    return `<th scope="col" class="${align}">${esc(title)}</th>`;
  }).join("")}</tr></thead><tbody>${rows.join("")}</tbody></table></div>`;
}
function selectOptions(options, selected) {
  return options.map(([value, label]) => `<option value="${esc(value)}"${String(value) === String(selected) ? " selected" : ""}>${esc(label)}</option>`).join("");
}
function filterSelect(label, key, options, selected) {
  return `<label class="select-wrap compact-select"><span class="visually-hidden">${esc(label)}</span><select data-filter="${key}">${selectOptions(options, selected)}</select></label>`;
}
function localTimestamp(value) {
  // The backend uses SQLite CURRENT_TIMESTAMP, which is UTC without an offset.
  const zoned = /Z$|[+-]\d\d:\d\d$/.test(value) ? value : value + "Z";
  const date = new Date(zoned);
  if (!Number.isFinite(date.getTime())) return esc(value);
  const day = date.toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" });
  return `<time class="nowrap" datetime="${esc(date.toISOString())}">${esc(day)}<span class="meta">${esc(clock.format(date))}</span></time>`;
}
function plural(count, singular, pluralWord = singular + "s") {
  return `${fmt(count)} ${count === 1 ? singular : pluralWord}`;
}

// Decorative carton illustration. The chart and balances below use API records.
function palletArt() {
  return `<svg class="hero-art" viewBox="0 0 420 170" preserveAspectRatio="xMaxYMid slice" aria-hidden="true" focusable="false">
    <defs>
      <pattern id="floor-grid" width="66" height="33" patternUnits="userSpaceOnUse"><path d="m0 0 66 33m0-33L0 33" fill="none" stroke="#b9e1c9" stroke-width=".7"/></pattern>
      <linearGradient id="grid-fade"><stop stop-color="white" stop-opacity="0"/><stop offset=".38" stop-color="white" stop-opacity=".65"/><stop offset="1" stop-color="white"/></linearGradient>
      <mask id="floor-mask"><path fill="url(#grid-fade)" d="M0 0h420v170H0z"/></mask>
      <g id="carton" stroke="#b6e7c7" stroke-linejoin="round" stroke-width="1.1">
        <path d="M0 0 34-17 68 0 34 17Z" fill="#459477"/><path d="M0 0 34 17v34L0 34Z" fill="#2a705b"/>
        <path d="m34 17 34-17v34L34 51Z" fill="#35896b"/>
        <path d="m14-7 7-3.5 34 17v10l-7 3.5v-10Z" fill="#98d2ac" stroke-width=".65"/>
        <path d="m5 20 14 7v7L5 27Z" fill="#a5d5b6" stroke="none"/>
        <path d="m8 23 .1 3m2-2 .1 3m2-2 .1 3m2-2 .1 3m2-2 .1 3" stroke="#316f57" stroke-width="1.1"/>
        <path d="m57 29 0-6m-2 3 2-3 2 1m3 2v-6m-2 3 2-3 2 1" fill="none" stroke-width="1"/>
      </g>
    </defs>
    <g mask="url(#floor-mask)" opacity=".23"><path fill="url(#floor-grid)" d="M0 0h420v170H0z"/></g>
    <g fill="none" stroke="#a7d7b6" opacity=".33" stroke-width=".9" stroke-dasharray="3 4"><path d="m109 111 60 30 37-18m94-94 48-24 52 26M152 44l30-15 30 15"/><circle cx="109" cy="111" r="2.5"/><circle cx="400" cy="31" r="2.5"/></g>
    <g transform="translate(10 -3)" stroke-linejoin="round">
      <path d="m178 113 81-40 83 41-82 41z" fill="#488a6f" stroke="#c0e5c8"/>
      <path d="m178 113 82 42v7l-82-42z" fill="#2d6451" stroke="#a0d3b0"/>
      <path d="m260 155 82-41v7l-82 41z" fill="#367b60" stroke="#a0d3b0"/>
      <path d="m184 123 10 5v5l-10-5zm32 16 10 5v5l-10-5zm32 16 10 5v5l-10-5zm19 3 10-5v5l-10 5zm29-15 10-5v5l-10 5zm29-14 10-5v5l-10 5z" fill="#a4cea9"/>
      <use href="#carton" x="226" y="64"/><use href="#carton" x="226" y="30"/>
      <use href="#carton" x="192" y="81"/><use href="#carton" x="260" y="81"/>
      <use href="#carton" x="260" y="47"/><use href="#carton" x="226" y="98"/>
    </g>
  </svg>`;
}

const movementTypes = {
  "stock received": ["Stock received", "mint", "receive"],
  purchase: ["Purchase", "mint", "receive"], sale: ["Sale", "blue", "sale"],
  "transfer in": ["Transfer in", "violet", "transfer"], "transfer out": ["Transfer out", "violet", "transfer"]
};
function movementTable(records, label) {
  if (!records.length) return emptyState("history", "No movements yet", "Receipts, orders and transfers appear here when stock changes.");
  return table(label, ["Movement", "Product", "Warehouse", ["Change", "num"], "Date"], records.map(row => {
    const [label, tone, glyph] = movementTypes[row.reason] || [row.reason, "neutral", "stock"];
    return `<tr><td>${badge(label, tone, glyph)}</td><td class="name">${esc(row.product)}</td><td>${esc(row.warehouse)}</td>
      <td class="num ${row.quantity_change < 0 ? "negative" : "positive"}">${row.quantity_change > 0 ? "+" : ""}${fmt(row.quantity_change)}</td><td>${localTimestamp(row.created_at)}</td></tr>`;
  }));
}

function dailySales(orders, days) {
  const now = new Date();
  const end = Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate());
  const daily = new Map();
  for (let offset = days - 1; offset >= 0; offset--) {
    daily.set(new Date(end - offset * DAY).toISOString().slice(0, 10), 0);
  }
  for (const order of orders) {
    const key = order.created_at.slice(0, 10);
    if (order.type === "sale" && daily.has(key)) daily.set(key, daily.get(key) + order.quantity);
  }
  return Array.from(daily, ([day, units]) => ({ day, units }));
}
function salesCard() {
  const daily = dailySales(data.orders, filters.period);
  const period = filterSelect("Sales activity period", "period", [7, 14, 30].map(n => [n, `Last ${n} days`]), filters.period);
  return `<section class="panel chart-panel">${panelHead("Sales activity", "Daily sales across all warehouses", period)}
    <div class="chart-body"><div class="chart-value"><strong>${fmt(sum(daily, "units"))}</strong><span>units sold</span></div>
    <div id="sales-plot" class="plot"></div>${sum(daily, "units") === 0 ? '<p class="field-hint">No sales recorded in this period.</p>' : ""}</div></section>`;
}
function drawSalesPlot() {
  const plot = $("#sales-plot");
  if (!plot) return;
  const daily = dailySales(data.orders, filters.period);
  const width = Math.max(210, Math.round(plot.clientWidth)), height = width < 400 ? 139 : 146;
  const left = 30, right = width - 18, top = 12, base = height - 26;
  const roughStep = Math.max(1, Math.max(...daily.map(row => row.units)) / 3);
  const magnitude = 10 ** Math.floor(Math.log10(roughStep));
  const step = ([1, 2, 5, 10].find(n => n * magnitude >= roughStep) || 10) * magnitude;
  const maximum = step * 3;
  const points = daily.map((row, i) => ({
    ...row, x: left + (right - left) * i / (daily.length - 1), y: base - (base - top) * row.units / maximum
  }));
  let line = `M${points[0].x} ${points[0].y}`;
  for (let i = 1; i < points.length; i++) {
    const previous = points[i - 1], current = points[i], middle = (previous.x + current.x) / 2;
    line += ` C${middle} ${previous.y}, ${middle} ${current.y}, ${current.x} ${current.y}`;
  }
  const grids = [0, 1, 2, 3].map(tick => {
    const y = base - tick * (base - top) / 3;
    return `<path class="plot-grid" d="M${left} ${y}H${right}"/><text class="plot-label" text-anchor="end" x="${left-8}" y="${y+4}">${fmt(tick*step)}</text>`;
  }).join("");
  const labelCount = width < 420 ? 4 : 7;
  const tickIndexes = new Set(Array.from({ length: labelCount }, (_, i) => Math.round(i * (points.length - 1) / (labelCount - 1))));
  const marks = points.map((point, i) => {
    const day = utcDate.format(new Date(point.day)), tip = `${day} · ${plural(point.units, "unit")}`;
    const label = tickIndexes.has(i) ? `<text class="plot-label" text-anchor="middle" x="${point.x}" y="${height - 4}">${esc(day)}</text>` : "";
    return `${label}<g class="plot-point"><circle class="plot-dot" cx="${point.x}" cy="${point.y}" r="${points.length > 14 ? 2 : 3.4}"/>
      <circle class="plot-hit" tabindex="0" role="img" aria-label="${esc(tip)}" data-tip="${esc(tip)}" data-x="${point.x / width * 100}" cx="${point.x}" cy="${point.y}" r="9"/></g>`;
  }).join("");
  plot.innerHTML = `<svg class="plot-svg" viewBox="0 0 ${width} ${height}" role="group" aria-label="Sales by day in UTC">
    <defs><linearGradient id="area-fill" x1="0" x2="0" y1="0" y2="1" gradientUnits="objectBoundingBox"><stop stop-color="#5ec19a" stop-opacity=".36"/><stop offset="1" stop-color="#b3e7cf" stop-opacity=".11"/></linearGradient></defs>
    ${grids}<path d="${line} L${right} ${base}H${left}Z" fill="url(#area-fill)"/><path class="plot-line" d="${line}"/>${marks}</svg>
    <span class="plot-tip" aria-hidden="true" hidden></span>`;
}
const chartResize = new ResizeObserver(drawSalesPlot);
function mountSalesPlot() {
  chartResize.disconnect();
  const plot = $("#sales-plot");
  if (plot) { drawSalesPlot(); chartResize.observe(plot); }
}
function stockHealth() {
  const total = data.stock.length;
  const zero = data.stock.filter(row => row.quantity === 0).length;
  const catalog = toMap(data.products);
  const low = data.stock.filter(row => row.quantity > 0 && row.quantity <= catalog.get(row.product_id)?.reorder_level).length;
  const segments = [["Above reorder", total - low - zero, "#218466"], ["Low stock", low, "#d8a345"], ["Out of stock", zero, "#c46e61"]];
  let offset = 0;
  const arcs = segments.filter(([, count]) => count > 0).map(([, count, color]) => {
    const length = count / total * 100;
    const arc = `<circle cx="66" cy="66" r="51" fill="none" stroke="${color}" stroke-width="12" pathLength="100" stroke-dasharray="${length} ${100-length}" stroke-dashoffset="${-offset}" transform="rotate(-90 66 66)"/>`;
    offset += length;
    return arc;
  }).join("");
  const legend = segments.map(([label, count, color]) => `<div><dt><i class="swatch" style="background:${color}"></i>${label}</dt><dd>${fmt(count)}</dd></div>`).join("");
  return `<section class="panel health-panel">${panelHead("Stock health", "Balances by reorder status")}
    <div class="health-body"><svg class="donut" viewBox="0 0 132 132" role="img" aria-label="${plural(total, "stock record")}">
    <circle cx="66" cy="66" r="51" fill="none" stroke="#e8eee9" stroke-width="12"/>${arcs}
    <text x="66" y="66" text-anchor="middle" class="donut-num">${fmt(total)}</text>
    <text x="66" y="83" text-anchor="middle" class="donut-unit">${total === 1 ? "stock record" : "stock records"}</text></svg>
    <dl class="legend">${legend}</dl></div>${!total ? '<p class="health-empty">Receive stock to track its health.</p>' : ""}</section>`;
}
function overview() {
  const date = new Date().toLocaleDateString(undefined, { weekday: "long", month: "long", day: "numeric", year: "numeric" });
  const alertNote = data.alerts.length ? "At or below reorder level" : (data.stock.length ? "All balances above reorder" : "No stock balances yet");
  return `<section class="hero"><div class="hero-copy"><div class="hero-date">${icon("calendar")}${esc(date)}</div>
      <h1>Inventory overview</h1><p>Stock levels, sales and movement across your warehouses.</p></div>${palletArt()}</section>
    <div class="metric-grid">
      ${metric("Total products", data.products.length, "Registered SKUs", "box", "mint", "products")}
      ${metric("Warehouses", data.warehouses.length, "Storage locations", "warehouse", "blue", "warehouses")}
      ${metric("Units on hand", sum(data.stock, "quantity"), "Across all locations", "stock", "violet", "inventory")}
      ${metric("Low-stock alerts", data.alerts.length, alertNote, "alert", "amber", "alerts", !data.alerts.length && data.stock.length > 0)}
    </div><div class="dashboard-charts">${salesCard()}${stockHealth()}</div>
    <section class="panel">${panelHead("Recent movements", "Latest changes to warehouse stock", pageButton("View history", "movements"))}
      ${movementTable(data.movements.slice(0, 5), "Recent stock movements")}</section>`;
}

function productRows() {
  const query = filters.products.trim().toLocaleLowerCase();
  const products = data.products.filter(p => [p.sku, p.name].some(value => value.toLocaleLowerCase().includes(query)));
  if (!data.products.length) return emptyState("box", "Your catalog is empty", "Add a product with its SKU and reorder level to start tracking stock.", actionButton("Add product", "product"));
  if (!products.length) return emptyState("search", "No matching products", "Try another product name or SKU.", '<button type="button" class="text-button" data-clear-search>Clear search</button>');
  const onHand = new Map();
  data.stock.forEach(row => onHand.set(row.product_id, (onHand.get(row.product_id) || 0) + row.quantity));
  return table("Product catalog", ["Product", "SKU", ["Reorder level", "num"], ["Units on hand", "num"], "Actions"], products.map(p =>
    `<tr><td>${item(p.name, "box", "mint")}</td><td class="code">${esc(p.sku)}</td><td class="num">${fmt(p.reorder_level)}</td><td class="num name">${fmt(onHand.get(p.id) || 0)}</td><td class="row-actions"><button type="button" class="text-button" data-edit-product="${p.id}">Edit</button><button type="button" class="text-button danger-text" data-delete-product="${p.id}">Remove</button></td></tr>`));
}
function productsPage() {
  const search = `<label class="search-field">${icon("search")}<span class="visually-hidden">Search products by name or SKU</span><input type="search" data-search placeholder="Search name or SKU" value="${esc(filters.products)}"></label>`;
  return `${heading("Products", "Manage your product catalog and reorder levels.", actionButton("Add product", "product", true))}
    <section class="panel">${panelHead("Product catalog", plural(data.products.length, "product"), search)}<div id="product-rows">${productRows()}</div></section>`;
}
function warehousesPage() {
  const totals = new Map();
  for (const row of data.stock) {
    const tally = totals.get(row.warehouse_id) || { balances: 0, units: 0 };
    tally.balances++; tally.units += row.quantity;
    totals.set(row.warehouse_id, tally);
  }
  const catalog = toMap(data.products || []);
  const rows = data.warehouses.map(w => {
    const holdings = data.stock.filter(row => row.warehouse_id === w.id).sort((a, b) => a.product.localeCompare(b.product));
    const contents = holdings.length
      ? `<details class="warehouse-holdings"><summary>View ${plural(holdings.length, "product")}</summary><ul>${holdings.map(row => {
          const product = catalog.get(row.product_id);
          return `<li><span><strong>${esc(row.product)}</strong><small>${esc(product?.sku || "")}</small></span><strong>${fmt(row.quantity)} units</strong>${product ? stockBadge(row.quantity, product.reorder_level) : ""}</li>`;
        }).join("")}</ul></details>`
      : `<span class="muted">No products stocked</span>`;
    return `<tr><td>${item(w.name, "warehouse", "blue")}</td><td>${esc(w.location || "—")}</td><td class="num">${fmt(totals.get(w.id)?.balances || 0)}</td><td class="num name">${fmt(totals.get(w.id)?.units || 0)}</td><td>${contents}</td><td class="row-actions"><button type="button" class="text-button" data-edit-warehouse="${w.id}">Edit</button><button type="button" class="text-button danger-text" data-delete-warehouse="${w.id}">Remove</button></td></tr>`;
  });
  return `${heading("Warehouses", "View each storage location and the products and quantities it holds.", actionButton("Add warehouse", "warehouse", true))}
    <section class="panel">${panelHead("Warehouse directory", plural(rows.length, "warehouse"))}${rows.length
      ? table("Warehouse directory", ["Warehouse", "Location", ["Stock records", "num"], ["Units on hand", "num"], "Products and quantities", "Actions"], rows)
      : emptyState("warehouse", "No warehouses yet", "Add a storage location before receiving stock.", actionButton("Add warehouse", "warehouse"))}</section>`;
}
function suppliersPage() {
  const rows = data.suppliers.map(s => `<tr><td>${item(s.name, "suppliers", "violet")}</td><td>${esc(s.email || "—")}</td><td class="num">${plural(s.lead_days, "day")}</td><td class="row-actions"><button type="button" class="text-button" data-edit-supplier="${s.id}">Edit</button><button type="button" class="text-button danger-text" data-delete-supplier="${s.id}">Remove</button></td></tr>`);
  return `${heading("Suppliers", "Keep supplier contacts and purchase lead times in one place.", actionButton("Add supplier", "supplier", true))}
    <section class="panel">${panelHead("Supplier directory", plural(rows.length, "supplier"))}${rows.length
      ? table("Supplier directory", ["Supplier", "Email", ["Lead time", "num"], "Actions"], rows)
      : emptyState("suppliers", "No suppliers yet", "Add a supplier to associate it with a purchase.", actionButton("Add supplier", "supplier"))}</section>`;
}
function warehouseFilter(key) {
  return filterSelect("Filter by warehouse", key, [["", "All warehouses"], ...data.warehouses.map(w => [w.id, w.name])], filters[key]);
}
function stockBadge(qty, level) {
  if (qty === 0) return badge("Out of stock", "rose");
  if (qty <= level) return badge("Low stock", "amber");
  return badge("Above reorder", "mint");
}
function inventoryPage() {
  const catalog = toMap(data.products);
  const records = data.stock.filter(r => !filters.inventory || String(r.warehouse_id) === filters.inventory);
  const rows = records.map(r => {
    const p = catalog.get(r.product_id);
    return `<tr><td>${item(r.product, "box", "mint", p?.sku)}</td><td>${esc(r.warehouse)}</td><td class="num name">${fmt(r.quantity)}</td>
      <td class="num">${p ? fmt(p.reorder_level) : "—"}</td><td>${p ? stockBadge(r.quantity, p.reorder_level) : "—"}</td></tr>`;
  });
  return `${heading("Inventory", "Track on-hand units for each product and warehouse.")}
    <section class="panel">${panelHead("Stock balances", plural(rows.length, "stock record"), warehouseFilter("inventory"))}${rows.length
      ? table("Stock by product and warehouse", ["Product", "Warehouse", ["On hand", "num"], ["Reorder level", "num"], "Status"], rows)
      : emptyState("stock", "No stock balances here", "Receive stock for a product at this location to create its first balance.", actionButton("Receive stock", "receive", false, "receive"))}</section>`;
}
function ordersPage() {
  const products = toMap(data.products), warehouses = toMap(data.warehouses), suppliers = toMap(data.suppliers);
  const select = filterSelect("Order type", "orders", [["", "All order types"], ["sale", "Sales"], ["purchase", "Purchases"]], filters.orders);
  const records = data.orders.filter(o => !filters.orders || o.type === filters.orders);
  const rows = records.map(o => `<tr><td class="code">#${esc(o.id)}</td><td>${o.type === "sale" ? badge("Sale", "blue", "sale") : badge("Purchase", "mint", "receive")}${o.is_demo ? ` ${badge("Demo", "neutral")}` : ""}</td>
    <td class="name">${esc(products.get(o.product_id)?.name ?? `Product #${o.product_id}`)}</td><td>${esc(warehouses.get(o.warehouse_id)?.name ?? `Warehouse #${o.warehouse_id}`)}</td>
    <td class="num">${fmt(o.quantity)}</td><td>${esc(o.supplier_id == null ? "—" : suppliers.get(o.supplier_id)?.name ?? `Supplier #${o.supplier_id}`)}</td><td>${localTimestamp(o.created_at)}</td><td>${o.is_demo ? "—" : `<button type="button" class="text-button danger-text" data-cancel-order="${o.id}">Remove</button>`}</td></tr>`);
  const actions = actionButton("Record purchase", "purchase", false, "receive") + actionButton("Record sale", "sale", true, "plus");
  return `${heading("Orders", "Record sales and purchases and review their stock impact.", actions)}
    <section class="panel">${panelHead("Order history", plural(rows.length, "order"), select)}${rows.length
      ? table("Order history", ["Order", "Type", "Product", "Warehouse", ["Quantity", "num"], "Supplier", "Date", "Action"], rows)
      : emptyState("orders", "No orders to show", "Recorded sales and purchases appear in order history.")}</section>`;
}
function eventsPage() {
  const products = toMap(data.products);
  const warehouses = toMap(data.warehouses);
  const rows = data.events.map(event => `<tr><td>${esc(event.name)}</td><td>${esc(event.start_date)} – ${esc(event.end_date)}</td><td class="num">${fmt(event.sales_change_pct)}%</td><td>${event.product_id ? esc(products.get(event.product_id)?.name || "Selected product") : "All products"}</td><td>${event.warehouse_id ? esc(warehouses.get(event.warehouse_id)?.name || "Selected warehouse") : "All warehouses"}</td><td>${esc(event.notes || "—")}</td><td class="row-actions"><button type="button" class="text-button" data-edit-event="${event.id}">Edit</button><button type="button" class="text-button danger-text" data-delete-event="${event.id}">Remove</button></td></tr>`);
  return `${heading("Sales events", "Add promotions and seasonal events; saved adjustments feed directly into forecasts.", actionButton("Add event", "event", true))}
    <section class="panel">${panelHead("Event calendar", plural(rows.length, "event"))}${rows.length
      ? table("Sales events", ["Event", "Dates", ["Demand change", "num"], "Product", "Warehouse", "Notes", "Actions"], rows)
      : emptyState("calendar", "No sales events yet", "Add an event or promotion to apply its expected demand change to future forecasts.", actionButton("Add event", "event"))}</section>`;
}
function alertsPage() {
  const rows = data.alerts.map(r => `<tr><td>${item(r.product, "box", "amber")}</td><td>${esc(r.warehouse)}</td><td class="num name">${fmt(r.quantity)}</td>
    <td class="num">${fmt(r.reorder_level)}</td><td>${stockBadge(r.quantity, r.reorder_level)}</td>
    <td><button type="button" class="text-button nowrap" data-action="receive" data-product="${esc(r.product_id)}" data-warehouse="${esc(r.warehouse_id)}">Receive stock</button></td></tr>`);
  return `${heading("Low-stock alerts", "Tracked balances at or below the product’s reorder level.")}
    <section class="panel">${panelHead("Balances needing attention", plural(rows.length, "alert"))}${rows.length
      ? table("Low-stock alerts", ["Product", "Warehouse", ["On hand", "num"], ["Reorder level", "num"], "Status", "Action"], rows)
      : emptyState("check", "No low-stock alerts", "Any tracked balance that reaches its reorder level will appear here.", pageButton("View inventory", "inventory"), "mint")}</section>`;
}
function analyticsTabs() {
  return `<nav class="tab-list" aria-label="Movement reports">${[["analytics","Summary"], ["movements","Movement history"]].map(([key, label]) =>
    `<button type="button" data-page="${key}" ${page === key ? 'aria-current="page"' : ""}>${label}</button>`).join("")}</nav>`;
}
function analyticsPage() {
  const rows = data.analytics.filter(r => !filters.analytics || String(r.warehouse_id) === filters.analytics);
  const body = rows.map(r => `<tr><td>${item(r.product, "box")}</td><td>${esc(r.warehouse)}</td>
    <td class="num positive">${fmt(r.units_in)}</td><td class="num">${fmt(r.units_out)}</td><td class="num">${fmt(r.movement_count)}</td></tr>`);
  return `${heading("Movement analytics", "Compare incoming and outgoing units by product and warehouse.")}${analyticsTabs()}
    <div class="summary-grid">${metric("Units in", sum(rows, "units_in"), "", "receive", "mint") + metric("Units out", sum(rows, "units_out"), "", "sale", "blue") + metric("Movements", sum(rows, "movement_count"), "", "history", "violet")}</div>
    <section class="panel">${panelHead("Movement breakdown", "All recorded movements", warehouseFilter("analytics"))}
    ${rows.length ? table("Movement totals by product and warehouse", ["Product", "Warehouse", ["Units in", "num"], ["Units out", "num"], ["Movements", "num"]], body)
      : emptyState("analytics", "No movement totals yet", "Record a receipt, sale, purchase or transfer to see its impact.")}</section>`;
}
function movementsPage() {
  return `${heading("Movement history", "Review each stock change in the order it was recorded.")}${analyticsTabs()}
    <section class="panel">${panelHead("Stock movements", plural(data.movements.length, "movement"))}${movementTable(data.movements, "All stock movements")}</section>`;
}


const operations = {
  product: { title: "Add product", glyph: "box", help: "Set a unique SKU and the stock level that triggers a reorder alert.", endpoint: "/products", keys: [], refresh: ["products"], success: "Product added.", updated: "Product updated." },
  warehouse: { title: "Add warehouse", glyph: "warehouse", help: "Give this storage location a unique name.", endpoint: "/warehouses", keys: [], refresh: ["warehouses"], success: "Warehouse added.", updated: "Warehouse updated." },
  supplier: { title: "Add supplier", glyph: "suppliers", help: "Save a supplier for future purchase orders.", endpoint: "/suppliers", keys: [], refresh: ["suppliers"], success: "Supplier added.", updated: "Supplier updated." },
  event: { title: "Add sales event", glyph: "calendar", help: "This adjustment is applied to future forecasts for the selected dates.", endpoint: "/events", keys: ["products", "warehouses"], refresh: ["events"], success: "Event added.", updated: "Event updated." },
  receive: { title: "Receive stock", glyph: "receive", help: "Add units to the selected warehouse balance.", endpoint: "/stock/receive", keys: ["products", "warehouses", "stock"], refresh: ["stock", "movements", "alerts", "analytics"], success: "Stock received." },
  sale: { title: "Record sale", glyph: "sale", help: "A sale deducts units from the selected warehouse.", endpoint: "/orders/sales", keys: ["products", "warehouses", "stock"], refresh: ["orders", "stock", "movements", "alerts", "analytics"], success: "Sale recorded." },
  purchase: { title: "Record purchase", glyph: "receive", help: "A purchase adds units to the selected warehouse.", endpoint: "/orders/purchases", keys: ["products", "warehouses", "stock", "suppliers"], refresh: ["orders", "stock", "movements", "alerts", "analytics"], success: "Purchase recorded." },
  transfer: { title: "Transfer stock", glyph: "transfer", help: "", endpoint: "/stock/transfers", keys: ["products", "warehouses", "stock"], refresh: ["stock", "movements", "alerts", "analytics"], success: "Stock transferred." },
  forecast: { title: "Get forecast", glyph: "forecast", keys: ["products", "warehouses"] }
};
function prerequisite(kind, source) {
  if (!operations[kind].keys.includes("products")) return "";
  if (!source.products.length) return emptyState("box", "Add your first product", "This operation needs a product from your catalog.", actionButton("Add product", "product"));
  if (!source.warehouses.length) return emptyState("warehouse", "Add your first warehouse", "Create a location for the stock you want to track.", actionButton("Add warehouse", "warehouse"));
  if (kind === "transfer" && source.warehouses.length < 2) return emptyState("warehouse", "A second warehouse is needed", "Add a destination warehouse to transfer units between locations.", actionButton("Add warehouse", "warehouse"));
  return "";
}
function field(kind, name, label, control, optional = false, wide = false) {
  return `<div class="field ${wide ? "wide" : ""}"><label for="${kind}-${name}">${esc(label)}${optional ? ' <span class="optional">(optional)</span>' : ""}</label>${control}</div>`;
}
function inputField(kind, name, label, attributes, optional = false, wide = false) {
  return field(kind, name, label, `<input id="${kind}-${name}" name="${name}" ${attributes}>`, optional, wide);
}
function recordSelect(kind, name, label, rows, selected, optional = false, wide = false) {
  let chosen = rows.some(row => String(row.id) === String(selected)) ? selected : "";
  if (!chosen && !optional && (rows.length === 1 || kind === "forecast")) chosen = rows[0]?.id ?? "";
  const placeholder = optional ? "No supplier" : `Select ${label.toLowerCase()}`;
  const options = [["", placeholder], ...rows.map(r => [r.id, r.sku ? `${r.name} · ${r.sku}` : r.name])];
  return field(kind, name, label, `<span class="select-wrap"><select id="${kind}-${name}" name="${name}" ${optional ? "" : "required"}>${selectOptions(options, chosen)}</select></span>`, optional, wide);
}
function operationFields(kind, source, preset) {
  if (kind === "product") {
    return inputField(kind, "name", "Product name", `type="text" required maxlength="150" autocomplete="off" value="${esc(preset.name || "")}"`)
      + inputField(kind, "sku", "SKU", `type="text" required maxlength="50" autocomplete="off" spellcheck="false" value="${esc(preset.sku || "")}"`)
      + inputField(kind, "reorder_level", "Reorder level", `type="number" min="0" step="1" value="${esc(preset.reorder_level ?? 0)}" required`);
  }
  if (kind === "warehouse") {
    return inputField(kind, "name", "Warehouse name", `type="text" required maxlength="100" value="${esc(preset.name || "")}"`)
      + inputField(kind, "location", "Location", `type="text" maxlength="200" value="${esc(preset.location || "")}"`, true);
  }
  if (kind === "supplier") {
    return inputField(kind, "name", "Supplier name", `type="text" required maxlength="150" autocomplete="organization" value="${esc(preset.name || "")}"`)
      + inputField(kind, "email", "Email", `type="email" autocomplete="email" value="${esc(preset.email || "")}"`, true)
      + inputField(kind, "lead_days", "Lead time (days)", `type="number" min="0" step="1" value="${esc(preset.lead_days ?? 7)}" required`);
  }
  if (kind === "event") {
    return inputField(kind, "name", "Event name", `type="text" required maxlength="120" value="${esc(preset.name || "")}"`)
      + inputField(kind, "start_date", "Start date", `type="date" required value="${esc(preset.start_date || "")}"`)
      + inputField(kind, "end_date", "End date", `type="date" required value="${esc(preset.end_date || "")}"`)
      + inputField(kind, "sales_change_pct", "Expected demand change (%)", `type="number" min="-100" max="500" step="0.1" required value="${esc(preset.sales_change_pct ?? 0)}"`)
      + recordSelect(kind, "product_id", "Applies to product", source.products, preset.product_id, true)
      + recordSelect(kind, "warehouse_id", "Applies to warehouse", source.warehouses, preset.warehouse_id, true)
      + inputField(kind, "notes", "Notes", `type="text" maxlength="500" value="${esc(preset.notes || "")}"`, true, true);
  }
  let html = recordSelect(kind, "product_id", "Product", source.products, preset.product_id, false, kind === "transfer");
  if (kind === "transfer") {
    html += recordSelect(kind, "from_warehouse_id", "Source warehouse", source.warehouses, "")
      + recordSelect(kind, "to_warehouse_id", "Destination warehouse", source.warehouses, "");
  } else {
    html += recordSelect(kind, "warehouse_id", "Warehouse", source.warehouses, preset.warehouse_id);
  }
  if (kind === "forecast") return html + inputField(kind, "days", "Forecast days", `type="number" min="1" max="90" step="1" value="${esc(preset.days ?? 30)}" required`);
  html += inputField(kind, "quantity", "Quantity", 'type="number" inputmode="numeric" min="1" step="1" placeholder="Enter units" required');
  if (kind === "purchase") html += recordSelect(kind, "supplier_id", "Supplier", source.suppliers, "", true);
  return html;
}
function formMarkup(kind, source, preset = {}, modal = false) {
  const missing = prerequisite(kind, source);
  if (missing) return missing;
  const op = operations[kind];
  const intro = modal && op.help ? `<p class="form-intro">${esc(op.help)}</p>` : "";
  const cancel = modal ? '<button type="button" class="button secondary" data-close-dialog>Cancel</button>' : "";
  const editing = Boolean(preset.id);
  const submitTitle = editing ? `Save ${op.title.replace(/^Add /, "")}` : op.title;
  return `<form class="form-body" data-kind="${kind}" data-record-id="${editing ? esc(preset.id) : ""}" data-submit-title="${esc(submitTitle)}">${intro}<fieldset><legend class="visually-hidden">${esc(submitTitle)}</legend>
    <div class="form-grid">${operationFields(kind, source, preset)}</div>
    <div class="balance-hint" data-balance hidden></div>
    <div class="inline-error" role="alert" data-form-error hidden></div>
    <div class="form-footer ${modal ? "" : "inline-footer"}">${cancel}<button type="submit" class="button primary">${esc(submitTitle)}</button></div>
    </fieldset></form>`;
}
function bindForm(kind, source, root) {
  const form = $(`form[data-kind="${kind}"]`, root);
  if (!form) return;
  formDataSources.set(form, source);
  updateBalance(form);
}
function updateBalance(form) {
  const source = formDataSources.get(form);
  if (!source?.stock || !["receive", "purchase", "sale", "transfer"].includes(form.dataset.kind)) return;
  const fields = form.elements;
  if (fields.to_warehouse_id) {
    const dest = fields.to_warehouse_id, origin = fields.from_warehouse_id.value;
    for (const option of dest.options) option.disabled = Boolean(origin && option.value === origin);
    if (origin && dest.value === origin) dest.value = "";
  }
  const product = fields.product_id.value, warehouse = (fields.from_warehouse_id || fields.warehouse_id).value;
  const hint = $("[data-balance]", form);
  hint.hidden = !product || !warehouse;
  if (hint.hidden) return;
  const stock = source.stock.find(row => String(row.product_id) === product && String(row.warehouse_id) === warehouse);
  const units = stock?.quantity ?? 0;
  hint.innerHTML = `${icon("info")}<span>${plural(units, "unit")} on hand at ${fields.from_warehouse_id ? "the source" : "this"} warehouse.</span>`;
}
async function openDialog(kind, preset = {}) {
  const version = ++dialogVersion;
  const op = operations[kind];
  if (!op || writeInProgress) return;
  const editing = Boolean(preset.id);
  const dialogTitle = editing ? `Edit ${op.title.replace(/^Add /, "")}` : op.title;
  $("#dialog-title").textContent = dialogTitle;
  $("#dialog-icon").innerHTML = icon(op.glyph);
  const body = $("#dialog-body");
  body.innerHTML = loading("Loading form…");
  if (!dialog.open) dialog.showModal();
  try {
    const entries = await Promise.all(op.keys.map(async key => [key, await api(endpoints[key])]));
    if (version !== dialogVersion || !dialog.open) return;
    const source = Object.fromEntries(entries);
    body.innerHTML = formMarkup(kind, source, preset, true);
    bindForm(kind, source, body);
    $("input,select,[data-action]", body)?.focus();
  } catch (err) {
    if (version !== dialogVersion || !dialog.open) return;
    body.innerHTML = errorPanel(err.message, 'data-retry-form');
    $("[data-retry-form]", body).addEventListener("click", () => openDialog(kind, preset), { once: true });
  }
}
function formPayload(form) {
  const payload = {};
  for (const control of Array.from(form.elements)) {
    if (!(control instanceof HTMLInputElement || control instanceof HTMLSelectElement)) continue;
    const raw = control.value.trim();
    control.setCustomValidity("");
    if (control.required && !raw) {
      const label = control.labels[0]?.textContent.trim() || fieldNames[control.name] || "This field";
      control.setCustomValidity(label + " is required.");
    }
    const numeric = control.type === "number" || control.tagName === "SELECT";
    if (numeric && raw && !Number.isSafeInteger(Number(raw))) control.setCustomValidity("Enter a whole number within the supported range.");
    if (raw || control.required || !numeric) payload[control.name] = numeric ? Number(raw) : raw;
  }
  if (form.dataset.kind === "transfer" && payload.to_warehouse_id === payload.from_warehouse_id) {
    form.elements.to_warehouse_id.setCustomValidity("Choose a different destination warehouse.");
  }
  return form.reportValidity() ? payload : null;
}
function formError(form, message) {
  const box = $("[data-form-error]", form);
  box.hidden = !message;
  box.innerHTML = message ? `${icon("alert")}<span>${esc(message)}</span>` : "";
}
function formBusy(form, busy, label) {
  form.dataset.busy = String(busy);
  form.setAttribute("aria-busy", String(busy));
  $("fieldset", form).disabled = busy;
  $("button[type=submit]", form).textContent = busy ? label : form.dataset.submitTitle;
}
async function submitWrite(form, payload) {
  if (writeInProgress) return;
  const op = operations[form.dataset.kind];
  writeInProgress = true;
  formError(form, "");
  formBusy(form, true, "Saving…");
  if (dialog.open) $("[data-close-dialog]", dialog).disabled = true;
  try {
    const recordId = form.dataset.recordId;
    const endpoint = recordId ? `${op.endpoint}/${encodeURIComponent(recordId)}` : op.endpoint;
    const result = await api(endpoint, payload, recordId ? "PUT" : undefined);
    if (dialog.open) dialog.close();
    const message = result.order_id ? `${op.success} Order #${result.order_id}.` : (recordId ? op.updated : op.success);
    notice(message);
    await refreshPage(op.refresh);
    if (document.activeElement === document.body) main.focus({ preventScroll: true });
  } catch (err) {
    if (form.isConnected) formError(form, err.message);
    else notice(err.message);
  } finally {
    writeInProgress = false;
    formBusy(form, false);
    $("[data-close-dialog]", dialog).disabled = false;
  }
}
function transfersPage() {
  const records = data.movements.filter(row => ["transfer in", "transfer out"].includes(row.reason));
  return `${heading("Transfers", "Move units between warehouses and trace both sides of each transfer.")}
    <section class="panel form-panel">${panelHead("New transfer")}${formMarkup("transfer", data)}</section>
    <section class="panel">${panelHead("Transfer movements", "Each transfer records one outgoing and one incoming movement.")}
      ${records.length ? movementTable(records, "Transfer movements") : emptyState("transfer", "No transfers yet", "Completed warehouse transfers appear here.")}</section>`;
}
function forecastPage() {
  return `${heading("Forecast", "Estimate demand using up to 150 days of sales history and upcoming events.")}
    <section class="panel form-panel forecast-controls">${panelHead("Forecast settings", "Choose a forecast horizon from 1 to 90 days.")}
      ${formMarkup("forecast", data, forecastSelection || {})}</section><div id="forecast-result" class="stack" aria-live="polite"></div>`;
}
function dailyTable(title, subtitle, entries, projected, max) {
  const rows = entries.map(([day, units]) => `<tr><td>${esc(fullDate.format(new Date(day)))}</td>
    <td><span class="mini-bar ${projected ? "forecast" : ""}" aria-hidden="true"><i style="width:${max > 0 ? 100 * units / max : 0}%"></i></span></td><td class="num name">${fmt(units)}</td></tr>`);
  return `<section class="panel">${panelHead(title, subtitle)}${table(title, ["Date", "Volume", ["Units", "num"]], rows)}</section>`;
}
function forecastReport(result) {
  const history = Object.entries(result.historical_daily_sales).sort(([a], [b]) => a.localeCompare(b));
  const recent30 = history.slice(-30);
  const recent7 = history.slice(-7);
  const average = entries => entries.length
    ? entries.reduce((total, [, units]) => total + units, 0) / entries.length
    : 0;
  const recentAverage = average(recent30);
  const forecastAverage = Number(result.average_daily_sales) || 0;
  const trendChange = recentAverage > 0
    ? ((forecastAverage - recentAverage) / recentAverage) * 100
    : null;
  let trend = "Stable";
  let trendClass = "steady";
  let trendIcon = "→";
  let trendText = `Forecast demand is expected to stay close to recent demand at ${fmt(forecastAverage)} units per day.`;
  let trendChangeLabel = trendChange === null ? "—" : `${trendChange > 0 ? "+" : ""}${fmt(trendChange)}%`;

  if (trendChange !== null && trendChange > 5) {
    trend = "Rising";
    trendClass = "rising";
    trendIcon = "↑";
    trendText = `Expected daily demand is ${fmt(trendChange)}% higher than the recent 30-day average (${fmt(recentAverage)} → ${fmt(forecastAverage)} units per day).`;
  } else if (trendChange !== null && trendChange < -5) {
    trend = "Falling";
    trendClass = "falling";
    trendIcon = "↓";
    trendText = `Expected daily demand is ${fmt(Math.abs(trendChange))}% lower than the recent 30-day average (${fmt(recentAverage)} → ${fmt(forecastAverage)} units per day).`;
  } else if (trendChange === null && forecastAverage > 0) {
    trend = "Rising";
    trendClass = "rising";
    trendIcon = "↑";
    trendChangeLabel = "New";
    trendText = `Forecast demand is ${fmt(forecastAverage)} units per day; there is no recent sales baseline for a percentage comparison.`;
  }

  const forecastDates = result.forecast_dates || [];
  const future = result.daily_forecast.map((units, index) => [forecastDates[index] || "", units]).filter(([day]) => day);
  const visibleHistory = recent30;
  const peak = Math.max(0, ...visibleHistory.map(([, units]) => units), ...result.daily_forecast);
  const forecastTotal = result.daily_forecast.reduce((total, units) => total + units, 0);
  const recentSalesTotal = recent7.reduce((total, [, units]) => total + units, 0);
  const eventNames = [...new Set(Object.values(result.events_by_day || {}).flat())];
  const eventNote = eventNames.length
    ? `Upcoming event adjustments included: ${eventNames.join(", ")}.`
    : "No upcoming event adjustments are included.";
  // Prefer forecast response values, but fall back to the already-loaded inventory
  // data so a stale API worker cannot leave the recommendation as NaN.
  const productRow = (data.products || []).find(row => Number(row.id) === Number(result.product_id));
  const stockRow = (data.stock || []).find(row =>
    Number(row.product_id) === Number(result.product_id)
    && Number(row.warehouse_id) === Number(result.warehouse_id));
  const numericOr = (value, fallback) => Number.isFinite(Number(value)) ? Number(value) : fallback;
  const stockOnHand = numericOr(result.stock_on_hand, numericOr(stockRow?.quantity, 0));
  const reorderLevel = numericOr(result.reorder_level, numericOr(productRow?.reorder_level, 0));
  const expectedDemand = numericOr(result.forecast_horizon_demand, forecastTotal);
  const targetStock = numericOr(result.target_stock, Math.ceil(expectedDemand + reorderLevel));
  const orderQuantity = numericOr(result.recommended_order_quantity, Math.max(0, targetStock - stockOnHand));
  const stockStatus = orderQuantity === 0 ? "sufficient" : "reorder";
  const recommendation = stockStatus === "sufficient"
    ? "Stock is sufficient"
    : `Order ${fmt(orderQuantity)} units`;

  return `<div class="page-heading"><div><h2>${esc(result.product_name)} · ${esc(result.warehouse_name)}</h2>
      <p>${fmt(result.forecast_days)}-day forecast · up to ${fmt(result.history_window_days)} days of sales history</p></div></div>
    <section class="panel forecast-insight ${trendClass}">
      <div class="forecast-trend-row"><div class="trend-state ${trendClass}"><span class="trend-arrow" aria-hidden="true">${trendIcon}</span><div><small>Demand trend</small><strong>${trend}</strong></div><b class="trend-change">${trendChangeLabel}</b></div>
        <div class="trend-explanation"><p>${trendText}</p><div class="trend-legend" aria-label="Trend examples"><span class="rising">↑ Rising</span><span class="steady">→ Stable</span><span class="falling">↓ Falling</span></div></div></div>
      <p class="event-note">${esc(eventNote)}</p>
    </section>
    <div class="summary-grid">${metric("Recent sales", recentSalesTotal, "Units in the last 7 days", "orders", "blue")}
      ${metric("Forecast average", forecastAverage, "Expected units per day", "analytics", "mint")}
      ${metric("Forecast total", forecastTotal, `Units over ${plural(result.forecast_days, "day")}`, "forecast", "violet")}</div>
    <section class="panel stock-plan ${stockStatus}">
      ${panelHead("Stock check", `Coverage target for the next ${fmt(result.forecast_days)} days, plus your reorder buffer.`)}
      <div class="stock-plan-grid">
        <div class="stock-plan-item"><span>Currently on hand</span><strong>${fmt(stockOnHand)} <small>units</small></strong></div>
        <div class="stock-plan-item"><span>Expected demand</span><strong>${fmt(expectedDemand)} <small>units</small></strong></div>
        <div class="stock-plan-item"><span>Target stock</span><strong>${fmt(targetStock)} <small>units</small></strong></div>
        <div class="stock-plan-item stock-action"><span>Recommendation</span><strong>${esc(recommendation)}</strong></div>
      </div>
      <p class="stock-plan-note">Target stock includes forecast demand plus the ${fmt(reorderLevel)}-unit reorder buffer. This is a suggestion; it does not place an order.</p>
    </section>
    <div class="forecast-tables">${dailyTable("Recent daily sales", "Last 30 days of the history window", visibleHistory, false, peak)}
      ${dailyTable("Daily forecast", "Expected units sold on each future date", future, true, peak)}</div>`;
}
async function runForecast(form, payload) {
  const version = ++forecastVersion;
  const resultBox = $("#forecast-result");
  forecastSelection = payload;
  formError(form, "");
  formBusy(form, true, "Calculating…");
  resultBox.innerHTML = loading("Loading forecast…");
  try {
    const params = new URLSearchParams({ warehouse_id: String(payload.warehouse_id), days: String(payload.days) });
    const result = await api(`/forecast/${encodeURIComponent(payload.product_id)}?${params}`);
    if (version === forecastVersion && form.isConnected) resultBox.innerHTML = forecastReport(result);
  } catch (err) {
    if (version !== forecastVersion || !form.isConnected) return;
    resultBox.replaceChildren();
    formError(form, err.message);
  } finally {
    if (form.isConnected) formBusy(form, false);
  }
}

const renderers = {
  overview, products: productsPage, warehouses: warehousesPage, suppliers: suppliersPage, inventory: inventoryPage,
  orders: ordersPage, transfers: transfersPage, alerts: alertsPage, analytics: analyticsPage, movements: movementsPage, forecast: forecastPage, events: eventsPage
};
function paint() {
  main.innerHTML = `<div class="stack">${renderers[page]()}</div>`;
  mountSalesPlot();
  if (page === "transfers") bindForm("transfer", data, main);
  if (page === "forecast") {
    const form = $('form[data-kind="forecast"]', main);
    if (form) {
      bindForm("forecast", data, main);
      if (form.checkValidity()) runForecast(form, formPayload(form));
    }
  }
}
function updateStatus(health, alerts) {
  const online = health?.status === "ok";
  const status = $("#health");
  status.className = `api-status ${online ? "online" : "offline"}`;
  const state = online ? "online" : "offline";
  const label = "API " + state;
  if (status.getAttribute("aria-label") !== label) {
    status.setAttribute("aria-label", label);
    status.title = label;
    status.innerHTML = '<i></i><span><span class="status-prefix">API </span>' + state + '</span>';
  }
  $$(".nav-count").forEach(el => {
    el.hidden = !alerts?.length;
    el.textContent = alerts?.length ? fmt(alerts.length) : "";
  });
}
async function refreshPage(extra = []) {
  const version = ++viewVersion;
  ++forecastVersion;
  chartResize.disconnect();
  main.setAttribute("aria-busy", "true");
  main.innerHTML = loading(`Loading ${screens[page].label.toLowerCase()}…`);
  const required = screens[page].keys;
  const keys = [...new Set([...required, ...extra, "health", "alerts"])];
  const results = await Promise.allSettled(keys.map(key => api(endpoints[key])));
  if (version !== viewVersion) return;
  const loaded = {}, errors = {};
  results.forEach((result, i) => {
    if (result.status === "fulfilled") loaded[keys[i]] = result.value;
    else errors[keys[i]] = result.reason.message;
  });
  data = loaded;
  updateStatus(data.health, data.alerts);
  main.setAttribute("aria-busy", "false");
  const failed = required.find(key => Object.hasOwn(errors, key));
  if (failed) {
    main.innerHTML = `<div class="stack">${heading(screens[page].label, "Refresh to load the latest records.")}${errorPanel(`${endpoints[failed]} — ${errors[failed]}`, "data-refresh")}</div>`;
    return;
  }
  $$("[data-sync]").forEach(el => { el.textContent = `Updated ${clock.format(new Date())}`; });
  try {
    paint();
  } catch (error) {
    main.innerHTML = errorPanel(`Could not display ${screens[page].label.toLowerCase()}: ${error.message}`, "data-refresh");
  }
}
function activatePage() {
  const key = location.hash.slice(1);
  page = Object.hasOwn(screens, key) ? key : "overview";
  const label = screens[page].label;
  document.title = `${label} · StockPilot`;
  $("#breadcrumb").textContent = label;
  $$(".nav-item").forEach(button => {
    const current = button.dataset.page === (page === "movements" ? "analytics" : page);
    if (current) button.setAttribute("aria-current", "page");
    else button.removeAttribute("aria-current");
  });
  if (drawer.open) drawer.close();
  if (dialog.open && !writeInProgress) dialog.close();
  window.scrollTo(0, 0);
  refreshPage();
}
function routeTo(target) {
  if (drawer.open) drawer.close();
  if (target === page) return;
  location.hash = target;
}
function showPlotTip(target) {
  const tip = $(".plot-tip");
  if (!tip) return;
  if (!target?.matches?.("[data-tip]")) { tip.hidden = true; return; }
  tip.textContent = target.dataset.tip;
  tip.style.left = `${Math.min(86, Math.max(14, Number(target.dataset.x)))}%`;
  tip.hidden = false;
}

async function removeRecord(path, label, refreshKeys) {
  if (!window.confirm(`Remove this ${label}? Stock and history protections will prevent unsafe removals.`)) return;
  try {
    const result = await api(path, undefined, "DELETE");
    notice(result.message || `${label} removed.`);
    await refreshPage(refreshKeys);
  } catch (error) {
    notice(error.message);
  }
}
function handleRecordAction(action) {
  const edits = [
    ["editProduct", "product", data.products],
    ["editWarehouse", "warehouse", data.warehouses],
    ["editSupplier", "supplier", data.suppliers],
    ["editEvent", "event", data.events],
  ];
  for (const [key, kind, rows] of edits) {
    if (action[key]) {
      const record = rows?.find(row => String(row.id) === action[key]);
      if (record) openDialog(kind, record);
      return true;
    }
  }
  const removes = [
    ["deleteProduct", "/products/", "product", ["products", "stock"]],
    ["deleteWarehouse", "/warehouses/", "warehouse", ["warehouses", "stock"]],
    ["deleteSupplier", "/suppliers/", "supplier", ["suppliers"]],
    ["deleteEvent", "/events/", "event", ["events"]],
    ["cancelOrder", "/orders/", "order", ["orders", "stock", "movements", "alerts", "analytics"]],
  ];
  for (const [key, endpoint, label, refresh] of removes) {
    if (action[key]) {
      const prompt = key === "cancelOrder" ? "Remove this order? Its stock will be reversed and a sale will no longer be included in forecasts." : `Remove this ${label}?`;
      if (!window.confirm(prompt)) return true;
      api(`${endpoint}${encodeURIComponent(action[key])}`, undefined, "DELETE")
        .then(result => { notice(result.message || `${label} removed.`); return refreshPage(refresh); })
        .catch(error => notice(error.message));
      return true;
    }
  }
  return false;
}

document.addEventListener("click", event => {
  const button = event.target.closest("button");
  if (!button || button.disabled) return;
  const action = button.dataset;
  if (handleRecordAction(action)) return;
  if (action.page) return routeTo(action.page);
  if (action.action) return openDialog(action.action, { product_id: action.product, warehouse_id: action.warehouse });
  if ("menu" in action) return drawer.showModal();
  if ("closeDrawer" in action) return drawer.close();
  if ("closeDialog" in action && !writeInProgress) return dialog.close();
  if ("skip" in action) return main.focus();
  if ("dismiss" in action) return $("#notices").replaceChildren();
  if ("refresh" in action) {
    if (drawer.open) drawer.close();
    return refreshPage();
  }
  if ("clearSearch" in action) {
    const input = $("[data-search]");
    input.value = ""; filters.products = "";
    $("#product-rows").innerHTML = productRows();
    input.focus();
  }
});
document.addEventListener("input", event => {
  const control = event.target;
  if (control.matches("[data-search]")) {
    filters.products = control.value;
    $("#product-rows").innerHTML = productRows();
  }
  if (control.form?.dataset.kind) {
    control.setCustomValidity("");
    formError(control.form, "");
    if (control.form.dataset.kind === "forecast") {
      $("#forecast-result").innerHTML = emptyState("forecast", "Settings changed", "Get a forecast to update the results for this selection.");
    }
  }
});
document.addEventListener("change", event => {
  const control = event.target;
  if (control.dataset.filter) {
    const key = control.dataset.filter;
    filters[key] = key === "period" ? Number(control.value) : control.value;
    paint();
    $(`[data-filter="${key}"]`)?.focus({ preventScroll: true });
  }
  if (control.form && control.tagName === "SELECT") updateBalance(control.form);
});
document.addEventListener("submit", event => {
  const form = event.target;
  if (!form.matches("form[data-kind]")) return;
  event.preventDefault();
  if (form.dataset.busy === "true") return;
  const payload = formPayload(form);
  if (!payload) return;
  if (form.dataset.kind === "forecast") runForecast(form, payload);
  else submitWrite(form, payload);
});
for (const type of ["pointerover", "focusin"]) main.addEventListener(type, event => showPlotTip(event.target));
for (const type of ["pointerout", "focusout"]) main.addEventListener(type, event => {
  if (event.target.matches("[data-tip]")) showPlotTip(event.relatedTarget);
});
dialog.addEventListener("cancel", event => { if (writeInProgress) event.preventDefault(); });
dialog.addEventListener("close", () => { ++dialogVersion; });
window.matchMedia("(min-width: 981px)").addEventListener("change", event => { if (event.matches && drawer.open) drawer.close(); });
window.addEventListener("hashchange", () => { activatePage(); main.focus({ preventScroll: true }); });

$$(".brand-slot").forEach(el => { el.innerHTML = brand; });
$$(".navigation").forEach(el => { el.innerHTML = navMarkup(); });
$$("[data-icon]").forEach(el => { el.innerHTML = icon(el.dataset.icon); });
authSwitch.addEventListener("click", () => {
  setAuthMode(registerForm.hidden ? "register" : "login");
});

logoutButton.addEventListener("click", () => {
  accessToken = null;
  setAuthMode("login");
  showLogin("You have signed out.");
});

loginForm.addEventListener("submit", async event => {
  event.preventDefault();
  const form = new FormData(loginForm);

  try {
    authMessage.textContent = "Signing in…";
    const result = await api("/auth/login", {
      email: form.get("email"),
      password: form.get("password"),
    });

    accessToken = result.access_token;
    showDashboard();
    activatePage();
  } catch (error) {
    authMessage.textContent = error.message;
  }
});

registerForm.addEventListener("submit", async event => {
  event.preventDefault();
  const form = new FormData(registerForm);
  const password = form.get("password");

  if (password !== form.get("confirm_password")) {
    authMessage.textContent = "The passwords do not match.";
    return;
  }

  try {
    await api("/auth/register", {
      email: form.get("email"),
      password,
    });
    setAuthMode("login");
    authMessage.textContent =
      "Account created. Open the verification link shown in the API terminal, then sign in.";
  } catch (error) {
    authMessage.textContent = error.message;
  }
});

async function initializeAuth() {
  const params = new URLSearchParams(location.search);
  const verificationToken = params.get("verify_token");

  showLogin();
  setAuthMode("login");

  if (verificationToken) {
    try {
      await api("/auth/verify-email", { token: verificationToken });
      authMessage.textContent = "Email verified. You can now sign in.";
    } catch (error) {
      authMessage.textContent = error.message;
    } finally {
      params.delete("verify_token");
      const query = params.toString();
      history.replaceState(
        null,
        "",
        location.pathname + (query ? `?${query}` : "") + location.hash
      );
    }
  }
}

window.setInterval(() => {
  if (accessToken && authScreen.hidden && !document.hidden && !writeInProgress && !dialog.open) refreshPage();
}, 30000);

initializeAuth();
