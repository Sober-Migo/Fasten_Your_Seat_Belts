"use strict";

const isLocalPreview = ["localhost", "127.0.0.1"].includes(window.location.hostname);
const API_BASE = String(
  isLocalPreview
    ? window.location.origin
    : window.PORTFOLIO_CONFIG?.apiBaseUrl || window.location.origin,
).replace(/\/+$/, "");
const API_TIMEOUT_MS = 120000;

const products = {
  forecast: {
    kicker: "PRODUCT 01 · DEMAND PLANNING",
    title: "Store Sales Outlook",
  },
  apparel: {
    kicker: "PRODUCT 02 · IMAGE CLASSIFICATION",
    title: "Apparel Vision",
  },
  reviews: {
    kicker: "PRODUCT 03 · CUSTOMER INSIGHTS",
    title: "Voice of the Customer",
  },
  qa: {
    kicker: "PRODUCT 04 · EVIDENCE RETRIEVAL",
    title: "Product Q&A Finder",
  },
  sql: {
    kicker: "PRODUCT 05 · BUSINESS ANALYTICS",
    title: "Hermes SQL Assistant",
  },
};

const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];

function setApiStatus(state, title, detail) {
  const indicator = $("#api-indicator");
  const status = $("#api-status");
  const detailText = $("#api-status-detail");
  const heroState = $("#hero-api-state");
  const footerState = $("#footer-api-status");
  indicator.className = `connection-indicator is-${state}`;
  status.textContent = title;
  detailText.textContent = detail;
  heroState.textContent = state === "online" ? "ONLINE" : state === "offline" ? "OFFLINE" : "WAKING";
  footerState.textContent = state === "online" ? "API online" : state === "offline" ? "API unavailable" : "API waking";
}

async function apiRequest(path, options = {}) {
  const controller = new AbortController();
  const timeout = window.setTimeout(() => controller.abort(), API_TIMEOUT_MS);
  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...options,
      signal: controller.signal,
      headers: {
        Accept: "application/json",
        ...options.headers,
      },
    });
  } catch (error) {
    if (error.name === "AbortError") {
      throw new Error("The free API took too long to wake up. Please try again.");
    }
    throw new Error("Could not reach the product API. The free service may be starting up.");
  } finally {
    window.clearTimeout(timeout);
  }

  const contentType = response.headers.get("content-type") || "";
  const payload = contentType.includes("application/json")
    ? await response.json()
    : null;
  if (!response.ok) {
    const detail = payload?.detail;
    const message = Array.isArray(detail)
      ? detail.map((item) => item.msg).join("; ")
      : typeof detail === "string"
        ? detail
        : `The API returned an error (${response.status}).`;
    throw new Error(message);
  }
  if (payload === null) {
    throw new Error("The API returned an unexpected response.");
  }
  return payload;
}

function setOutputLoading(container, message) {
  container.replaceChildren();
  const state = document.createElement("div");
  state.className = "loading-state";
  const spinner = document.createElement("span");
  spinner.className = "loading-spinner";
  spinner.setAttribute("aria-hidden", "true");
  const text = document.createElement("span");
  text.textContent = message;
  state.append(spinner, text);
  container.append(state);
}

function setOutputError(container, message) {
  container.replaceChildren();
  const error = document.createElement("p");
  error.className = "output-message is-error";
  error.textContent = message;
  container.append(error);
}

function addOutputMessage(container, message, warning = false) {
  const paragraph = document.createElement("p");
  paragraph.className = warning ? "output-message is-warning" : "output-message";
  paragraph.textContent = message;
  container.append(paragraph);
}

function addResultStat(container, label, value) {
  const stat = document.createElement("div");
  stat.className = "result-stat";
  const title = document.createElement("span");
  title.textContent = label;
  const number = document.createElement("strong");
  number.textContent = value;
  stat.append(title, number);
  container.append(stat);
}

function formatCurrency(value) {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
  }).format(value);
}

function formatShortDate(value) {
  return new Intl.DateTimeFormat("en-US", {
    month: "short",
    year: "2-digit",
    timeZone: "UTC",
  }).format(new Date(`${value}T00:00:00Z`));
}

function addSvgElement(parent, name, attributes = {}) {
  const element = document.createElementNS("http://www.w3.org/2000/svg", name);
  for (const [key, value] of Object.entries(attributes)) {
    element.setAttribute(key, String(value));
  }
  parent.append(element);
  return element;
}

function renderForecastChart(history, forecast) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.classList.add("forecast-chart");
  svg.setAttribute("viewBox", "0 0 720 230");
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", "Historical weekly sales and forecast");
  const allValues = [...history, ...forecast].map((point) => Number(point.sales));
  const minimum = Math.min(...allValues) * 0.9;
  const maximum = Math.max(...allValues) * 1.08;
  const x = (index) => 42 + (index / Math.max(allValues.length - 1, 1)) * 658;
  const y = (value) => 185 - ((Number(value) - minimum) / (maximum - minimum || 1)) * 155;

  [0, 1, 2, 3].forEach((line) => {
    const lineY = 25 + line * 53;
    addSvgElement(svg, "line", {
      x1: 42, y1: lineY, x2: 700, y2: lineY,
      stroke: "#e5e9e3", "stroke-width": 1,
    });
  });

  const points = [...history, ...forecast];
  const historyPath = history.map((point, index) =>
    `${index === 0 ? "M" : "L"} ${x(index)} ${y(point.sales)}`
  ).join(" ");
  const forecastPoints = [
    `M ${x(Math.max(history.length - 1, 0))} ${y(history.at(-1)?.sales ?? forecast[0].sales)}`,
    ...forecast.map((point, index) =>
      `L ${x(history.length + index)} ${y(point.sales)}`
    ),
  ].join(" ");
  const boundaryX = x(Math.max(history.length - 1, 0));
  addSvgElement(svg, "line", {
    x1: boundaryX, y1: 22, x2: boundaryX, y2: 190,
    stroke: "#a9b5b2", "stroke-width": 1, "stroke-dasharray": "4 5",
  });
  addSvgElement(svg, "path", {
    d: historyPath,
    fill: "none",
    stroke: "#4774e8",
    "stroke-width": 3,
    "stroke-linecap": "round",
    "stroke-linejoin": "round",
  });
  addSvgElement(svg, "path", {
    d: forecastPoints,
    fill: "none",
    stroke: "#35a375",
    "stroke-width": 3,
    "stroke-linecap": "round",
    "stroke-linejoin": "round",
  });
  addSvgElement(svg, "circle", {
    cx: boundaryX, cy: y(history.at(-1)?.sales ?? forecast[0].sales), r: 4.5,
    fill: "#fff", stroke: "#35a375", "stroke-width": 2.5,
  });

  const firstDate = addSvgElement(svg, "text", {
    x: 42, y: 216, fill: "#798589", "font-size": 11,
  });
  firstDate.textContent = formatShortDate(points[0].date);
  const lastDate = addSvgElement(svg, "text", {
    x: 700, y: 216, fill: "#798589", "font-size": 11, "text-anchor": "end",
  });
  lastDate.textContent = formatShortDate(points.at(-1).date);
  return svg;
}

function renderForecastResult(container, result) {
  container.replaceChildren();
  const forecastValues = result.forecast.map((point) => Number(point.sales));
  const average = forecastValues.reduce((sum, value) => sum + value, 0) / forecastValues.length;
  const stats = document.createElement("div");
  stats.className = "result-stats";
  addResultStat(stats, "NEXT WEEK", formatCurrency(forecastValues[0]));
  addResultStat(stats, "HORIZON AVERAGE", formatCurrency(average));
  addResultStat(stats, "HOLDOUT MAE", formatCurrency(result.metrics.mae));
  container.append(stats);
  const chartWrap = document.createElement("div");
  chartWrap.className = "forecast-chart-wrap";
  chartWrap.append(renderForecastChart(result.history, result.forecast));
  container.append(chartWrap);
  const legend = document.createElement("div");
  legend.className = "chart-legend";
  legend.innerHTML = "<span>Observed sales</span><span>Model forecast</span>";
  container.append(legend);
  addOutputMessage(container, result.note, true);
}

function selectProduct(name) {
  if (!products[name]) return;
  $$(".product-tab").forEach((tab) => {
    const active = tab.dataset.product === name;
    tab.classList.toggle("is-active", active);
    tab.setAttribute("aria-pressed", String(active));
  });
  $$(".demo-panel").forEach((panel) => {
    const active = panel.dataset.demoPanel === name;
    panel.hidden = !active;
    panel.classList.toggle("is-active", active);
  });
  $("#demo-kicker").textContent = products[name].kicker;
  $("#demo-title").textContent = products[name].title;
}

function addSignalList(container, label, signals, negative = false) {
  if (!signals.length) return;
  const heading = document.createElement("p");
  heading.className = "output-message";
  heading.textContent = label;
  const list = document.createElement("div");
  list.className = "signal-list";
  for (const signal of signals) {
    const chip = document.createElement("span");
    chip.className = `signal-chip${negative ? " is-negative" : ""}`;
    chip.textContent = signal;
    list.append(chip);
  }
  container.append(heading, list);
}

function renderReviewResult(container, result) {
  container.replaceChildren();
  const badge = document.createElement("div");
  badge.className = `sentiment-result${result.sentiment === "negative" ? " is-negative" : ""}`;
  const label = document.createElement("strong");
  label.textContent = result.uncertain ? "Mixed / uncertain" : `${result.sentiment} sentiment`;
  const confidence = document.createElement("small");
  confidence.textContent = `Model score · ${Math.round(Number(result.score) * 100)}%`;
  const copy = document.createElement("div");
  copy.append(label, confidence);
  badge.append(copy);
  container.append(badge);
  if (result.uncertain) {
    addOutputMessage(container, "This result is uncertain. A person should review the original feedback.", true);
  }
  addSignalList(container, "Positive signals", result.positive_signals || []);
  addSignalList(container, "Critical signals", result.negative_signals || [], true);
  addOutputMessage(container, result.note, true);
}

function renderQaResult(container, result) {
  container.replaceChildren();
  addOutputMessage(container, result.message, result.matches.length === 0);
  for (const match of result.matches) {
    const article = document.createElement("article");
    article.className = "qa-match";
    const heading = document.createElement("div");
    heading.className = "qa-match-heading";
    const asin = document.createElement("span");
    asin.textContent = `Product ${match.asin}`;
    const similarity = document.createElement("span");
    similarity.textContent = `${Math.round(Number(match.similarity) * 100)}% match`;
    heading.append(asin, similarity);
    const question = document.createElement("h4");
    question.textContent = match.question;
    const answer = document.createElement("p");
    answer.textContent = match.answer;
    article.append(heading, question, answer);
    container.append(article);
  }
}

function renderSqlResult(container, result) {
  container.replaceChildren();
  addOutputMessage(container, result.message);
  const query = document.createElement("pre");
  query.className = "query-block";
  query.textContent = result.query;
  container.append(query);
  const wrap = document.createElement("div");
  wrap.className = "result-table-wrap";
  const table = document.createElement("table");
  table.className = "result-table";
  const head = document.createElement("thead");
  const headRow = document.createElement("tr");
  for (const column of result.columns) {
    const cell = document.createElement("th");
    cell.scope = "col";
    cell.textContent = column;
    headRow.append(cell);
  }
  head.append(headRow);
  table.append(head);
  const body = document.createElement("tbody");
  for (const row of result.rows) {
    const rowElement = document.createElement("tr");
    for (const value of row) {
      const cell = document.createElement("td");
      cell.textContent = value === null ? "—" : String(value);
      rowElement.append(cell);
    }
    body.append(rowElement);
  }
  table.append(body);
  wrap.append(table);
  container.append(wrap);
}

function setButtonBusy(button, busy, pendingText) {
  if (!button.dataset.defaultLabel) {
    button.dataset.defaultLabel = button.textContent.trim();
  }
  button.disabled = busy;
  button.textContent = busy ? pendingText : button.dataset.defaultLabel;
}

$$(".product-tab").forEach((button) => {
  button.addEventListener("click", () => selectProduct(button.dataset.product));
});
$$("[data-open-product]").forEach((link) => {
  link.addEventListener("click", () => selectProduct(link.dataset.openProduct));
});

$("#forecast-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const button = $("button[type='submit']", form);
  const output = $("#forecast-output");
  setButtonBusy(button, true, "Building…");
  setOutputLoading(output, "Loading store history and building forecast…");
  try {
    const result = await apiRequest("/api/v1/forecast", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        store: Number($("#forecast-store").value),
        horizon: Number($("#forecast-horizon").value),
      }),
    });
    renderForecastResult(output, result);
  } catch (error) {
    setOutputError(output, error.message);
    setApiStatus("offline", "API not responding", "Retry after the free service has started.");
  } finally {
    setButtonBusy(button, false);
  }
});

$("#apparel-image").addEventListener("change", (event) => {
  const file = event.currentTarget.files[0];
  const preview = $("#apparel-preview-image");
  if (!file) {
    preview.hidden = true;
    $("#apparel-preview").querySelector("span").hidden = false;
    return;
  }
  const previousUrl = preview.dataset.objectUrl;
  if (previousUrl) URL.revokeObjectURL(previousUrl);
  const objectUrl = URL.createObjectURL(file);
  preview.dataset.objectUrl = objectUrl;
  preview.src = objectUrl;
  preview.hidden = false;
  $("#apparel-preview").querySelector("span").hidden = true;
});

$("#apparel-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const button = $("button[type='submit']", form);
  const output = $("#apparel-output");
  const image = $("#apparel-image").files[0];
  if (!image) return;
  if (image.size > 8 * 1024 * 1024) {
    setOutputError(output, "Choose an image that is 8 MB or smaller.");
    return;
  }
  setButtonBusy(button, true, "Classifying…");
  setOutputLoading(output, "Preparing image and running the classifier…");
  try {
    const body = new FormData();
    body.append("image", image);
    const result = await apiRequest("/api/v1/apparel", { method: "POST", body });
    output.replaceChildren();
    addOutputMessage(output, result.note, true);
    for (const prediction of result.predictions) {
      const row = document.createElement("div");
      row.className = "prediction-row";
      const label = document.createElement("span");
      label.textContent = prediction.label;
      const track = document.createElement("span");
      track.className = "prediction-track";
      const fill = document.createElement("span");
      fill.className = "prediction-fill";
      fill.style.display = "block";
      fill.style.width = `${Math.max(0, Math.min(100, Number(prediction.score) * 100))}%`;
      track.append(fill);
      const score = document.createElement("strong");
      score.textContent = `${Math.round(Number(prediction.score) * 100)}%`;
      row.append(label, track, score);
      output.append(row);
    }
  } catch (error) {
    setOutputError(output, error.message);
    setApiStatus("offline", "API not responding", "Retry after the free service has started.");
  } finally {
    setButtonBusy(button, false);
  }
});

const reviewExamples = {
  positive: "Love this dress!  it's sooo pretty.  i happened to find it in a store, and i'm glad i did bc i never would have ordered it online bc it's petite.  i bought a petite and am 5'8\".  i love the length on me- hits just a little below the knee.  would definitely be a true midi on someone who is truly petite.",
  negative: "3 tags sewn in, 2 small (about 1'' long) and 1 huge (about 2'' x 3''). very itchy so i cut them out. then the thread left behind was plasticy and even more itchy! how can you make an intimates item with such itchy tags? not comfortable at all!",
};
$$("[data-review-example]").forEach((button) => {
  button.addEventListener("click", () => {
    $("#review-text").value = reviewExamples[button.dataset.reviewExample];
  });
});

$("#review-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const button = $("button[type='submit']", form);
  const output = $("#review-output");
  setButtonBusy(button, true, "Analyzing…");
  setOutputLoading(output, "Reading the review and measuring sentiment…");
  try {
    const result = await apiRequest("/api/v1/reviews", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: $("#review-text").value }),
    });
    renderReviewResult(output, result);
  } catch (error) {
    setOutputError(output, error.message);
    setApiStatus("offline", "API not responding", "Retry after the free service has started.");
  } finally {
    setButtonBusy(button, false);
  }
});

$$("[data-qa-example]").forEach((button) => {
  button.addEventListener("click", () => {
    $("#qa-question").value = button.dataset.qaExample;
    $("#qa-question").focus();
  });
});

$("#qa-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const button = $("button[type='submit']", form);
  const output = $("#qa-output");
  setButtonBusy(button, true, "Searching…");
  setOutputLoading(output, "Searching historical product Q&A…");
  try {
    const result = await apiRequest("/api/v1/qa", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: $("#qa-question").value }),
    });
    renderQaResult(output, result);
  } catch (error) {
    setOutputError(output, error.message);
    setApiStatus("offline", "API not responding", "Retry after the free service has started.");
  } finally {
    setButtonBusy(button, false);
  }
});

$$("[data-sql-example]").forEach((button) => {
  button.addEventListener("click", () => {
    $("#sql-question").value = button.dataset.sqlExample;
    $("#sql-question").focus();
  });
});

$("#sql-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const button = $("button[type='submit']", form);
  const output = $("#sql-output");
  setButtonBusy(button, true, "Analyzing…");
  setOutputLoading(output, "Checking the question and reading Kaggle Online Retail transactions…");
  try {
    const result = await apiRequest("/api/v1/sql/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: $("#sql-question").value }),
    });
    renderSqlResult(output, result);
  } catch (error) {
    setOutputError(output, error.message);
    setApiStatus("offline", "API not responding", "Retry after the free service has started.");
  } finally {
    setButtonBusy(button, false);
  }
});

async function checkApiAndLoadStores() {
  setApiStatus("loading", "Waking product API", "The free Hugging Face Space may need a moment to resume.");
  try {
    await apiRequest("/health");
    setApiStatus("online", "Product API online", "Five product endpoints are ready.");
    const response = await apiRequest("/api/v1/forecast/stores");
    const select = $("#forecast-store");
    select.replaceChildren();
    for (const store of response.stores) {
      const option = document.createElement("option");
      option.value = store;
      option.textContent = `Store ${store}`;
      select.append(option);
    }
    $("#forecast-metric").textContent = "Chronological holdout · compared with baseline";
  } catch (error) {
    setApiStatus("offline", "Product API unavailable", error.message);
    const select = $("#forecast-store");
    select.replaceChildren();
    const option = document.createElement("option");
    option.value = "";
    option.textContent = "API unavailable";
    select.append(option);
    $("#forecast-metric").textContent = "Evaluation is available when the API is online";
  }
}

$("#current-year").textContent = String(new Date().getFullYear());
$$(".product-tab").forEach((tab) => {
  tab.setAttribute("aria-pressed", String(tab.classList.contains("is-active")));
});
checkApiAndLoadStores();
