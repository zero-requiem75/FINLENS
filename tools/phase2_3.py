"""Run milestone 2.3 with aggregate-only diagnostics and an offline analyst memo."""
from pathlib import Path
from datetime import datetime, timezone
from importlib.metadata import version
import sys, tempfile, json, zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/d) for d in ('tools','tests','src')]
import database as db
import git_readiness
OUT = ROOT/'reports/boost_23'
LOG = ROOT/'docs/FINLENS_Progress.md'


def reference(s):
    # Linux replay fixtures only. They never enter fitting or candidate selection.
    expected = {'pooled':4.8978162472, 'every_fifth':4.8676993843, 'calm':4.2871486492,
                'turbulent':6.2491140346, 2015:4.923545931, 2016:4.671911514,
                2017:4.187865773, 2018:5.574497431, 2019:5.135851487}
    for label, value in expected.items():
        row = s['annual'][label] if isinstance(label,int) else s[label]
        db.check(abs(row['mae_pp']['xgboost']-value)<1e-4, 'check_platform_'+str(label))
    db.check([v['tuning_n'] for v in s['annual'].values()]==[0,247,499,750,1001],
             'selection_counts')
    db.check([v['selected'] for v in s['annual'].values()]==['d2_n60']*2+['d2_n120']*3,
             'choice_sequence')
    db.check(s['tuning_only']['preferred']=='d2_n120','preferred_candidate')


def chart(s):
    colors = ['#617589','#007564','#b04922']
    models = ['baseline','linear','xgboost']
    elements = ['<svg xmlns="http://www.w3.org/2000/svg" width="760" height="310" viewBox="0 0 760 310" role="img" aria-labelledby="title desc">',
                '<title id="title">Five-session volatility forecast errors by year</title>',
                '<desc id="desc">XGBoost led in 2015, linear regression in 2016 to 2018, and the baseline in 2019. Lower is better.</desc>',
                '<rect width="760" height="310" fill="#f4f8fa" rx="12"/>',
                '<g font-family="DejaVu Sans, sans-serif" font-size="14" fill="#17324b">']
    for j, label in enumerate(['Baseline','Linear regression','XGBoost']):
        x = 22+238*j
        v = s['pooled']['mae_pp'][models[j]]
        elements.append(f'<rect x="{x}" y="17" width="14" height="14" fill="{colors[j]}"/><text x="{x+21}" y="29" font-weight="bold">{label} · {v:.2f} pp</text>')
    for tick in range(8):
        x = 78+86*tick
        elements.append(f'<path d="M{x} 48V274" stroke="#d4dfe6"/><text x="{x}" y="296" text-anchor="middle">{tick}</text>')
    for i,(year,row) in enumerate(s['annual'].items()):
        y = 53+i*45
        elements.append(f'<text x="18" y="{y+22}" font-weight="bold">{year}</text>')
        for j,key in enumerate(models):
            v = row['mae_pp'][key]
            width = v*86
            top = y+j*13
            elements.append(f'<rect x="78" y="{top}" width="{width:.2f}" height="9" fill="{colors[j]}"/><text x="{85+width:.2f}" y="{top+9}" font-size="12">{v:.2f}</text>')
    return '\n'.join(elements+['</g></svg>'])


def memo(r):
    s = r['comparison']
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<title>FINLENS | Validation comparison</title>
<style>body{{max-width:760px;margin:3% auto;font:16px/1.38 system-ui;color:#17324b}}
header,footer{{border-top:3px solid #087360;padding-top:9px;color:#146658;font-size:13px}}
h1{{font-size:28px;margin:12px 0}}h2{{font-size:18px;margin-bottom:4px}}p{{margin:5px 0 12px}}
svg{{width:100%;height:auto}}small{{color:#51647a}}
@page{{size:A4;margin:14mm}}@media print{{body{{margin:0;font-size:14px}}}}</style>
<header>FINLENS &nbsp; / &nbsp; MILESTONE 2.3 &nbsp; / &nbsp; 2015–2019 VALIDATION &nbsp; / &nbsp; {r['utc'][:10]} UTC</header>
<h1>Did boosting improve the five-session risk forecast?</h1>
<p>Linear regression had the lowest average error. Across 1,253 dates, XGBoost missed by
{s['pooled']['xgb_minus_linear_pp']:.2f} percentage points more than regression and
{s['pooled']['mae_pp']['baseline']-s['pooled']['mae_pp']['xgboost']:.2f} less than the baseline.</p>
<small>Mean absolute error in annualised percentage points. The legend shows pooled errors. Shorter bars are better.</small>
{chart(s)}
<h2>Where did the ranking change?</h2>
<p>XGBoost led in 2015. Linear regression led in 2016–2018 and the baseline in 2019.
Across 390 turbulent dates, XGBoost narrowly edged regression by 0.027 points.
Across 863 calm dates, regression led by 0.506 points. These subgroup results are descriptive.</p>
<h2>How sensitive was the result to overlapping outcomes?</h2>
<p>On 251 non-overlapping forecasts, regression still led at 4.51 points, followed by
XGBoost at 4.87 and the baseline at 4.93. One starting offset cannot establish significance.</p>
<h2>How were the trees selected?</h2>
<p>All models used the same forecast dates. XGBoost began with 60 depth-two trees.
Later January selections used only completed earlier validation outcomes. Training and
validation errors differed most for the selected model in 2018, when validation error was
0.78 points higher. Market conditions also changed, so the gap alone cannot diagnose overfitting.</p>
<footer>Kenneth R. French Data Library · October 2026 vintage · Monthly equal allocations across ten industries.
The 34 monthly discrepancies remain open. No forecast evaluation on 2020–2025.</footer></html>"""


def record(r):
    header = '## Milestone 2.3 | XGBoost validation'
    old = LOG.read_text(encoding='utf-8') if LOG.exists() else '# FINLENS progress'
    if header in old:
        return
    p = r['comparison']['pooled']['mae_pp']
    db.write(LOG, old.rstrip()+f"""

{header}

30 December 2026. Windows 2.2 results accepted. GitHub 07a522a includes the verified 2.2 files.
{r['utc'][:10]} UTC · {r['platform']} · XGBoost {r['xgboost']}. Four CPU configurations,
20 fits and 1,253 paired forecasts. Earlier completed validation labels only for selection.
MAE in annualised points. Baseline {p['baseline']:.6f}, linear {p['linear']:.6f},
XGBoost {p['xgboost']:.6f}. Linear led overall and every fifth date. Boosting narrowly
led turbulent dates. The depth-two 120-tree candidate is provisional for the next protocol review.
No claim of significance. Holdout remains closed for forecast scoring. Monthly exceptions unchanged.
Review reports/boost_23 and Windows diagnostics before freezing settings. No push by this runner.
""")


def main():
    r = dict(milestone='2.3', status='FAIL', stage='imports', platform=sys.platform,
             python=sys.version.split()[0], utc=datetime.now(timezone.utc).isoformat())
    files = {}
    try:
        r['git'] = git_readiness.inspect()
        r['versions'] = {name:version(name) for name in
                         ('scikit-learn','scipy','numpy','pandas','duckdb','joblib','threadpoolctl')}
        import boost, baseline_checks, linear_checks, boost_checks, phase2_2
        r['stage'] = 'synthetic_checks'
        baseline_checks.verify()
        linear_checks.verify()
        boost_checks.verify()
        r['synthetic'] = 'PASS'
        r['code_sha256'] = {p: db.sha(ROOT/p) for p in (
            'uv.lock','pyproject.toml','src/baseline.py','src/performance.py','src/database.py',
            'src/linear.py','src/boost.py','sql/baseline_21.sql','tests/baseline_checks.py',
            'tests/linear_checks.py','tests/boost_checks.py','tools/phase2_2.py',
            'tools/phase2_3.py','tools/git_readiness.py')}
        boost.run(r)
        r['stage'] = 'reference_comparison'
        phase2_2.reference(r['linear_reference'])
        reference(r['comparison'])
        r['stage'] = 'memo_and_log'
        files['memo.html'] = memo(r)
        record(r)
        r.update(status='PASS', stage='complete')
    except Exception as exc:
        files.clear()
        r['error'] = str(exc) if isinstance(exc, db.CheckFailed) else type(exc).__name__
        print('Local detail', exc)
    line = f"FINLENS 2.3 / {r['status']} / {r['stage']}"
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
        p = r['comparison']['pooled']['mae_pp']
        print('MAE | '+' | '.join(f'{k} {v:.4f} pp' for k,v in p.items()))
    print('Upload reports/latest/RESULTS.zip only.')
    return int(r['status']!='PASS')


if __name__ == '__main__':
    sys.exit(main())
