import { LANG, t } from "./lib.js";

const get = id => document.getElementById(id);
const planner = document.querySelector("[data-budget]");
const currency = new Intl.NumberFormat(LANG + "-CA", { style: "currency", currency: "CAD" });
const money = cents => cents == null ? "—" : currency.format(cents / 100);

// Keep cents integral throughout, including the monthly multiplier. A blank has
// no value. Reject ambiguous separators and partial parses (e.g. "12abc").
function cents(raw) {
  const text = raw.trim().replace(/[\u00a0\u202f]/g, " ");
  if (!text) return null;
  const pattern = LANG === "fr"
    ? /^(\d{1,9}|\d{1,3}(?: \d{3}){1,2})(?:[,.](\d{1,2}))?$/
    : /^(\d{1,9}|\d{1,3}(?:,\d{3}){1,2})(?:\.(\d{1,2}))?$/;
  const match = text.match(pattern);
  if (!match) return NaN;
  return Number(match[1].replace(/[ ,]/g, "")) * 100 + Number((match[2] || "").padEnd(2, "0"));
}

function estimate(key, months) {
  const field = name => get(key + "-" + name);
  let invalid = false;
  let partial = false;
  function read(name) {
    const input = field(name);
    const amount = cents(input.value);
    const error = Number.isNaN(amount);
    input.setAttribute("aria-invalid", String(error));
    get(input.id + "-error").hidden = !error;
    invalid ||= error;
    partial ||= amount === null;
    return amount;
  }
  function subtotal(...items) {
    const values = items.map(read).filter(value => value !== null);
    return values.length ? values.reduce((a, b) => a + b) : null;
  }
  const fixed = subtotal("tuition", "fees", "supplies", "other");
  const monthly = subtotal("housing", "food", "transport", "monthly");
  const living = monthly === null ? null : monthly * months;
  const grants = read("grants"), support = read("support"), loans = read("loans");
  const total = fixed === null && living === null ? null : (fixed ?? 0) + (living ?? 0);
  const net = total === null ? null : total - (grants ?? 0);
  const balance = net === null ? null : net - (support ?? 0) - (loans ?? 0);
  const amounts = { fixed, living, total, "grants-out": grants, net, "support-out": support, "loans-out": loans, balance };
  for (const [name, amount] of Object.entries(amounts)) {
    field(name).textContent = money(invalid ? null : amount);
  }
  const status = invalid ? t("Check entries") : partial ? t("Partial") : t("Complete");
  field("status").textContent = status;
  field("status").classList.toggle("complete", !invalid && !partial);
  return { total, invalid, partial, status, balance: money(invalid ? null : balance) };
}

function update() {
  const months = Number(get("months").value);
  get("period").textContent = months === 1 ? t("(1 month)") : t("({n} months)", { n: months });
  const home = estimate("home", months);
  const away = estimate("away", months);
  const delta = away.total - home.total;
  const comparison = home.invalid || away.invalid ? t("Correct the highlighted amounts to compare costs.")
    : home.partial || away.partial ? t("Complete both columns to compare total costs.")
    : delta === 0 ? t("Total costs are the same before grants.")
    : delta > 0 ? t("Living away costs {amount} more before grants.", { amount: money(delta) })
    : t("Living at home costs {amount} more before grants.", { amount: money(-delta) });
  get("difference").textContent = comparison;
  get("budget-update").textContent = t("Still to cover at home {home} ({a}), away {away} ({b}).", {
    home: home.balance, away: away.balance, a: home.status, b: away.status,
  }) + " " + comparison;
}

function clearAmounts() {
  for (const input of planner.querySelectorAll("input")) input.value = "";
  update();
}

// Only accept a known public institution ID. Never serialize the worksheet.
const picker = get("fee-school");
function showFees() {
  for (const row of document.querySelectorAll("[data-fees]")) {
    row.hidden = row.dataset.fees !== picker.value;
  }
}
picker.value = new URLSearchParams(location.search).get("institution") || "";
if (!picker.value) picker.selectedIndex = 0;
showFees();
picker.addEventListener("change", showFees);
document.querySelector("[data-fee-picker]").hidden = false;
planner.addEventListener("input", update);
get("clear-budget").addEventListener("click", clearAmounts);
window.addEventListener("pagehide", clearAmounts);
clearAmounts();
planner.hidden = false;
