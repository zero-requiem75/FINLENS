"""Only percentile summaries enter these charts. Never embed source rows or path IDs."""

import json

STYLE = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>FINLENS | Historical simulation</title><style>
*{box-sizing:border-box}body{max-width:900px;margin:auto;padding:22px;font:16px/1.4 Arial,sans-serif;color:#16334a;font-variant-numeric:tabular-nums}
header,footer{border-top:3px solid #08786e;padding-top:10px;color:#205c60;font-size:13px}
h1{font-size:29px;line-height:1.1;margin:16px 0 8px}h2{font-size:19px;margin:14px 0 4px}
p{margin:5px 0 10px}svg{display:block;width:100%;height:auto}table{width:100%;border-collapse:collapse;font-size:14px}
th,td{padding:7px;text-align:right;border-bottom:1px solid #d1dfe3}th:first-child,td:first-child{text-align:left}
th{color:white;background:#16334a}tr:nth-child(2){background:#e8f4f2}
label{display:block;font-weight:bold}input{width:100%;accent-color:#00756c;cursor:pointer}
nav{background:#eff5f7;padding:12px;border-radius:8px;position:sticky;top:0;z-index:2}
output{display:block;color:#095d58;font-weight:bold;padding:4px 0}
.scroll{overflow:auto}a{color:#075c58}
@page{size:A4;margin:13mm}@media print{body{font-size:14px;padding:0}td,th{font-size:13px;padding:5px}nav{display:none}}
</style>"""
FOOT = """<footer>FINLENS · Historical resampling for education · Kenneth R. French Data Library, October 2026 vintage.
Daily US industry returns, 2000–2025. Seed 42. Nominal values exclude costs and tax. Blocks preserve joint daily moves but break
dependence at their boundaries. Unseen shocks may be missing. The 34 monthly reconciliation exceptions remain open.</footer></html>"""


def fan(q, ident):
    # Common axes on both charts for the pinned scenarios.
    if q.min() < 70 or q.max() > 150:
        raise ValueError("chart range")

    def x(t):
        return 50 + 628 * t / 252

    def y(v):
        return 18 + (150 - v) * 3

    def line(series):
        return [f"{x(i):.2f},{y(v):.2f}" for i, v in enumerate(series)]

    lo, mid, hi = [line(row) for row in q]
    parts = [
        f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 308" width="800" height="308" role="img" aria-labelledby="title{ident}">
    <title id="title{ident}">Simulated wealth by session. Shaded fifth to ninety-fifth percentiles and solid median, {ident}-session blocks.</title>
    <rect width="800" height="308" fill="#f2f6f8" rx="10"/><g font-family="Arial,sans-serif" font-size="14" fill="#284659">"""
    ]
    for v in [70, 80, 90, 100, 110, 120, 130, 140, 150]:
        parts.append(
            f'<text x="40" y="{y(v) + 5}" text-anchor="end">{v}</text><path d="M50 {y(v)}H678" stroke="#d8e2e6"/>'
        )
    for t in [0, 42, 84, 126, 168, 210, 252]:
        parts.append(f'<text x="{x(t)}" y="278" text-anchor="middle">{t}</text>')
    parts.append(f"""<polygon points="{" ".join(hi + lo[::-1])}" fill="#b7dfdc"/>
    <path d="M50 {y(100)}H678" stroke="#96512a" stroke-width="1.7" stroke-dasharray="6 4"/>
    <text x="688" y="{y(100) + 5}" fill="#87431f">Start 100</text>
    <text x="364" y="300" text-anchor="middle">Simulated trading sessions</text>""")
    for points, values, label, width, col in zip(
        [lo, mid, hi],
        q,
        ["P05", "P50", "P95"],
        [1.3, 3, 1.3],
        ["#357d80", "#004f4a", "#357d80"],
    ):
        parts.append(f"""<polyline points="{" ".join(points)}" fill="none" stroke="{col}" stroke-width="{width}"/>
        <text x="688" y="{y(values[-1]) + 5}" fill="{col}" font-weight="bold">{label}  {values[-1]:.2f}</text>""")
    parts.append(
        f'<path id="cursor{ident}" d="M678 18V258" stroke="#203e56" opacity=".5"/></g></svg>'
    )
    return "".join(parts)


def comparison(r):
    rows = ""
    for m in r["scenarios"]:
        lo, mid, hi = m["terminal"]
        rows += f"""<tr><td>{m["block"]} sessions</td><td>{lo:.2f}</td><td>{mid:.2f}</td><td>{hi:.2f}</td>
        <td>{m["losses"]} ({m["loss_pct"]:.2f}%)</td><td>{m["median_max_drawdown_pct"]:.2f}%</td></tr>"""
    return f"""<div class="scroll"><table><tr><th>Block length</th><th>P05</th><th>Median</th><th>P95</th><th>Ended below 100</th><th>Median worst fall</th></tr>{rows}</table></div>"""


def memo(r, fans):
    a = r["scenarios"][0]
    return (
        STYLE
        + f"""<header>FINLENS &nbsp; / &nbsp; 3.3 &nbsp; · &nbsp; MONTE CARLO SIMULATION &nbsp; / &nbsp; 252 SESSIONS</header>
    <h1>How often did the basket finish below 100?</h1>
    <p>In the five-session block simulation, <b>{a["losses"]} of 2,000 paths ({a["loss_pct"]:.2f}%)</b> ended below their starting value.
    This share describes the simulated scenarios. It cannot tell us the chance of losing money next year.</p>
    <h2>Simulated basket wealth · five-session blocks</h2>
    {fan(fans[0], 5)}
    <p>The dark line is the median. At each session the shaded band spans the 5th to 95th percentiles.
    An individual path can move outside that band and back in.</p>
    <h2>What changed with longer blocks?</h2>
    {comparison(r)}
    <p>Both runs drew 2,000 paths. The loss share fell by {abs(r["loss_difference_pp"]):.2f} percentage points, less than
    the estimated Monte Carlo standard error of the difference ({r["difference_mc_se_pp"]:.2f} points).
    Random sampling alone could explain the gap.</p>
    <h2>Ending wealth can hide a large decline</h2>
    <p>In the main run, {a["drawdown_20"]} paths fell at least 20% from a running peak.
    Of these, {a["drawdown_20_and_no_end_loss"]} finished at or above 100. Finishing above the start does not guarantee recovery to a previous peak.</p>
    <p>Each block draws all ten industries together. The basket starts with 10% in each and restores those weights every 21 sessions.</p>"""
        + FOOT
    )


def detail(r, fans):
    data = {
        str(m["block"]): q.round(8).tolist()
        for m, q in zip(r["scenarios"], fans, strict=True)
    }
    charts = ""
    for m, q in zip(r["scenarios"], fans, strict=True):
        b = m["block"]
        charts += f"""<section><h2>{b}-session blocks · {"Main run" if b == 5 else "Sensitivity check"}</h2>
        <output id="read{b}" for="day"></output>{fan(q, b)}
        <p>Of {m["paths"]:,} paths, {m["drawdown_20"]} fell at least 20% from a peak.
        Among these, {m["drawdown_20_and_no_end_loss"]} ended at or above the starting value.</p></section>"""
    return (
        STYLE
        + """<header>FINLENS &nbsp; / &nbsp; HISTORICAL SIMULATION &nbsp; / &nbsp; <a href="memo.html">Analyst memo</a></header>
    <h1>How wide was the range of simulated outcomes?</h1>
    <p>Both panels start at 100 and reset allocations to 10% per industry every 21 sessions. Compare the same session across both runs.
    The line shows median wealth and the band covers the middle 90% at that session. Neither traces a single investment.</p>
    <nav><label for="day">Session <span id="session">252</span> of 252</label>
    <input id="day" type="range" min="0" max="252" value="252" step="1"></nav>"""
        + charts
        + """
    <h2>End of simulation · 2,000 paths per run</h2>"""
        + comparison(r)
        + """
    <p>These outcomes depend on the historical sample. The spread between loss shares is smaller than one estimated Monte Carlo standard error.
    See the memo for the assumptions.</p><script>
    const fans="""
        + json.dumps(data, separators=(",", ":"))
        + """;
    const el=id=>document.getElementById(id);
    function update(){
      const t=Number(el('day').value);
      el('session').textContent=t;
      for (const [key,rows] of Object.entries(fans)){
        const [lo,mid,hi]=rows.map(row=>row[t].toFixed(2));
        el('read'+key).textContent='Session '+t+'   ·   P05 '+lo+'   ·   Median '+mid+'   ·   P95 '+hi;
        el('cursor'+key).setAttribute('d','M'+(50+628*t/252)+' 18V258');
      }
    }
    el('day').addEventListener('input',update);
    update();
    </script>"""
        + FOOT
    )
