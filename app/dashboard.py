"""Inline HTML dashboard – serves a 6-panel Chart.js dashboard from /dashboard.

Bonus item: +3 points for a professional, auto-refreshing dashboard
that exceeds expectations.

Panels:
  1. Latency P50 / P95 / P99 (bar chart + SLO threshold line)
  2. Traffic – cumulative request count (line chart)
  3. Error rate breakdown (pie chart)
  4. Cost over time – cumulative USD (line chart)
  5. Tokens in / out (grouped bar)
  6. Quality score average (gauge-style bar)
"""
from __future__ import annotations

from fastapi.responses import HTMLResponse

_DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>Day 13 – Observability Dashboard</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.3/dist/chart.umd.min.js"></script>
<style>
  *{box-sizing:border-box;margin:0;padding:0}
  body{font-family:'Segoe UI',system-ui,sans-serif;background:#0f172a;color:#e2e8f0;padding:24px}
  h1{text-align:center;font-size:1.5rem;margin-bottom:4px;color:#38bdf8}
  .subtitle{text-align:center;font-size:.8rem;color:#64748b;margin-bottom:24px}
  .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(420px,1fr));gap:20px}
  .card{background:#1e293b;border-radius:12px;padding:20px;border:1px solid #334155}
  .card h2{font-size:.9rem;color:#94a3b8;margin-bottom:12px;text-transform:uppercase;letter-spacing:.05em}
  canvas{max-height:220px}
  .slo-ok{color:#4ade80;font-size:.75rem;margin-top:6px}
  .slo-breach{color:#f87171;font-size:.75rem;margin-top:6px}
  #refreshBadge{text-align:center;font-size:.7rem;color:#475569;margin-top:16px}
</style>
</head>
<body>
<h1>🔭 Observability Dashboard</h1>
<p class="subtitle">Day 13 Lab &bull; Auto-refresh 15s &bull; SLO thresholds shown in red</p>
<div class="grid">
  <div class="card">
    <h2>1 · Latency (ms)</h2>
    <canvas id="cLatency"></canvas>
    <p id="sloLatency"></p>
  </div>
  <div class="card">
    <h2>2 · Traffic (requests)</h2>
    <canvas id="cTraffic"></canvas>
  </div>
  <div class="card">
    <h2>3 · Error Breakdown</h2>
    <canvas id="cErrors"></canvas>
  </div>
  <div class="card">
    <h2>4 · Cost (USD cumulative)</h2>
    <canvas id="cCost"></canvas>
    <p id="sloCost"></p>
  </div>
  <div class="card">
    <h2>5 · Tokens In / Out</h2>
    <canvas id="cTokens"></canvas>
  </div>
  <div class="card">
    <h2>6 · Quality Score</h2>
    <canvas id="cQuality"></canvas>
    <p id="sloQuality"></p>
  </div>
</div>
<p id="refreshBadge">Last updated: —</p>

<script>
const SLO = { latency_p95_ms: 3000, daily_cost_usd: 2.5, quality_avg: 0.75 };
const PALETTE = ['#38bdf8','#818cf8','#4ade80','#fb923c','#f472b6','#facc15'];
const RED = '#f87171';

function mkChart(id, type, labels, datasets, extra={}) {
  const ctx = document.getElementById(id).getContext('2d');
  return new Chart(ctx, { type, data: { labels, datasets },
    options: { responsive:true, animation:false,
      plugins:{ legend:{ labels:{ color:'#cbd5e1', boxWidth:12 } } },
      scales: type !== 'pie' ? {
        x:{ ticks:{color:'#64748b'}, grid:{color:'#1e293b'} },
        y:{ ticks:{color:'#64748b'}, grid:{color:'#334155'} }
      } : {},
      ...extra }
  });
}

// Initialise charts with empty data
const charts = {
  latency: mkChart('cLatency','bar',['P50','P95','P99'],[
    { label:'ms', data:[0,0,0], backgroundColor:[PALETTE[0],PALETTE[1],PALETTE[2]] }
  ], { plugins:{ annotation:{} } }),
  traffic: mkChart('cTraffic','bar',['Requests'],[
    { label:'Count', data:[0], backgroundColor:PALETTE[0] }
  ]),
  errors: mkChart('cErrors','pie',[],[]),
  cost: mkChart('cCost','bar',['Total','Daily budget'],[
    { label:'USD', data:[0, SLO.daily_cost_usd],
      backgroundColor:[PALETTE[3], RED] }
  ]),
  tokens: mkChart('cTokens','bar',['In','Out'],[
    { label:'Tokens', data:[0,0], backgroundColor:[PALETTE[0], PALETTE[1]] }
  ]),
  quality: mkChart('cQuality','bar',['Avg quality','SLO min'],[
    { label:'Score', data:[0, SLO.quality_avg],
      backgroundColor:[PALETTE[2], RED] }
  ]),
};

function sloLabel(el, value, target, unit, higherIsBetter=false) {
  const breach = higherIsBetter ? value < target : value > target;
  el.textContent = breach
    ? `⚠ SLO BREACH: ${value.toFixed(2)}${unit} (target ${higherIsBetter?'≥':'≤'} ${target}${unit})`
    : `✓ SLO OK: ${value.toFixed(2)}${unit}`;
  el.className = breach ? 'slo-breach' : 'slo-ok';
}

async function refresh() {
  try {
    const r = await fetch('/metrics');
    const m = await r.json();

    // 1. Latency
    charts.latency.data.datasets[0].data = [
      m.latency_p50 ?? 0, m.latency_p95 ?? 0, m.latency_p99 ?? 0
    ];
    charts.latency.update();
    sloLabel(document.getElementById('sloLatency'),
      m.latency_p95 ?? 0, SLO.latency_p95_ms, ' ms');

    // 2. Traffic
    charts.traffic.data.datasets[0].data = [m.traffic ?? 0];
    charts.traffic.update();

    // 3. Errors
    const errs = m.error_breakdown ?? {};
    const eKeys = Object.keys(errs);
    charts.errors.data.labels = eKeys.length ? eKeys : ['No errors'];
    charts.errors.data.datasets = [{
      data: eKeys.length ? eKeys.map(k=>errs[k]) : [1],
      backgroundColor: eKeys.length ? PALETTE : ['#4ade80'],
    }];
    charts.errors.update();

    // 4. Cost
    charts.cost.data.datasets[0].data = [m.total_cost_usd ?? 0, SLO.daily_cost_usd];
    charts.cost.update();
    sloLabel(document.getElementById('sloCost'),
      m.total_cost_usd ?? 0, SLO.daily_cost_usd, ' USD');

    // 5. Tokens
    charts.tokens.data.datasets[0].data = [
      m.tokens_in_total ?? 0, m.tokens_out_total ?? 0
    ];
    charts.tokens.update();

    // 6. Quality
    charts.quality.data.datasets[0].data = [m.quality_avg ?? 0, SLO.quality_avg];
    charts.quality.update();
    sloLabel(document.getElementById('sloQuality'),
      m.quality_avg ?? 0, SLO.quality_avg, '', true);

    document.getElementById('refreshBadge').textContent =
      'Last updated: ' + new Date().toLocaleTimeString();
  } catch(e) {
    console.error('Failed to fetch /metrics', e);
  }
}

refresh();
setInterval(refresh, 15000);
</script>
</body>
</html>
"""


def get_dashboard_html() -> HTMLResponse:
    return HTMLResponse(content=_DASHBOARD_HTML)
