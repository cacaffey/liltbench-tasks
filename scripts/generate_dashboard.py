#!/usr/bin/env python3
"""
Generate a self-contained HTML dashboard from history.json.

Usage:
  python3 scripts/generate_dashboard.py history.json dashboard.html

The generated dashboard.html has zero external dependencies — it embeds
the data and uses vanilla JS + CSS for charts. Open it in any browser.
"""

import sys
import json
import html


def generate_dashboard(history: dict) -> str:
    """Build a self-contained HTML dashboard string."""
    data_json = json.dumps(history, indent=None)
    escaped = html.escape(data_json, quote=True)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Model Evaluation Dashboard</title>
<style>
  :root {{
    --bg: #0f1117;
    --surface: #1a1d27;
    --surface2: #242836;
    --border: #2d3348;
    --text: #e2e8f0;
    --text-dim: #8892a8;
    --accent: #6c8cff;
    --green: #34d399;
    --yellow: #fbbf24;
    --red: #f87171;
    --font: 'SF Mono', 'Cascadia Code', 'Fira Code', monospace;
  }}
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  body {{
    font-family: var(--font);
    background: var(--bg);
    color: var(--text);
    padding: 2rem;
    line-height: 1.6;
  }}
  h1 {{
    font-size: 1.5rem;
    margin-bottom: 0.25rem;
    letter-spacing: -0.02em;
  }}
  .subtitle {{ color: var(--text-dim); font-size: 0.8rem; margin-bottom: 2rem; }}
  .controls {{
    display: flex;
    gap: 1rem;
    margin-bottom: 2rem;
    flex-wrap: wrap;
    align-items: center;
  }}
  .controls label {{ color: var(--text-dim); font-size: 0.75rem; }}
  select {{
    background: var(--surface);
    color: var(--text);
    border: 1px solid var(--border);
    padding: 0.4rem 0.6rem;
    border-radius: 4px;
    font-family: var(--font);
    font-size: 0.8rem;
  }}
  .card {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 1.5rem;
    margin-bottom: 1.5rem;
  }}
  .card h2 {{
    font-size: 0.9rem;
    color: var(--text-dim);
    text-transform: uppercase;
    letter-spacing: 0.05em;
    margin-bottom: 1rem;
  }}
  .chart-container {{
    width: 100%;
    overflow-x: auto;
  }}
  .bar-group {{
    display: flex;
    align-items: center;
    margin-bottom: 0.6rem;
    gap: 0.75rem;
  }}
  .bar-label {{
    width: 200px;
    min-width: 200px;
    font-size: 0.7rem;
    text-align: right;
    color: var(--text-dim);
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }}
  .bar-track {{
    flex: 1;
    height: 24px;
    background: var(--surface2);
    border-radius: 4px;
    position: relative;
    min-width: 200px;
  }}
  .bar-fill {{
    height: 100%;
    border-radius: 4px;
    transition: width 0.4s ease;
    display: flex;
    align-items: center;
    padding-left: 8px;
    font-size: 0.7rem;
    font-weight: 600;
    color: var(--bg);
    min-width: fit-content;
  }}
  .bar-fill.high {{ background: var(--green); }}
  .bar-fill.mid {{ background: var(--yellow); }}
  .bar-fill.low {{ background: var(--red); }}
  table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 0.75rem;
  }}
  th, td {{
    padding: 0.6rem 0.8rem;
    text-align: left;
    border-bottom: 1px solid var(--border);
  }}
  th {{ color: var(--text-dim); font-weight: 500; text-transform: uppercase; letter-spacing: 0.04em; }}
  td.pass {{ color: var(--green); }}
  td.warn {{ color: var(--yellow); }}
  td.fail {{ color: var(--red); }}
  .trend-section {{ margin-top: 1rem; }}
  .trend-row {{ display: flex; align-items: center; gap: 0.5rem; margin-bottom: 0.5rem; }}
  .trend-label {{ width: 200px; min-width: 200px; font-size: 0.7rem; text-align: right; color: var(--text-dim); }}
  .trend-points {{ display: flex; gap: 2px; align-items: end; height: 40px; }}
  .trend-bar {{
    width: 18px;
    border-radius: 2px 2px 0 0;
    transition: height 0.3s ease;
    cursor: pointer;
    position: relative;
  }}
  .trend-bar:hover::after {{
    content: attr(data-tip);
    position: absolute;
    bottom: 105%;
    left: 50%;
    transform: translateX(-50%);
    background: var(--surface2);
    border: 1px solid var(--border);
    padding: 2px 6px;
    border-radius: 3px;
    font-size: 0.65rem;
    white-space: nowrap;
    color: var(--text);
    z-index: 10;
  }}
  .meta {{ font-size: 0.7rem; color: var(--text-dim); margin-top: 2rem; text-align: center; }}
  .empty {{ color: var(--text-dim); font-style: italic; padding: 2rem; text-align: center; }}
</style>
</head>
<body>
<h1>Model Evaluation Dashboard</h1>
<p class="subtitle">Auto-generated from evaluation branch history</p>

<div class="controls">
  <div>
    <label>Task</label><br>
    <select id="taskFilter"><option value="__all__">All Tasks</option></select>
  </div>
  <div>
    <label>View</label><br>
    <select id="viewMode">
      <option value="latest">Latest Run</option>
      <option value="trend">Trend Over Time</option>
      <option value="table">Full Table</option>
    </select>
  </div>
</div>

<div id="dashboard"></div>
<p class="meta" id="meta"></p>

<script id="eval-data" type="application/json">{escaped}</script>
<script>
(function() {{
  const raw = document.getElementById('eval-data').textContent;
  const history = JSON.parse(raw);
  const runs = history.runs || [];

  if (!runs.length) {{
    document.getElementById('dashboard').innerHTML = '<div class="empty">No evaluation data yet. Run the workflow to populate.</div>';
    return;
  }}

  // Populate task filter
  const allTasks = new Set();
  runs.forEach(r => (r.tasks || []).forEach(t => allTasks.add(t)));
  const taskSelect = document.getElementById('taskFilter');
  [...allTasks].sort().forEach(t => {{
    const o = document.createElement('option');
    o.value = t; o.textContent = t;
    taskSelect.appendChild(o);
  }});

  function rateClass(r) {{ return r >= 80 ? 'high' : r >= 50 ? 'mid' : 'low'; }}
  function cellClass(r) {{ return r >= 80 ? 'pass' : r >= 50 ? 'warn' : 'fail'; }}

  function renderLatest(task) {{
    const latest = runs[runs.length - 1];
    const results = latest.results || {{}};
    const tasks = task === '__all__' ? Object.keys(results).sort() : [task];
    let html = `<div class="card"><h2>Latest Run #${{latest.run_number}} — ${{new Date(latest.timestamp).toLocaleDateString()}}</h2><div class="chart-container">`;

    tasks.forEach(t => {{
      const models = results[t] || {{}};
      Object.entries(models).sort((a,b) => b[1].pass_rate - a[1].pass_rate).forEach(([m, s]) => {{
        const pct = s.pass_rate;
        html += `<div class="bar-group">
          <div class="bar-label" title="${{t}} / ${{m}}">${{t.length > 12 ? t.slice(0,12)+'…' : t}} / ${{m.split('/').pop()}}</div>
          <div class="bar-track"><div class="bar-fill ${{rateClass(pct)}}" style="width:${{Math.max(pct, 4)}}%">${{pct.toFixed(1)}}%</div></div>
        </div>`;
      }});
    }});
    html += '</div></div>';
    return html;
  }}

  function renderTrend(task) {{
    let html = '<div class="card"><h2>Pass Rate Over Time</h2><div class="trend-section">';
    const allModels = new Set();
    const taskFilter = task === '__all__' ? null : task;

    runs.forEach(r => {{
      Object.values(r.results || {{}}).forEach(taskData => {{
        Object.keys(taskData).forEach(m => allModels.add(m));
      }});
    }});

    [...allModels].sort().forEach(model => {{
      html += `<div class="trend-row"><div class="trend-label">${{model.split('/').pop()}}</div><div class="trend-points">`;
      runs.forEach(r => {{
        let total_p = 0, total_t = 0;
        const tasks = taskFilter ? [taskFilter] : Object.keys(r.results || {{}});
        tasks.forEach(t => {{
          const s = (r.results || {{}})[t]?.[model];
          if (s) {{ total_p += s.passes; total_t += s.total; }}
        }});
        const rate = total_t > 0 ? (total_p / total_t) * 100 : 0;
        const h = Math.max(rate * 0.4, 2);
        html += `<div class="trend-bar ${{rateClass(rate)}}" style="height:${{h}}px;background:var(--${{rate>=80?'green':rate>=50?'yellow':'red'}})" data-tip="Run #${{r.run_number}}: ${{rate.toFixed(1)}}%"></div>`;
      }});
      html += '</div></div>';
    }});
    html += '</div></div>';
    return html;
  }}

  function renderTable(task) {{
    const latest = runs[runs.length - 1];
    const results = latest.results || {{}};
    const models = latest.models || [];
    const tasks = task === '__all__' ? Object.keys(results).sort() : [task];

    let html = '<div class="card"><h2>Detailed Results</h2><table><thead><tr><th>Task</th>';
    models.forEach(m => {{ html += `<th>${{m.split('/').pop()}}</th>`; }});
    html += '</tr></thead><tbody>';

    tasks.forEach(t => {{
      html += `<tr><td>${{t}}</td>`;
      models.forEach(m => {{
        const s = (results[t] || {{}})[m];
        if (!s) {{ html += '<td>—</td>'; return; }}
        html += `<td class="${{cellClass(s.pass_rate)}}">${{s.passes}}/${{s.total}} (${{s.pass_rate.toFixed(1)}}%)</td>`;
      }});
      html += '</tr>';
    }});
    html += '</tbody></table></div>';
    return html;
  }}

  function render() {{
    const task = taskSelect.value;
    const view = document.getElementById('viewMode').value;
    const el = document.getElementById('dashboard');
    if (view === 'latest') el.innerHTML = renderLatest(task);
    else if (view === 'trend') el.innerHTML = renderTrend(task);
    else el.innerHTML = renderTable(task);
    document.getElementById('meta').textContent = `${{runs.length}} run(s) · Last updated ${{new Date(runs[runs.length-1].timestamp).toLocaleString()}}`;
  }}

  taskSelect.addEventListener('change', render);
  document.getElementById('viewMode').addEventListener('change', render);
  render();
}})();
</script>
</body>
</html>"""


def main():
    if len(sys.argv) != 3:
        print(
            "Usage: generate_dashboard.py <history.json> <output.html>", file=sys.stderr
        )
        sys.exit(1)

    with open(sys.argv[1], "r") as f:
        history = json.load(f)

    dashboard_html = generate_dashboard(history)
    with open(sys.argv[2], "w") as f:
        f.write(dashboard_html)

    run_count = len(history.get("runs", []))
    print(f"Dashboard generated with {run_count} run(s).", file=sys.stderr)


if __name__ == "__main__":
    main()
