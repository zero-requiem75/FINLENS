"""FINLENS 2.6. Compare historical reports to an isolated replay of the locked pipeline."""
from pathlib import Path
from datetime import datetime,timezone
import sys, json, tempfile, zipfile, shutil, math, subprocess, os, hashlib
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'src')]
import database as db
import git_readiness
OUT=ROOT/'reports/phase2'
LOG=ROOT/'docs/FINLENS_Progress.md'
GROUPS={
 'baseline_21':['scores'],
 'linear_22':['comparison'],
 'boost_23':['comparison','linear_reference','grid','fixed'],
 'final_24':['annual','scores','intervals','protocol_sha256','private_roundtrip'],
 'explain_25':['annual','groups','reconstructed','protocol_sha256','max_residual_pp']}
def read(p):
    return json.loads(p.read_text(encoding='utf8'))


def close(a,b):
    if isinstance(a,dict) and isinstance(b,dict):
        return a.keys()==b.keys() and all(close(a[k],b[k]) for k in a)
    if isinstance(a,list) and isinstance(b,list):
        return len(a)==len(b) and all(close(x,y) for x,y in zip(a,b))
    if type(a)==float and type(b)==float:
        return math.isclose(a,b,rel_tol=1e-9,abs_tol=1e-7)
    return type(a)==type(b) and a==b


def step(r,s):
    r['stage']=s
    print('Checking',s,flush=True)


def archive(file,milestone):
    with zipfile.ZipFile(file) as z:
        names=['checks.json','run.txt']+([] if milestone=='1.7' else ['memo.html'])
        db.check(sorted(z.namelist())==sorted(names) and z.testzip() is None,'archive_layout')
        obj=json.loads(z.read('checks.json'))
        db.check(obj['milestone']==milestone and obj['status']=='PASS' and
                 'PASS' in z.read('run.txt').decode(),'inner_status')
        if 'memo.html' in names:
            db.check(b'__LOCAL_EXPLANATIONS__' not in z.read('memo.html') and
                     b'const {rows,annual,groups}' not in z.read('memo.html'),'private_payload')
        return obj


def compare_predictions(original,replay):
    import duckdb
    import pandas as pd
    with duckdb.connect() as con:
        a,b=[con.read_parquet(str(p)).order('origin').df() for p in [original,replay]]
        pd.testing.assert_frame_equal(a,b,check_exact=False,rtol=1e-9,atol=1e-7)
        db.check(len(a)==a.origin.nunique()==1503,'prediction_keys')
        con.register('predictions',a)
        results=con.sql("""SELECT left(origin,4), count(*), avg(abs(target-baseline)),
                          avg(abs(target-linear)), avg(abs(target-xgboost))
                          FROM predictions GROUP BY 1 ORDER BY 1""").fetchall()
        report=read(replay.with_name('checks.json'))
        db.check(len(results)==6,'years')
        for year,n,*values in results:
            row=report['annual'][year]
            db.check(n==row['n'] and all(abs(v-row['mae_pp'][k])<1e-8 for k,v in
                      zip(['baseline','linear','xgboost'],values,strict=True)),'independent_sql')


def run_copy(work,script,args):
    proc=subprocess.run([sys.executable,'-I','tools/'+script+'.py',*args],cwd=work,
                        stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=1200,
                        env={**os.environ,'BROWSER':'none','PYTHONUTF8':'1'})
    if proc.returncode:
        print(proc.stdout.decode('utf8',errors='replace')[-1500:])
        raise db.CheckFailed('child_failed_'+script)


def replay(r):
    step(r,'inputs')
    dates=db.inputs(r)
    import duckdb
    db.verify(duckdb,db.DB,dates,r)
    from audit import NAMES
    pred=Path('reports/final_24/predictions.parquet')
    raw=Path('data/raw')/r['source_run']
    items=[Path('data/processed')/n for n in ['finlens.duckdb','industry_daily.parquet']]
    items += [raw/(name+'_CSV.zip') for name in NAMES.values()]
    items += [Path('reports/cleaning_13/checks.json'),Path('reports/performance_16/metrics.json')]
    items += [Path('reports/eda_15')/(f+'.csv') for f in
              ('annual','summary','correlations','broad_days','flagged_observations')]
    saved=[Path('reports')/name/'checks.json' for name in GROUPS]
    watched=items+saved+[pred]
    before={p:db.sha(ROOT/p) for p in watched}
    with tempfile.TemporaryDirectory(prefix='finlens26_') as folder:
        work=Path(folder)
        for name in ['src','sql','tests','protocols','tools']:
            shutil.copytree(ROOT/name,work/name,ignore=shutil.ignore_patterns('__pycache__','*.pyc','*.zip'))
        for p in items+[Path(t) for t in ['.gitignore','pyproject.toml','uv.lock']]:
            (work/p).parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(ROOT/p,work/p)
        (work/'docs').mkdir()
        (work/'docs/FINLENS_Progress.md').write_text('# Isolated verification')
        latest=work/'reports/latest/RESULTS.zip'
        step(r,'phase_1_rebuild')
        run_copy(work,'phase1',['--check-only'])
        phase1=archive(latest,'1.7')
        db.check(len(phase1['passed'])==19 and phase1['monthly_exceptions']==34 and
                 phase1['matched_portfolio_windows']==22,'phase1_summary')
        r['phase1']=phase1['passed']
        r['monthly_exceptions']=34
        r['matched']=[]
        for i,(group,keys) in enumerate(GROUPS.items(),1):
            step(r,'replay_'+group)
            latest.unlink()
            run_copy(work,'phase2_'+str(i),[])
            new=archive(latest,'2.'+str(i))
            old=read(ROOT/saved[i-1])
            for field in ['milestone','status','synthetic','parquet_sha256','calendar_sha256','checks',*keys]:
                db.check(close(old[field],new[field]),'mismatch_'+group+'_'+field)
            r['matched'].append(group)
            if i==3:
                r['validation']=new['comparison']['pooled']
            if i==4:
                r['protocol_sha256']=new['protocol_sha256']
                r['test']=new['scores']
                r['intervals_21']=new['intervals']['21']
                compare_predictions(ROOT/pred,work/pred)
                r['matched_forecasts']=1503
            if i==5:
                r['versions']=new['versions']
                r['explanations']=new['reconstructed']
                r['residuals']=new['max_residual_pp']
        step(r,'live_files_unchanged')
        db.check(all(db.sha(ROOT/p)==h for p,h in before.items()),'live_file_changed')
        r['unchanged_files']=len(watched)


def main():
    r=dict(milestone='2.6',status='FAIL',stage='inventory',utc=datetime.now(timezone.utc).isoformat(),
           platform=sys.platform,python=sys.version.split()[0])
    try:
        r['git']=git_readiness.inspect()
        r['runner_sha256']=hashlib.sha256(Path(__file__).read_bytes().replace(b'\r\n',b'\n')).hexdigest()
        replay(r)
        step(r,'progress')
        header='## Milestone 2.6 | Phase 2 regression review'
        log=LOG.read_text(encoding='utf8') if LOG.exists() else '# FINLENS progress'
        if header not in log:
            db.write(LOG,log.rstrip()+f"""

{header}

30 December 2026. Windows 2.5 accepted. Public 0860899 includes the verified implementation.
{r['utc'][:10]} UTC · {r['platform']} local replay passed 19 core Phase 1 stages and matched 2.1–2.5.
All 1,503 forecast rows agreed. Checked six yearly MAEs independently in SQL and reconstructed
3,006 explanations. Private inputs and earlier evidence were unchanged. Test MAE in pp was
7.1362 baseline, 6.0957 linear and 6.1146 XGBoost. The trained models remain close.
No retuning. Keep the 34 monthly exceptions and descriptive exploration caveats.
Next review the 2.6 ZIP, then begin Phase 3.1 historical stress replay with follow-up through 2025.
""")
        r.update(stage='complete',status='PASS')
    except Exception as exc:
        print('Local detail',exc)
        r['error']=str(exc) if isinstance(exc,db.CheckFailed) else type(exc).__name__
    line=f"FINLENS 2.6 / {r['status']} / {r['stage']}"
    payload={'checks.json':json.dumps(r,indent=2,allow_nan=False),'run.txt':line}
    try:
        for name,data in payload.items():
            db.write(OUT/name,data)
        db.LATEST.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=db.LATEST.parent) as tmp:
            path=Path(tmp)/'RESULTS.zip'
            with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
                for name,data in payload.items():
                    z.writestr(name,data)
            with zipfile.ZipFile(path) as z:
                db.check(z.testzip() is None and set(z.namelist())==set(payload),'export')
            path.replace(db.LATEST)
    except Exception as exc:
        print('Report write failed. Do not send a stale ZIP.',type(exc).__name__)
        return 2
    print(line)
    if r['status']=='PASS':
        print('19 Phase 1 stages | 5 milestones | 1,503 forecasts | 3,006 explanations')
    print('Upload reports/latest/RESULTS.zip only.')
    return int(r['status']!='PASS')


if __name__=='__main__':
    sys.exit(main())
