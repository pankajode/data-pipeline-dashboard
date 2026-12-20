// Dashboard: fetch JSON API endpoints and render cards, tables, and a
// dependency-free canvas bar chart (no CDN, works fully offline).
const money = (n) => "$" + Number(n).toLocaleString(undefined, { maximumFractionDigits: 0 });
const get = async (path) => (await fetch(path)).json();

function table(el, headers, rows) {
  el.innerHTML =
    "<tr>" + headers.map((h) => `<th class="${h.num ? "num" : ""}">${h.label}</th>`).join("") + "</tr>" +
    rows.map((r) => "<tr>" + r.map((c, i) =>
      `<td class="${headers[i].num ? "num" : ""}">${c}</td>`).join("") + "</tr>").join("");
}

function drawDailyChart(canvas, daily) {
  const ctx = canvas.getContext("2d");
  const width = canvas.width = canvas.offsetWidth * devicePixelRatio;
  const height = canvas.height = 220 * devicePixelRatio;
  const max = Math.max(...daily.map((d) => d.revenue), 1);
  const bar = width / daily.length;
  ctx.fillStyle = "#38bdf8";
  daily.forEach((d, i) => {
    const h = (d.revenue / max) * (height - 30 * devicePixelRatio);
    ctx.fillRect(i * bar + 1, height - h, Math.max(bar - 2, 1), h);
  });
  ctx.fillStyle = "#94a3b8";
  ctx.font = `${12 * devicePixelRatio}px system-ui`;
  ctx.fillText(`peak ${money(max)}/day · ${daily[0]?.order_date} → ${daily.at(-1)?.order_date}`,
               4, 16 * devicePixelRatio);
}

async function main() {
  const [summary, daily, products, categories, countries, quality, quarantine] =
    await Promise.all(["/api/summary", "/api/daily", "/api/top-products", "/api/by-category",
                       "/api/by-country", "/api/quality", "/api/quarantine"].map(get));

  const run = summary.last_run;
  document.getElementById("run-info").textContent = run
    ? `Latest run #${run.run_id}: ${run.status} · ${run.rows_loaded} loaded · ` +
      `${run.rows_quarantined} quarantined · quality score ${(run.quality_score * 100).toFixed(1)}%`
    : "No pipeline runs yet — run: python -m pipeline.run";

  document.getElementById("cards").innerHTML = [
    ["Revenue", money(summary.revenue)], ["Orders", summary.orders],
    ["Avg order value", money(summary.avg_order_value)],
    ["Customers", summary.customers], ["Refunds", summary.refunds],
  ].map(([label, value]) =>
    `<div class="card"><div class="label">${label}</div><div class="value">${value}</div></div>`).join("");

  drawDailyChart(document.getElementById("daily-chart"), daily);
  table(document.getElementById("top-products"),
        [{ label: "Product" }, { label: "Units", num: 1 }, { label: "Revenue", num: 1 }],
        products.map((p) => [p.product, p.units_sold, money(p.revenue)]));
  table(document.getElementById("by-category"),
        [{ label: "Category" }, { label: "Orders", num: 1 }, { label: "Revenue", num: 1 }],
        categories.map((c) => [c.category, c.orders, money(c.revenue)]));
  table(document.getElementById("by-country"),
        [{ label: "Country" }, { label: "Orders", num: 1 }, { label: "Revenue", num: 1 }],
        countries.map((c) => [c.country, c.orders, money(c.revenue)]));
  table(document.getElementById("quality"),
        [{ label: "Check" }, { label: "Passed", num: 1 }, { label: "Failed", num: 1 }, { label: "Result" }],
        quality.map((q) => [q.check_name, q.passed, q.failed,
          `<span class="badge ${q.failed ? "fail" : ""}">${q.failed ? "issues found" : "clean"}</span>`]));
  table(document.getElementById("quarantine"),
        [{ label: "Order" }, { label: "Issues" }],
        quarantine.map((q) => [q.order_id || "(missing)",
                                JSON.parse(q.issues).join(", ")]));
}

main().catch((err) => {
  document.getElementById("run-info").textContent =
    "Could not load data — run the pipeline first: python -m pipeline.run (" + err.message + ")";
});
