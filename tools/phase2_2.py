"""Run milestone 2.2 with aggregate-only diagnostics and an offline analyst memo."""
from pathlib import Path
from datetime import datetime, timezone
from importlib.metadata import version
import sys, tempfile, json, zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/d) for d in ('tools','tests','src')]
import database as db
import git_readiness
OUT = ROOT/'reports/linear_22'
LOG = ROOT/'docs/FINLENS_Progress.md'


def memo(r):
    s = r['comparison']
    p, sparse = s['pooled'], s['every_fifth']
    bars = ''
    for year, row in s['annual'].items():
        bars += f'<div class="row"><b>{year}</b><div>'
        for key, color in [('baseline_pp','#556581'),('linear_pp','#007967')]:
            v = row[key]
            bars += f'<div class="track"><i style="width:{v*100/8:.4f}%;background:{color}"></i><b>{v:.2f}</b></div>'
        bars += f'</div><small>{row["n"]} forecasts</small></div>'
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<title>FINLENS | Linear regression validation</title>
<style>
body{{font:16px/1.4 system-ui;color:#17324b;max-width:740px;margin:3% auto;padding:0 3%}}
header,footer{{font-size:13px;border-top:3px solid #137969;color:#136758;padding-top:10px}}
h1{{font-size:29px;line-height:1.12}}h2{{font-size:18px;margin-bottom:6px}}
section{{display:flex;justify-content:space-around;background:#ebf5f3;padding:12px}}
section b{{display:block;font-size:25px;color:#086653}}
.row{{display:grid;grid-template-columns:55px 1fr 104px;align-items:center;margin:10px 0}}
.track{{display:flex;gap:8px;align-items:center;font-size:13px;height:18px}}i{{height:11px}}
small{{color:#53657b}}@page{{size:A4;margin:14mm}}
@media print{{body{{margin:0;padding:0;font-size:14px;print-color-adjust:exact}}}}
</style><header>FINLENS &nbsp; / &nbsp; 2.2 &nbsp; / &nbsp; VALIDATION 2015–2019 &nbsp; / &nbsp; {r['utc'][:10]} UTC</header>
<h1>Did longer volatility histories improve the five-session forecast?</h1>
<section><div>Baseline MAE<b>{p['baseline_pp']:.2f} pp</b></div>
<div>Regression MAE<b>{p['linear_pp']:.2f} pp</b></div>
<div>Relative error reduction<b>{p['reduction_pct']:.2f}%</b></div></section>
<h2>Mean absolute error by forecast year</h2>
<small>Upper bar · Five-session baseline &nbsp; | &nbsp; Lower bar · Linear regression<br>
Common scale from 0 to 8 percentage points of annualised volatility. Shorter is better.</small>
{bars}
<p>Regression reduced average error by {p['reduction_pp']:.2f} percentage points across
{p['n']:,} matched dates. It won four years. In 2019 the baseline won by
{-s['annual'][2019]['reduction_pp']:.2f} points.</p>
<h2>What happened when risk was high?</h2>
<p>In turbulent conditions, average error fell from {s['turbulent']['baseline_pp']:.2f} to
{s['turbulent']['linear_pp']:.2f} points. In calm conditions it fell from
{s['calm']['baseline_pp']:.2f} to {s['calm']['linear_pp']:.2f}. Each January the median
21-session risk in eligible training history set the threshold.</p>
<h2>Does the result depend on overlapping outcomes?</h2>
<p>Every fifth forecast gave {sparse['n']} disjoint outcomes. Regression averaged
{sparse['linear_pp']:.2f} points versus {sparse['baseline_pp']:.2f} for the baseline.
One offset cannot establish statistical significance. No 2020–2025 forecasts were scored.</p>
<footer>Kenneth R. French Data Library · October 2026 vintage · Monthly equal allocations across ten industries.
Annual refits use only completed labels and trailing 5-, 21- and 63-session sample volatility.
The 34 monthly reconciliation exceptions remain open.</footer></html>"""


def reference(s):
    # Regression fixtures measured after the fixed experiment. No fit uses them.
    expected = {'pooled':(1253,5.087678213,4.557403630), 'every_fifth':(251,4.927154875,4.512365165),
                'calm':(863,4.327153865,3.780864279),'turbulent':(390,6.770582092,6.275745835),
                2015:(252,6.186489304,5.177758839),2016:(252,4.778224023,4.447825635),
                2017:(251,3.323051528,2.841353901),2018:(251,6.333112208,5.372385851),
                2019:(247,4.809943095,4.951946490)}
    for key,(n,base,linear) in expected.items():
        row = s['annual'][key] if isinstance(key,int) else s[key]
        db.check(row['n']==n and abs(row['baseline_pp']-base)<1e-6 and
                 abs(row['linear_pp']-linear)<1e-6, 'reference_'+str(key))


def record(r):
    header = '## Milestone 2.2 | Multiple linear regression'
    log = LOG.read_text(encoding='utf-8') if LOG.exists() else '# FINLENS progress'
    if header in log:
        return
    p = r['comparison']['pooled']
    db.write(LOG, log.rstrip()+f"""

{header}

30 December 2026. Windows 2.1 accepted. Public GitHub repository established
with Phase 1 and baseline commits, then documentation and the validation chart.
{r['utc'][:10]} UTC · {r['platform']} · scikit-learn {r['versions']['scikit-learn']}.
Five OLS fits with intercept, expanding annual validation 2015–2019.
Trailing 5, 21 and 63 sessions, five purged origins at each refit.
Matched {p['n']} forecasts. Baseline MAE {p['baseline_pp']:.6f} pp and OLS
{p['linear_pp']:.6f} pp. Relative reduction {p['reduction_pct']:.4f}%.
Baseline won 2019. Every fifth date reduced MAE from 4.9272 to 4.5124 pp.
No significance claim. Descriptive 2020–2025 data excluded from fitting and scoring.
34 monthly discrepancies unresolved. Review local results before XGBoost validation.
See reports/linear_22. Keep the final evaluation closed until settings are frozen.
""")


def main():
    r = dict(milestone='2.2', status='FAIL', stage='imports', platform=sys.platform,
             python=sys.version.split()[0], utc=datetime.now(timezone.utc).isoformat())
    files = {}
    try:
        r['git'] = git_readiness.inspect()
        r['versions'] = {name:version(name) for name in
                         ('scikit-learn','scipy','numpy','pandas','duckdb','joblib','threadpoolctl')}
        import linear, baseline_checks, linear_checks
        r['stage'] = 'synthetic_checks'
        baseline_checks.verify()
        linear_checks.verify()
        r['synthetic'] = 'PASS'
        r['code_sha256'] = {p: db.sha(ROOT/p) for p in (
            'uv.lock','pyproject.toml','src/baseline.py','src/performance.py','src/database.py',
            'src/linear.py','sql/baseline_21.sql','tests/baseline_checks.py','tests/linear_checks.py',
            'tools/phase2_2.py','tools/git_readiness.py')}
        linear.run(r)
        r['stage'] = 'reference_comparison'
        reference(r['comparison'])
        r['stage'] = 'memo_and_log'
        files['memo.html'] = memo(r)
        record(r)
        r.update(status='PASS', stage='complete')
    except Exception as exc:
        files.clear()
        r['error'] = str(exc) if isinstance(exc, db.CheckFailed) else type(exc).__name__
        print('Local detail', exc)
    line = f"FINLENS 2.2 / {r['status']} / {r['stage']}"
    files.update({'checks.json':json.dumps(r, indent=2, allow_nan=False), 'run.txt':line})
    try:
        for name, content in files.items():
            db.write(OUT/name, content)
        db.LATEST.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=db.LATEST.parent) as tmp:
            path = Path(tmp)/'RESULTS.zip'
            with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
                for name, content in files.items():
                    z.writestr(name, content)
            with zipfile.ZipFile(path) as z:
                db.check(z.testzip() is None, 'zip_integrity')
            path.replace(db.LATEST)
    except Exception as exc:
        print('Report write failed. Do not send an older ZIP.', type(exc).__name__)
        return 2
    print(line)
    if r['status']=='PASS':
        p = r['comparison']['pooled']
        print(f"MAE | baseline {p['baseline_pp']:.4f} pp | linear {p['linear_pp']:.4f} pp")
    print('Upload reports/latest/RESULTS.zip only.')
    return int(r['status']!='PASS')


if __name__ == '__main__':
    sys.exit(main())
