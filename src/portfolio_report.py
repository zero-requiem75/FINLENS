"""Offline summaries. No network requests, daily data or external fonts."""

from diversification import CODES, METRICS, performance

LABELS = [
    "Full study · 2000–2025",
    "Financial crisis · 2008",
    "COVID-19 · Feb–Apr 2020",
]
STYLE = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>FINLENS | Diversification</title><style>
*{box-sizing:border-box}body{max-width:1140px;padding:18px;margin:auto;color:#142f46;font:15px/1.42 Arial,sans-serif;font-variant-numeric:tabular-nums}
header,footer{border-top:3px solid #08786e;padding-top:9px;color:#215d61;font-size:13px}
h1{font-size:28px;line-height:1.12;margin:15px 0 8px}h2,summary{font-size:19px;margin:14px 0 5px;font-weight:bold}
p{margin:6px 0 13px}summary{cursor:pointer;background:#eaf2f4;padding:12px;border-left:5px solid #007568}
table{width:100%;border-collapse:collapse;white-space:nowrap;font-size:14px}th,td{padding:6px;text-align:right;border-bottom:1px solid #dae4e8}
th{color:white;background:#173549}td:first-child,th:first-child{text-align:left}tr.focus{background:#daf2ea;font-weight:bold}
.scroll{overflow:auto}a{color:#026761}.grid{display:grid;grid-template-columns:1fr 1fr;gap:20px}
.grid td,.grid th{text-align:center;padding:5px 3px;font-size:12px}.grid table{min-width:460px}
.cards{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:14px 0}
.cards div{padding:11px;background:#eff4f6;border-top:3px solid #08786e}.cards b{font-size:24px;display:block}
table:has(.bar) :is(td,th):nth-child(2){text-align:left}.bar{display:inline-block;height:10px;background:#50789b;vertical-align:middle}
@media screen and (max-width:990px){.grid{display:block}}@media screen and (max-width:580px){.cards{display:block}}
@page{size:A4;margin:13mm}@media print{body{padding:0;font-size:14px;print-color-adjust:exact}td,th{font-size:13px;padding:5px}}
</style>"""
FOOT = """<footer>Kenneth R. French Data Library · October 2026 vintage · Daily value-weighted US industries.
Basket weights start at 10% each and drift until the next monthly reset. Nominal returns exclude costs and taxes.
The 34 monthly reconciliation exceptions remain unresolved. Comparisons share dates and holdings. They describe this sample only.</footer></html>"""


def table(head, rows):
    return (
        '<div class="scroll"><table><thead><tr>'
        + "".join(f"<th>{x}</th>" for x in head)
        + "</tr></thead><tbody>"
        + "".join(
            ('<tr class="focus">' if row[0] == "Basket" else "<tr>")
            + "".join(f"<td>{x}</td>" for x in row)
            + "</tr>"
            for row in rows
        )
        + "</tbody></table></div>"
    )


def memo(r):
    v = r["views"][0]
    b = v["metrics"]["Basket"]
    rows = []
    for k, m in sorted(
        v["metrics"].items(), key=lambda pair: pair[1]["volatility_pct"]
    ):
        vol = m["volatility_pct"]
        color = "#007568" if k == "Basket" else "#50789b"
        rows.append(
            [
                k,
                f'<span class="bar" style="width:{vol * 5:.2f}px;background:{color}"></span>',
                f"{vol:.2f}%",
                f"{m['max_drawdown_pct']:.2f}%",
                f"{m['return_pct']:+,.2f}%",
            ]
        )
    years = [sum(row[m]["better"] > 5 for row in r["annual"].values()) for m in METRICS]
    cards = "".join(
        f"<div>{label}<b>{v['comparison'][key]['better']} of 10</b></div>"
        for key, label in zip(
            METRICS, ["Higher total return", "Lower volatility", "Smaller drawdown"]
        )
    )
    return (
        STYLE
        + f"""<header>FINLENS &nbsp; / &nbsp; 3.2 &nbsp; · &nbsp; PORTFOLIO COMPARISON &nbsp; / &nbsp; 2000–2025</header>
    <h1>How often did diversification reduce risk?</h1>
    <p>Across {v["sessions"]:,} sessions, the basket fluctuated less than eight single industries. Healthcare and consumer nondurables
    were steadier. Both also had smaller peak losses.</p><div class="cards">{cards}</div>
    <h2>Annualised volatility, from lowest to highest</h2>
    {table(["Holding", "Relative bar length", "Annualised", "Worst fall", "Total return"], rows)}
    <p>Bars start at zero. Total return compounds over 26 years. The basket fell from its October 2007 peak to its March 2009 low
    and regained that peak on {b["recovery"]}. The 2008 replay measures only losses inside that year.</p>
    <h2>How consistent was the result?</h2>
    <p>In {years[1]} of 26 calendar years, the basket had lower volatility than a majority of industries.
    It had a smaller worst fall in {years[2]} years and a higher return in {years[0]}. Each year starts with a fresh peak.</p>
    <h2>Industries moved together more during both shocks</h2>
    <p>Mean daily return correlation across 45 pairs rose from {v["mean_pair"]:.3f} over the full study
    to {r["views"][1]["mean_pair"]:.3f} in 2008 and {r["views"][2]["mean_pair"]:.3f} in February–April 2020.
    The overlapping windows differ in length. These figures cannot establish what caused the losses.</p>"""
        + FOOT
    )


def heatmap(matrix):
    html = "<table><tr><th>r</th>" + "".join(f"<th>{k}</th>" for k in CODES) + "</tr>"
    for k, row in zip(CODES, matrix):
        html += f"<tr><th>{k}</th>"
        for x in row:
            end = (0, 92, 91) if x >= 0 else (164, 65, 26)
            rgb = tuple(round(248 + (c - 248) * min(1, abs(x))) for c in end)
            html += f'<td style="background:rgb{rgb};color:{"white" if abs(x) > 0.61 else "#102735"}">{x:.2f}</td>'
        html += "</tr>"
    return html + "</table>"


def section(label, v):
    actual = []
    gaps = []
    weights = []
    for k, m in v["metrics"].items():
        actual.append(
            [
                k,
                *[
                    f"{m[j]:+.2f}%" if j != "volatility_pct" else f"{m[j]:.2f}%"
                    for j in METRICS
                ],
                m["peak"],
                m["trough"],
                m["recovery"] or "Unrecovered",
                m["sessions_to_recover"] or "—",
            ]
        )
        if k != "Basket":
            gaps.append(
                [k, *[f"{v['comparison'][j]['gap_pp'][k]:+.2f}" for j in METRICS]]
            )
            weights.append([k, *[f"{x:.2f}%" for x in v["weights"][k].values()]])
    counts = [
        [label, *[v["comparison"][j][key] for key in ["better", "worse", "tied"]]]
        for label, j in zip(
            ["Higher return", "Lower volatility", "Smaller drawdown"], METRICS
        )
    ]
    return f"""<details {"open" if label == LABELS[0] else ""}><summary>{label} &nbsp; / &nbsp; {v["sessions"]:,} sessions</summary>
    <p>{v["start"]} to {v["end"]} · Base 100 at {v["base"]} · {v["resets"]} monthly resets. Recovery tracked through 31 December 2025.
    Sessions count from the low to first recovery.</p>
    {table(["Holding", "Total return", "Annualised volatility", "Worst fall", "Peak", "Low", "Recovered", "Sessions"], actual)}
    <h2>How did the basket compare?</h2>
    {table(["Measure", "Helped", "Hurt", "Tied"], counts)}
    <h2>Daily return correlation and basket weights</h2>
    <p>Mean of 45 pairs <b>{v["mean_pair"]:.3f}</b> · Orange −1, white 0, teal +1.
    Weights start at 10% each. The table shows closing weights before any monthly reset.</p>
    <div class="grid"><div class="scroll">{heatmap(v["matrix"])}</div>
    {table(["Industry", "Minimum", "Maximum", "Final"], weights)}</div>
    <h2>Basket advantage in percentage points</h2>
    <p>Positive values favour the basket. Return and signed drawdown use basket minus industry. Volatility uses industry minus basket.</p>
    {table(["Industry", "Return", "Volatility", "Drawdown"], gaps)}</details>"""


def detail(r):
    years = [
        [
            year,
            *[
                f"{row[m]['better']} / {row[m]['worse']} / {row[m]['tied']}"
                for m in METRICS
            ],
        ]
        for year, row in r["annual"].items()
    ]
    return (
        STYLE
        + """<header>FINLENS &nbsp; / &nbsp; PORTFOLIO LAB &nbsp; / &nbsp; <a href="memo.html">Analyst memo</a></header>
    <h1>Ten industries and a monthly basket</h1><p>Expand any period to compare the same holdings on matching dates.
    Each single-industry investment allocates 100% to that industry.</p>"""
        + " · ".join(f"<b>{k}</b> {name}" for k, name in zip(CODES, performance.NAMES))
        + "".join(section(label, v) for label, v in zip(LABELS, r["views"]))
        + """
    <details><summary>Year by year · 26 calendar years</summary>
    <p>Each cell counts industries where the basket helped / hurt / tied. Drawdown peaks restart each year.</p>"""
        + table(
            ["Year", "Higher return", "Lower volatility", "Smaller drawdown"], years
        )
        + "</details><br>"
        + FOOT
    )
