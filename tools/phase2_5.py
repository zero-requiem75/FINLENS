"""Run milestone 2.5 with aggregate-only diagnostics and an offline analyst memo."""
from pathlib import Path
from datetime import datetime, timezone
from importlib.metadata import version
import sys, tempfile, json, zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/d) for d in ('tools','tests','src')]
import database as db
import git_readiness
OUT = ROOT/'reports/explain_25'
LOG = ROOT/'docs/FINLENS_Progress.md'


def chart(r):
    data = r['groups']['pooled']['models']
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="760" height="255" viewBox="0 0 760 255" role="img" aria-labelledby="title">',
           '<title id="title">Mean absolute contribution in annualised percentage points. The 21-session input leads in both models.</title>',
           '<rect width="760" height="255" fill="#eff5f7" rx="12"/>',
           '<g font-family="DejaVu Sans, sans-serif" font-size="15" fill="#17324b">',
           '<text x="20" y="30" font-weight="bold">Mean absolute contribution · 1,503 forecasts</text>',
           '<text x="20" y="53" font-size="13">Annualised percentage points</text>']
    for j,(key,label,col) in enumerate([('linear','Linear · centred','#007669'),('xgboost','XGBoost · TreeSHAP','#ab4927')]):
        x=144+j*310
        out.append(f'<text x="{x}" y="87" fill="{col}" font-weight="bold">{label}</text>')
        for i,v in enumerate(data[key]['mean_abs_pp']):
            y=105+46*i
            if j==0:
                out.append(f'<text x="20" y="{y+16}">{[5,21,63][i]} sessions</text>')
            out.append(f'<rect x="{x}" y="{y}" width="{v*80:.3f}" height="20" rx="3" fill="{col}"/><text x="{x+v*80+8:.3f}" y="{y+16}">{v:.2f}</text>')
    return '\n'.join(out+['</g></svg>'])


def memo(r):
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<title>FINLENS | Explaining the five-session forecast</title>
<style>body{{max-width:760px;margin:3% auto;color:#163148;font:16px/1.45 system-ui}}
header,footer{{border-top:3px solid #087360;padding-top:9px;color:#146658;font-size:13px}}
h1{{font-size:27px;margin:12px 0}}h2{{font-size:18px;margin-bottom:4px}}p{{margin:6px 0 12px}}
svg{{width:100%;height:auto}}table{{width:100%;border-collapse:collapse}}td,th{{text-align:right;padding:6px;border-bottom:1px solid #cfdee3}}
td:first-child,th:first-child{{text-align:left}}@page{{size:A4;margin:15mm}}@media print{{body{{margin:0;font-size:14px}}}}</style>
<header>FINLENS &nbsp; / &nbsp; 2.5 &nbsp; / &nbsp; FORECAST EXPLANATIONS &nbsp; / &nbsp; {r['utc'][:10]} UTC</header>
<h1>Which input moved each risk forecast most?</h1>
<p>The 21-session estimate had the largest average absolute contribution in both trained models.
On individual dates, other inputs could lead. The bars measure movement from the model's
reference value, not accuracy gained.</p>
{chart(r)}
<h2>How large were the misses?</h2>
<table><tr><th>Absolute error (pp)</th><th>Mean</th><th>95th percentile</th><th>Maximum</th></tr>
<tr><td>Baseline</td><td>7.14</td><td>20.98</td><td>73.26</td></tr>
<tr><td>Linear regression</td><td>6.10</td><td>17.56</td><td>93.95</td></tr>
<tr><td>XGBoost</td><td>6.11</td><td>19.49</td><td>99.85</td></tr></table>
<p>Regression had the lowest average error, but its largest miss exceeded the baseline's maximum.
The two trained models were too close to separate reliably in the paired comparison.</p>
<h2>Why did the February–April 2020 averages look so different?</h2>
<p>Each fitted model underestimated volatility on 29 of 62 dates. Those errors outweighed the
overestimates, leaving mean signed errors of −8.75 points for regression and −6.49 for XGBoost.
The baseline had the lowest mean absolute error over this window. Inspect the 11 March forecast in the local explorer.</p>
<footer>Source · Kenneth R. French Data Library, October 2026 vintage. Six annual fits per model.
All 3,006 decompositions matched the frozen predictions within 0.0001 pp. Overlapping windows share information.
Attributions describe predictions, without establishing causes of market moves. The 34 monthly exceptions remain open.</footer></html>"""


def reference(r):
    for key,expected in [('linear',[2.520000,2.734600,.578682,17.559970,93.952966]),
                         ('xgboost',[1.841152,2.850069,1.251002,19.494609,99.853791]),
                         ('baseline',[20.978163,73.264761])]:
        row=r['groups']['pooled']['models'][key]
        values=row.get('mean_abs_pp',[])+[row['p95'],row['worst']]
        db.check(all(abs(a-b)<1e-4 for a,b in zip(values,expected,strict=True)),'review_'+key)
    db.check(r['reconstructed']==3006,'count')


def record(r):
    old=LOG.read_text(encoding='utf-8') if LOG.exists() else '# FINLENS progress'
    header='## Milestone 2.5 | Forecast explanations and error analysis'
    if header in old:
        return
    db.write(LOG,old.rstrip()+f"""

{header}

30 December 2026. Windows 2.4 accepted. GitHub 7e677b1 matched the final evaluation package.
{r['utc'][:10]} UTC · {r['platform']}. Replayed all 1,503 saved test dates with frozen annual fits.
Centred linear effects and native TreeSHAP passed {r['reconstructed']} local checks.
Mean absolute 21-session effects led each model at 2.735 and 2.850 pp respectively.
Worst trained misses shared the 11 March 2020 origin. Each trained model underestimated
on 29 of 62 February–April dates. Descriptive review only. No retuning or causal claims.
See reports/explain_25 for private explorer, memo and diagnostics. Review Windows ZIP before
Phase 2 closeout. Keep 34 monthly exceptions and prior descriptive use in the handoff.
""")


def main():
    r=dict(milestone='2.5',status='FAIL',stage='imports',platform=sys.platform,
           python=sys.version.split()[0],utc=datetime.now(timezone.utc).isoformat())
    files={}
    try:
        r['git']=git_readiness.inspect()
        r['versions']={name:version(name) for name in ('scikit-learn','scipy','numpy','pandas','duckdb')}
        import explain, explain_checks, final_checks
        r['versions']['xgboost']=explain.f.boost.xgb.__version__
        r['stage']='protocol'
        p=explain.f.protocol()
        r['code_sha256_lf']={name:explain.f.digest(ROOT/name) for name in
            [*p['sha256_lf'],'src/final_eval.py','src/explain.py','src/explain.html',
             'tests/final_checks.py','tests/explain_checks.py','tools/phase2_5.py']}
        r['stage']='synthetic'
        final_checks.verify()
        explain_checks.verify()
        r['synthetic']='PASS'
        data=explain.run(r)
        r['stage']='reference'
        reference(r)
        r['stage']='private_explorer'
        db.write(OUT/'index.html',explain.explorer(data,r))
        r['stage']='memo_and_log'
        files['memo.html']=memo(r)
        record(r)
        r.update(status='PASS',stage='complete')
    except Exception as exc:
        files.clear()
        r['error'] = str(exc) if isinstance(exc, db.CheckFailed) else type(exc).__name__
        print('Local detail', exc)
    line = f"FINLENS 2.5 / {r['status']} / {r['stage']}"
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
        print('1,503 dates | 3,006 explanations verified')
        print('Open reports/explain_25/index.html locally.')
    print('Upload reports/latest/RESULTS.zip only.')
    return int(r['status']!='PASS')


if __name__=='__main__':
    sys.exit(main())
