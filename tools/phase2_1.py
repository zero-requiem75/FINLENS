"""FINLENS 2.1. Run from the existing project using uv run --locked python -I."""
from pathlib import Path
from datetime import datetime, timezone
import sys, tempfile, json, zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/d) for d in ('tools','tests','src')]
import database as db
import git_readiness
OUT = ROOT/'reports/baseline_21'
LOG = ROOT/'docs/FINLENS_Progress.md'


def memo(r):
    s = r['scores']
    years = s['annual']
    bars = ''
    for y, v in years.items():
        bars += f"""<div><b>{y}</b><span><i style="width:{v['mae_pp']*100/8:.3f}%"></i></span>
        <strong>{v['mae_pp']:.2f}</strong><small>{v['n']} forecasts</small></div>"""
    worst = max(years, key=lambda y: years[y]['mae_pp'])
    best = min(years, key=lambda y: years[y]['mae_pp'])
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<title>FINLENS | Five-session baseline</title>
<style>
body{{font:16px/1.45 system-ui;color:#162e46;max-width:720px;margin:4% auto;padding:0 4%}}
header,footer{{font-size:13px;color:#12695f;border-top:3px solid;padding-top:10px}}
h1{{font-size:30px;line-height:1.12}}h2{{font-size:18px;margin-bottom:6px}}
section{{background:#edf5f4;padding:14px}}section b{{font-size:25px;color:#116b61}}
div{{display:grid;grid-template-columns:46px 1fr 54px 100px;gap:8px;align-items:center;margin:9px 0}}
span,i{{display:block;height:16px;background:#e4ebef}}i{{background:#137c73}}small{{color:#54677a}}
@page{{size:A4;margin:16mm}}@media print{{body{{margin:0;padding:0;font-size:14px;print-color-adjust:exact}}}}
</style><header>FINLENS &nbsp; / &nbsp; 2.1 &nbsp; / &nbsp; VALIDATION 2015–2019 &nbsp; / &nbsp; {r['utc'][:10]} UTC</header>
<h1>How well did the last five sessions predict risk over the next five?</h1>
<section><b>{s['pooled']['mae_pp']:.2f} percentage points</b><br>
Mean absolute error across {s['pooled']['n']:,} forecasts of annualised basket volatility.</section>
<h2>Average absolute error by forecast year</h2>
<small>Bars start at zero and span 8 percentage points. Lower is better.</small>{bars}
<p>Error was lowest in {best} and highest in {worst}. The pooled result weights each forecast equally.</p>
<h2>When was the estimate less reliable?</h2>
<p>In turbulent conditions the average miss was {s['turbulent']['mae_pp']:.2f} points
({s['turbulent']['n']} forecasts), versus {s['calm']['mae_pp']:.2f} in calm conditions
({s['calm']['n']}). Turbulent means trailing 21-session volatility exceeded the median
from that year's eligible training history.</p>
<h2>How much does overlap matter?</h2>
<p>Adjacent outcomes share four returns. Taking every fifth forecast from the first left
{s['every_fifth']['n']} non-overlapping outcomes with an average miss of
{s['every_fifth']['mae_pp']:.2f} points. One starting offset cannot establish statistical significance.</p>
<footer>Kenneth R. French Data Library · 10 Industry Portfolios · October 2026 vintage.
Equal allocations reset monthly. Sample standard deviation × √252 × 100.
Five-session outcomes are noisy. No prediction of direction or 2020–2025 score.
The 34 daily versus monthly discrepancies remain unresolved.</footer></html>"""


def record(r):
    old = LOG.read_text(encoding='utf-8')
    header = '## Milestone 2.1 | Five-session validation baseline'
    if header in old:
        return
    s = r['scores']
    db.write(LOG, old.rstrip()+f"""

{header}

{r['utc'][:10]} UTC · {r['platform']}. Phase 1 closed on Windows on 30 December 2026.
Verified the frozen inputs and SQL checks. Continuous monthly basket, 63-session
eligibility, training-only regime medians and five purged labels per year.
Validation 2015–2019 with {s['pooled']['n']} forecasts produced MAE
{s['pooled']['mae_pp']:.6f} pp. Every fifth forecast gave {s['every_fifth']['mae_pp']:.6f} pp.
Calm {s['calm']['mae_pp']:.6f} pp and turbulent {s['turbulent']['mae_pp']:.6f} pp.
See reports/baseline_21 for annual results and diagnostics. Git inventory
{r['git']['repository']}. No remote action. The 34 monthly exceptions remain open.
2020–2025 was seen descriptively and remains excluded from validation.
Next review the diagnostic ZIP before proceeding to linear regression. No model trained.
""")


def main():
    r = dict(milestone='2.1', status='FAIL', stage='git_inventory', platform=sys.platform,
             python=sys.version.split()[0], utc=datetime.now(timezone.utc).isoformat())
    files = {}
    try:
        r['git'] = git_readiness.inspect()
        print('Git inventory', r['git'])
        r['stage'] = 'imports'
        import baseline, baseline_checks
        r['stage'] = 'synthetic_checks'
        baseline_checks.verify()
        r['synthetic'] = 'PASS'
        r['code_sha256'] = {p: db.sha(ROOT/p) for p in (
            'uv.lock','src/baseline.py','src/performance.py','src/database.py',
            'sql/baseline_21.sql','tests/baseline_checks.py','tools/phase2_1.py','tools/git_readiness.py')}
        baseline.run(r)
        r['stage'] = 'reference_comparison'
        scores = r['scores']
        for key, n, mae in [('pooled',1253,5.087678213), ('every_fifth',251,4.927154875),
                            ('calm',863,4.327153865), ('turbulent',390,6.770582092)]:
            db.check(scores[key]['n']==n and abs(scores[key]['mae_pp']-mae)<1e-6, key)
        r['stage'] = 'memo_and_log'
        files['memo.html'] = memo(r)
        record(r)
        r.update(status='PASS', stage='complete')
    except Exception as exc:
        files.clear()
        r['error'] = str(exc) if isinstance(exc, db.CheckFailed) else type(exc).__name__
        print('Local detail', exc)
    line = f"FINLENS 2.1 / {r['status']} / {r['stage']}"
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
        print('Validation MAE %.4f pp' % scores['pooled']['mae_pp'])
    print('Upload reports/latest/RESULTS.zip only.')
    return int(r['status']!='PASS')


if __name__ == '__main__':
    sys.exit(main())
