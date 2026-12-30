"""Run milestone 2.4 with aggregate-only diagnostics and an offline analyst memo."""
from pathlib import Path
from datetime import datetime, timezone
from importlib.metadata import version
import sys, tempfile, json, zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/d) for d in ('tools','tests','src')]
import database as db
import git_readiness
OUT = ROOT/'reports/final_24'
LOG = ROOT/'docs/FINLENS_Progress.md'


def private_table(df):
    """Round-trip a local, excluded table for subsequent error analysis."""
    import duckdb
    OUT.mkdir(parents=True, exist_ok=True)
    data = df[['outcome_start','outcome_end','baseline','risk21','risk63','calm',
               'target','linear','xgboost']].rename_axis('origin').reset_index()
    with tempfile.TemporaryDirectory(dir=OUT) as folder:
        f = Path(folder)/'predictions.parquet'
        with duckdb.connect() as con:
            con.register('expected',data)
            con.sql('select * from expected order by origin').write_parquet(str(f))
            con.read_parquet(str(f)).create_view('saved')
            db.check(con.sql('''select count(*) from ((select * from expected except all select * from saved)
                       union all (select * from saved except all select * from expected))''').fetchone()[0]==0,
                     'prediction_roundtrip')
        f.replace(OUT/f.name)


def chart(r):
    from math import ceil
    colors = ['#5a718d','#007564','#ad4820']
    keys = ['baseline','linear','xgboost']
    peak = max(v for a in r['annual'].values() for v in a['mae_pp'].values())
    step = ceil(peak/5)
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="800" height="360" viewBox="0 0 800 360" role="img" aria-labelledby="title">',
           '<title id="title">2020–2025 annual mean absolute errors in percentage points. Lower is better.</title>',
           '<rect width="800" height="360" rx="12" fill="#f2f7f9"/>',
           '<g font-family="DejaVu Sans, sans-serif" fill="#14304a" font-size="14">']
    for j,label in enumerate(['Baseline','Linear regression','XGBoost']):
        x = [24,260,565][j]
        val = r['scores']['pooled']['mae_pp'][keys[j]]
        out.append(f'<rect x="{x}" y="14" width="14" height="14" fill="{colors[j]}"/><text x="{x+21}" y="26" font-weight="bold">{label} · {val:.2f} pp</text>')
    for j in range(6):
        x = 83+122*j
        out.append(f'<path d="M{x} 43V319" stroke="#d4dfe6"/><text x="{x}" y="343" text-anchor="middle">{step*j}</text>')
    for i,(year,item) in enumerate(r['annual'].items()):
        y = 48+i*46
        out.append(f'<text x="19" y="{y+22}" font-weight="bold">{year}</text>')
        for j,key in enumerate(keys):
            val = item['mae_pp'][key]
            w = 122*val/step
            top = y+j*13
            out.append(f'<rect x="83" y="{top}" width="{w:.2f}" height="9" fill="{colors[j]}"/><text x="{90+w:.2f}" y="{top+9}" font-size="12">{val:.2f}</text>')
    return '\n'.join(out+['</g></svg>'])


def memo(r):
    scores = r['scores']
    pooled = scores['pooled']['mae_pp']
    reduction = 100*(1-pooled['linear']/pooled['baseline'])
    ci = r['intervals']['21']
    effect = ci['linear_minus_baseline']
    gap = ci['xgboost_minus_linear']
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<title>FINLENS | Final forecast evaluation</title>
<style>body{{max-width:800px;margin:3% auto;font:16px/1.38 system-ui;color:#17324b}}
header,footer{{border-top:3px solid #087360;padding-top:9px;color:#146658;font-size:13px}}
h1{{font-size:27px;margin:12px 0}}h2{{font-size:18px;margin-bottom:4px}}p{{margin:6px 0 12px}}
svg{{width:100%;height:auto}}small{{color:#51647a}}
@page{{size:A4;margin:14mm}}@media print{{body{{margin:0;font-size:14px}}}}</style>
<header>FINLENS &nbsp; / &nbsp; 2.4 &nbsp; / &nbsp; FINAL EVALUATION 2020–2025 &nbsp; / &nbsp; {r['utc'][:10]} UTC</header>
<h1>Did trained models improve five-session risk forecasts?</h1>
<p>Both reduced average error across 1,503 forecast dates. Linear regression improved on
the baseline by <b>{reduction:.2f}%</b>, or {-effect['delta_pp']:.2f} percentage points
(approximate 95% interval for the reduction, {-effect['high_pp']:.2f} to {-effect['low_pp']:.2f}).</p>
<small>Mean absolute error in annualised percentage points. Legend values pool all dates. Shorter bars are better.</small>
{chart(r)}
<h2>Why keep linear regression as the reference model?</h2>
<p>Regression led validation and had a small pooled test advantage. XGBoost led in four years
and on every fifth date. The 95% interval for XGBoost error minus linear error spans zero
({gap['low_pp']:.2f} to {gap['high_pp']:.2f} points). These data cannot reliably separate the two.</p>
<h2>Where did the simple baseline win?</h2>
<p>Across the 62 forecast dates in February–April 2020, the baseline missed by 21.66 points,
regression by 23.06 and XGBoost by 25.80. Regression underestimated risk by 8.75 points
on average in this window. Full-year results hide these short-lived failures.</p>
<footer>Source · Kenneth R. French Data Library, October 2026 vintage. Monthly equal allocations.
Annual refits use completed past outcomes only. Paired circular bootstrap with 5,000 draws of
21-session blocks. Intervals condition on fitted forecasts. The test years had been explored
descriptively. Historical revisions and 34 monthly reconciliation exceptions remain limitations.</footer></html>"""


def reference(r):
    # Replay checks recorded after scoring. Never passed to a predictor.
    expected = {'2020':(253,12.151807,10.940653,11.550115),'2021':(252,6.319646,5.189320,5.026609),
                '2022':(251,7.947092,6.435377,6.069914),'2023':(250,4.730398,3.809555,3.749495),
                '2024':(252,4.988011,4.208703,4.017534),'2025':(245,6.630681,5.950816,6.236791),
                'pooled':(1503,7.136243,6.095745,6.114597),'calm':(698,5.034837,4.146772,4.020450),
                'turbulent':(805,8.958332,7.785663,7.930391),'every_fifth':(301,7.433532,6.134416,6.089769),
                'feb_apr_2020':(62,21.663779,23.057209,25.801001),
                'years_2021_25':(1250,6.121093,5.115136,5.014448)}
    for key,(count,*scores) in expected.items():
        row = r['annual'][key] if key in r['annual'] else r['scores'][key]
        db.check(row['n']==count and all(abs(row['mae_pp'][name]-v)<1e-4 for name,v in
                 zip(('baseline','linear','xgboost'),scores,strict=True)), 'review_'+key)
    for key,lo,hi in [('linear_minus_baseline',-1.388365,-.671643),
                      ('xgboost_minus_baseline',-1.476103,-.547228),
                      ('xgboost_minus_linear',-.187556,.294513)]:
        ci = r['intervals']['21'][key]
        db.check(abs(ci['low_pp']-lo)<1e-4 and abs(ci['high_pp']-hi)<1e-4,'interval_'+key)


def record(r):
    header = '## Milestone 2.4 | Final forecast evaluation'
    old = LOG.read_text(encoding='utf-8') if LOG.exists() else '# FINLENS progress'
    if header in old:
        return
    p = r['scores']['pooled']['mae_pp']
    db.write(LOG,old.rstrip()+f"""

{header}

30 December 2026. Windows 2.3 accepted and GitHub a2b9220 verified.
Internal protocol {r['protocol_sha256']} fixed before predictive scoring. No external preregistration.
{r['utc'][:10]} UTC · {r['platform']}. Six annual expanding refits, five labels purged each January.
1,503 forecasts across 2020–2025. MAE in percentage points. Baseline {p['baseline']:.6f},
linear {p['linear']:.6f}, fixed depth-2 120-tree XGBoost {p['xgboost']:.6f}.
Linear led validation and pooled test. The 21-session paired interval for XGBoost minus
linear crosses zero. Baseline led Feb–Apr 2020. Prior descriptive exploration, single-vintage
revisions and 34 monthly exceptions remain limitations. The test is now scored. Do not use
these outcomes for tuning or claim fresh independent results on replay. Review Windows ZIP,
then explain forecast errors in 2.5. Private table under reports/final_24. No Git push by runner.
""")


def main():
    r = dict(milestone='2.4',status='FAIL',stage='imports',platform=sys.platform,
             python=sys.version.split()[0],utc=datetime.now(timezone.utc).isoformat())
    files = {}
    try:
        r['git'] = git_readiness.inspect()
        r['versions'] = {name:version(name) for name in
                         ('scikit-learn','scipy','numpy','pandas','duckdb','joblib','threadpoolctl')}
        import final_eval, final_checks, baseline_checks, linear_checks, boost_checks
        r['xgboost'] = final_eval.boost.xgb.__version__
        r['stage'] = 'protocol_check'
        p = final_eval.protocol()
        r['code_sha256_lf'] = {name:final_eval.digest(ROOT/name) for name in
            [*p['sha256_lf'],'src/final_eval.py','tests/final_checks.py','tools/phase2_4.py']}
        r['stage'] = 'synthetic_checks'
        for suite in [baseline_checks,linear_checks,boost_checks,final_checks]:
            suite.verify()
        r['synthetic'] = 'PASS'
        full = final_eval.run(r)
        r['stage'] = 'reference_comparison'
        reference(r)
        r['stage'] = 'private_predictions'
        private_table(full)
        r['private_roundtrip'] = 'PASS'
        r['stage'] = 'memo_and_log'
        files['memo.html'] = memo(r)
        record(r)
        r.update(status='PASS',stage='complete')
    except Exception as exc:
        files.clear()
        r['error'] = str(exc) if isinstance(exc, db.CheckFailed) else type(exc).__name__
        print('Local detail', exc)
    line = f"FINLENS 2.4 / {r['status']} / {r['stage']}"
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
        p = r['scores']['pooled']['mae_pp']
        print('MAE | '+' | '.join(f'{k} {v:.4f} pp' for k,v in p.items()))
    print('Upload reports/latest/RESULTS.zip only.')
    return int(r['status']!='PASS')


if __name__ == '__main__':
    sys.exit(main())
