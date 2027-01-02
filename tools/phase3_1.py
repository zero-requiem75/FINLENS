"""FINLENS 3.1 | Historical stress replay with summary-only export."""

from pathlib import Path
from datetime import datetime, timezone
from importlib.metadata import version
import json
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / d) for d in ("src", "tests", "tools")]
import database as db
import git_readiness

OUT = ROOT / "reports/stress_31"
LOG = ROOT / "docs/FINLENS_Progress.md"
LABELS = ["2008 financial crisis", "Feb–Apr 2020 · COVID-19"]


def memo(windows):
    panels = ""
    for title, w in zip(LABELS, windows, strict=True):
        b = w["metrics"]["Basket"]
        bars = ""
        for key, m in sorted(
            w["metrics"].items(), key=lambda pair: pair[1]["max_drawdown_pct"]
        ):
            loss = m["max_drawdown_pct"]
            bars += f"""<div class="row {"basket" if key == "Basket" else ""}"><b>{key}</b>
            <span><i style="width:{-loss:.5f}%"></i></span><strong>{loss:.2f}%</strong></div>"""
        panels += f"""<section><h2>{title}</h2><small>{w["sessions"]} sessions · Base close {w["base"]}</small>
        <div class="fig"><div>Window return<br><em>{b["return_pct"]:+.2f}%</em></div>
        <div>Worst drawdown<br><em>{b["max_drawdown_pct"]:.2f}%</em></div></div>
        {bars}<p>Basket loss was smaller than {w["smaller"]} industries’ losses, larger than {w["larger"]} and tied with {w["ties"]}.</p>
        <hr><b>Basket recovery</b><p>Peak {b["peak"]} · Low {b["trough"]}<br>
        Regained {b["recovery"]} · {b["trough_to_recovery"]} sessions from low</p></section>"""
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><title>FINLENS | Historical stress</title>
    <style>body{{max-width:840px;margin:3% auto;padding:0 12px;font:15px/1.4 Arial,sans-serif;color:#142f46;font-variant-numeric:tabular-nums}}
    header,footer{{border-top:3px solid #08786e;padding-top:10px;color:#215d61;font-size:13px}}
    h1{{font-size:28px;line-height:1.12;margin:14px 0 6px}}h2{{font-size:19px;margin:0}}p{{margin:6px 0 12px}}
    main,.fig,.row{{display:grid;grid-template-columns:1fr 1fr;gap:14px}}
    section{{background:#f2f6f8;padding:15px;border-radius:10px}}.fig{{margin:14px 0;font-size:13px}}
    em{{font:bold 25px Arial}}.row{{grid-template-columns:52px 1fr 60px;gap:6px;align-items:center;font-size:13px;height:23px}}
    span,i{{display:block;height:9px;background:#dce6ea}}i{{background:#627e99}}strong{{text-align:right}}
    .basket i{{background:#007568}}.basket{{color:#006457}}hr{{border:0;border-top:1px solid #c9d9df}}
    article{{margin:15px 0}}@media screen and (max-width:660px){{main{{grid-template-columns:1fr}}}}
    @page{{size:A4;margin:12mm}}@media print{{body{{margin:0;font-size:13px;print-color-adjust:exact}}}}</style>
    <header>FINLENS &nbsp; / &nbsp; PORTFOLIO RISK &nbsp; / &nbsp; 3.1 &nbsp; · &nbsp; HISTORICAL REPLAY</header>
    <h1>Did spreading capital reduce the worst loss?</h1>
    <p>The ten-industry basket avoided the steepest declines in both windows. Several individual industries lost less.
    Bars show the size of each peak-to-trough fall on a shared 0–100% scale.</p>
    <main>{panels}</main><article><h2>What the closing value missed</h2>
    <p>By April 2020 the basket had regained part of its March loss. It still needed until August to reach its February peak.
    In 2008 the basket fell {windows[0]["basket_advantage_pp"]["Durbl"]:.2f} percentage points less than consumer durables
    and {-windows[0]["basket_advantage_pp"]["Hlth"]:.2f} points more than healthcare. Each series has its own peak and low.</p></article>
    <footer>Kenneth R. French Data Library · October 2026 vintage · Daily value-weighted US industries.
    Each starts at 10% of the basket and drifts between monthly resets. Nominal returns exclude costs and taxes.
    Peaks start at 100 on the prior close. Recovery follows the same holdings through 31 December 2025.
    Fixed windows can omit deeper losses outside them. The 34 monthly reconciliation exceptions remain unresolved.</footer></html>"""


def detail(windows):
    html = """<!doctype html><html lang="en"><meta charset="utf-8"><title>FINLENS | Recovery register</title>
    <style>body{font:15px/1.5 system-ui;color:#18324b;margin:3% auto;max-width:1120px}
    table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}td,th{text-align:right;padding:7px;border-bottom:1px solid #d3dfe3}
    th{background:#173549;color:white}tr:last-child{background:#dbf3ef;font-weight:bold}td:first-child{text-align:left}</style>
    <a href="memo.html">FINLENS / 3.1 / Analyst memo</a><h1>When did each holding regain its peak?</h1>
    Positive gaps show how many percentage points less the basket fell. Durations count trading sessions to recovery.
    A dash means no observed recovery duration. Follow-up ends 31 December 2025."""
    for label, w in zip(LABELS, windows, strict=True):
        html += (
            f"<h2>{label}</h2><table><tr>"
            + "".join(
                f"<th>{head}</th>"
                for head in [
                    "Series",
                    "Return",
                    "Worst fall",
                    "Gap (pp)",
                    "Peak",
                    "Low",
                    "Recovered",
                    "Status",
                    "From low",
                    "From peak",
                ]
            )
            + "</tr>"
        )
        for key, m in w["metrics"].items():
            cells = [
                key,
                f"{m['return_pct']:+.2f}%",
                f"{m['max_drawdown_pct']:.2f}%",
                f"{w['basket_advantage_pp'][key]:+.2f}" if key != "Basket" else None,
                *[
                    m[k]
                    for k in (
                        "peak",
                        "trough",
                        "recovery",
                        "status",
                        "trough_to_recovery",
                        "peak_to_recovery",
                    )
                ],
            ]
            html += (
                "<tr>"
                + "".join(f"<td>{v if v is not None else '—'}</td>" for v in cells)
                + "</tr>"
            )
        html += "</table>"
    return html + "</html>"


def record(r):
    header = "## Milestone 3.1 | Historical stress and recovery"
    old = LOG.read_text(encoding="utf-8") if LOG.exists() else "# FINLENS progress"
    if header in old:
        return
    lines = [
        header,
        "",
        f"{r['utc'][:10]} UTC · {sys.platform} · Local checks passed. Phase 2.6 accepted on Windows.",
        "Frozen protocol verified. No forecasting or tuning. Fixed windows, continuous monthly holdings through 2025.",
    ]
    for title, w in zip(LABELS, r["windows"], strict=True):
        b = w["metrics"]["Basket"]
        lines.append(
            f"{title} · return {b['return_pct']:.4f}%, worst fall {b['max_drawdown_pct']:.4f}%, "
            f"recovered {b['recovery']}, smaller fall than {w['smaller']}/10 industries."
        )
    lines.append(
        "34 monthly exceptions remain. Review Windows diagnostics before Git publication and milestone 3.2."
    )
    db.write(LOG, old.rstrip() + "\n\n" + "\n".join(lines) + "\n")


def main():
    r = dict(
        milestone="3.1",
        status="FAIL",
        stage="environment",
        platform=sys.platform,
        utc=datetime.now(timezone.utc).isoformat(),
        python=sys.version.split()[0],
    )
    files = {}
    try:
        r["git"] = git_readiness.inspect()
        r["versions"] = {p: version(p) for p in ["numpy", "pandas", "duckdb"]}
        import final_eval

        r["versions"]["xgboost"] = final_eval.boost.xgb.__version__
        import stress_checks
        import stress

        r["stage"] = "frozen_protocol"
        final_eval.protocol()
        r["protocol_sha256"] = final_eval.LOCK
        r["code_sha256_lf"] = {
            p: final_eval.digest(ROOT / p)
            for p in ["tools/phase3_1.py", "tests/stress_checks.py", "src/stress.py"]
        }
        r["stage"] = "synthetic"
        stress_checks.verify()
        r["synthetic"] = "PASS"
        stress.run(r)
        r["stage"] = "independent_sql"
        with stress.duckdb.connect(str(db.DB), read_only=True) as con:
            for window in r["windows"]:
                stress_checks.independent(con, window)
        r["verified_episodes"] = 22
        r["stage"] = "historical_reference"
        for w, (ret, dd, hit, n, wins) in zip(
            r["windows"],
            [
                (-35.17515167, -46.57311303, "2010-12-02", 511, 6),
                (-10.93262321, -36.52791237, "2020-08-17", 102, 5),
            ],
            strict=True,
        ):
            b = w["metrics"]["Basket"]
            db.check(
                abs(b["return_pct"] - ret) < 1e-6
                and abs(b["max_drawdown_pct"] - dd) < 1e-6
                and (b["recovery"], b["trough_to_recovery"], w["smaller"], w["ties"])
                == (hit, n, wins, 0),
                "basket_reference",
            )
        r["stage"] = "reports"
        files["memo.html"] = memo(r["windows"])
        db.write(OUT / "index.html", detail(r["windows"]))
        record(r)
        r.update(status="PASS", stage="complete")
    except Exception as exc:
        files.clear()
        r["error"] = str(exc) if isinstance(exc, db.CheckFailed) else type(exc).__name__
        print("Local detail", exc)
    line = f"FINLENS 3.1 / {r['status']} / {r['stage']}"
    files.update(
        {"checks.json": json.dumps(r, indent=2, allow_nan=False), "run.txt": line}
    )
    try:
        for name, content in files.items():
            db.write(OUT / name, content)
        db.LATEST.parent.mkdir(exist_ok=True, parents=True)
        with tempfile.TemporaryDirectory(dir=db.LATEST.parent) as tmp:
            path = Path(tmp) / "RESULTS.zip"
            with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
                for name, content in files.items():
                    z.writestr(name, content)
            with zipfile.ZipFile(path) as z:
                db.check(
                    z.testzip() is None and set(z.namelist()) == set(files),
                    "zip_integrity",
                )
            path.replace(db.LATEST)
    except Exception as exc:
        print("Export failed. Do not share an older ZIP.", type(exc).__name__)
        return 2
    print(line)
    if r["status"] == "PASS":
        print("Open reports/stress_31/memo.html and reports/stress_31/index.html")
    print("Upload reports/latest/RESULTS.zip only.")
    return int(r["status"] != "PASS")


if __name__ == "__main__":
    sys.exit(main())
