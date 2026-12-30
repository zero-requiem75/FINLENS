"""FINLENS 1.7. Verify the live database, replay the pipeline in a disposable folder."""
from pathlib import Path
from datetime import datetime, timezone
from importlib.metadata import version
import json, hashlib, shutil, subprocess, sys, tempfile, zipfile, math, re, tomllib
ROOT=Path(__file__).resolve().parents[1]
TOOLS=ROOT/'tools'
REPORT=ROOT/'reports/phase1'
LATEST=ROOT/'reports/latest/RESULTS.zip'
ARCHIVE=ROOT/'reports/archive/pre_17'
LOG=ROOT/'docs/FINLENS_Progress.md'
r=dict(milestone='1.7',status='FAIL',stage='preflight',python=sys.version.split()[0],
       platform=sys.platform,utc=datetime.now(timezone.utc).isoformat(),passed=[])
def need(ok,code):
    if not ok:
        raise ValueError(code)
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def save(path,data):
    path.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        f=Path(tmp)/path.name
        f.write_bytes(data)
        f.replace(path)
def stage(name):
    r['stage']=name
    print('Checking',name,flush=True)
def passed():
    r['passed'].append(r['stage'])
def run(p,stage_name,cmd,expected=0):
    stage(stage_name)
    ret=subprocess.run([sys.executable,'-I',*cmd.split()],cwd=p,capture_output=True,timeout=300)
    if ret.returncode!=expected:
        print((ret.stdout+ret.stderr).decode(errors='replace')[-1400:])
        raise RuntimeError('unexpected process result')
    passed()
def load(path):
    return json.loads(path.read_text(encoding='utf8'))
def same(a,b):
    if isinstance(a,dict):
        return a.keys()==b.keys() and all(same(a[k],b[k]) for k in a)
    if isinstance(a,list):
        return len(a)==len(b) and all(same(i,j) for i,j in zip(a,b))
    if isinstance(a,(float,int)):
        return math.isclose(a,b,abs_tol=1e-7,rel_tol=1e-10)
    return a==b
def preflight():
    pins=tomllib.loads((ROOT/'pyproject.toml').read_text())['project']['dependencies']
    r['versions']={k:version(k) for k in ('pandas','numpy','duckdb')}
    need(all(k+'=='+v in pins for k,v in r['versions'].items()),'dependency mismatch')
    need((ROOT/'src/analytics.txt').read_text().splitlines()==sorted(pins,key=lambda s:['duckdb','pandas','numpy'].index(s.split('==')[0])),'legacy pins differ')
    need((ROOT/'uv.lock').is_file() and sys.prefix!=sys.base_prefix,'missing project environment')
    passed()
def check_live():
    stage('live_database')
    sys.path.insert(0,str(ROOT/'src'))
    import database as db,duckdb
    detail={}
    dates=db.inputs(detail)
    db.verify(duckdb,db.DB,dates,detail)
    r['sql_checks']=len(detail['checks'])
    r['rows']=detail['rows']
    r['sessions']=len(dates)
    r['vw']=detail['vw']
    r['ew']=detail['ew']
    r['parquet_sha256']=detail['parquet_sha256']
    passed()
    return detail['source_run']
def replay(p,stamp):
    stage('copy_inputs')
    for folder in ('src','tests','sql'):
        shutil.copytree(ROOT/folder,p/folder,ignore=shutil.ignore_patterns('__pycache__','*.pyc','*.zip'))
    (p/'docs').mkdir()
    (p/'docs/FINLENS_Progress.md').write_text('# Temporary replay')
    inbox=p/'data/raw/inbox'
    inbox.mkdir(parents=True)
    from audit import NAMES
    for name in NAMES.values():
        f=name+'_CSV.zip'
        shutil.copyfile(ROOT/'data/raw'/stamp/f,inbox/f)
    passed()
    run(p,'setup','src/check.py')
    run(p,'audit','src/audit.py --local')
    stage('rounding_comparison')
    a=load(p/'reports/audit_12/audit.json')
    need((a['comparisons'],a['flagged'],a['outside_rounding'])==(3120,86,34),'monthly differences')
    need(a['telecom']['outside'] and a['largest']['month']=='200006' and a['largest']['industry']=='Telcm','largest gap')
    r['monthly_exceptions']=a['outside_rounding']
    passed()
    run(p,'clean','src/pipeline.py 1')
    run(p,'parquet_reopen','src/pipeline.py 2')
    run(p,'build_database','src/database.py 4')
    run(p,'verify_database','src/database.py 5')
    run(p,'constraints_and_failure_recovery','tests/database_checks.py')
    run(p,'exploration','src/eda.py')
    stage('exploration_comparison')
    import pandas as pd
    for f in ['annual.csv','summary.csv','correlations.csv','broad_days.csv','flagged_observations.csv']:
        left=pd.read_csv(p/'reports/eda_15'/f)
        right=pd.read_csv(ROOT/'reports/eda_15'/f)
        pd.testing.assert_frame_equal(left,right,check_exact=False,atol=1e-8,rtol=1e-9)
    e=load(p/'reports/eda_15/checks.json')
    need((e['annual_cells'],e['correlation_pairs'],e['large_moves'],e['broad_days'],e['iqr_flags'])==(260,45,709,36,3672),'EDA mismatch')
    passed()
    run(p,'portfolio_arithmetic','tests/performance_checks.py')
    run(p,'portfolio','src/performance.py --no-open')
    stage('portfolio_comparison')
    m=load(p/'reports/performance_16/metrics.json')
    need(same(m,load(ROOT/'reports/performance_16/metrics.json')),'portfolio mismatch')
    need(m['2020']['basket_smaller_decline']==5 and m['full']['basket_smaller_decline']==6,'basket mismatch')
    need(all(len(m[k]['metrics'])==11 for k in ('2020','full')),'coverage')
    r['matched_portfolio_windows']=22
    passed()
    stage('export_boundary')
    with zipfile.ZipFile(p/'reports/latest/RESULTS.zip') as z:
        need(z.testzip() is None and set(z.namelist())=={'metrics.json','checks.json','run.txt','memo.html'},'unexpected zip member')
    passed()
    # Break a disposable input and ensure a rejected build preserves the table.
    file=p/'data/processed/industry_daily.parquet'
    before=digest(file)
    ptr=(p/'data/raw/latest_verified.txt').read_text().strip()
    with (p/'data/raw'/ptr/(NAMES['daily']+'_CSV.zip')).open('ab') as f:
        f.write(b'fault')
    run(p,'reject_changed_archive','src/pipeline.py 1',1)
    stage('preserve_valid_table')
    need(digest(file)==before,'table changed')
    with zipfile.ZipFile(p/'reports/latest/RESULTS.zip') as z:
        need(set(z.namelist())=={'checks.json','run.txt'} and json.loads(z.read('checks.json')).get('reason')=='fingerprint_mismatch','fault not caught')
    passed()
def git_status():
    stage('git_inventory')
    if not shutil.which('git'):
        return 'git_unavailable'
    if not (ROOT/'.git').exists():
        return 'no_local_repository'
    result=subprocess.run(['git','-C',str(ROOT),'ls-files','-z'],capture_output=True,timeout=20)
    if result.returncode:
        return 'inventory_unavailable'
    danger=[s for s in result.stdout.decode(errors='replace').split('\0') if re.search(r'(^|/)(data/|reports/|\.venv/|\.env)|\.(csv|parquet|zip|duckdb|pem|key)$',s,re.I)]
    return 'review_tracked_files' if danger else 'no_flagged_tracked_paths'
def organise():
    stage('housekeeping')
    known={'requirements.txt':'284746a389bfbe44aade2f4676c985aec5f247e562ee4a5afa24baa1671695eb',
           'setup_local.py':'f0faf79b8b5ed6d9a94296d4b9f504b0a513a0f1d89e36d0f914f974a56fa16d',
           'README.md':'e354965053a0b61adb3dfdc794cc4386d7e0c2a34d4659a6cac1a40167df0f63'}
    r['archived']=[]
    for name,sha in known.items():
        f=ROOT/name
        dest=ARCHIVE/name
        if f.is_file() and not f.is_symlink() and digest(f)==sha and not dest.exists():
            if name!='README.md' and (ROOT/'START.cmd').exists():
                continue
            dest.parent.mkdir(exist_ok=True,parents=True)
            if name=='README.md':
                shutil.copyfile(f,dest)
                save(f,(TOOLS/'README.template').read_bytes())
            else:
                f.rename(dest)
            r['archived'].append(name)
    if not (ROOT/'README.md').exists():
        save(ROOT/'README.md',(TOOLS/'README.template').read_bytes())
    ignore=ROOT/'.gitignore'
    need(not ignore.is_symlink(),'symlinked gitignore')
    old=ignore.read_bytes() if ignore.exists() else b''
    block=(TOOLS/'private.ignore').read_bytes()
    if block not in old:
        if old and not (ARCHIVE/'gitignore.original').exists():
            save(ARCHIVE/'gitignore.original',old)
        save(ignore,old+b'\n'+block)
    header='## Milestone 1.7 | Local review passed'
    oldlog=LOG.read_text(encoding='utf8')
    if header not in oldlog:
        note=f'\n\n{header}\n\n{r["utc"][:10]} UTC. Windows 1.6 accepted. uv lock resolution and synthetic tests confirmed. The isolated replay matched both performance windows and all five EDA tables. Raw data and existing output files remain private. Next review the uploaded checks, then begin the 5-session volatility baseline. Git publication and deployment remain pending.\n'
        save(LOG,(oldlog.rstrip()+note).encode())
    passed()

def main():
    try:
        preflight()
        stamp=check_live()
        with tempfile.TemporaryDirectory(prefix='finlens17_') as tmp:
            replay(Path(tmp),stamp)
        r['git']=git_status()
        if '--check-only' not in sys.argv:
            organise()
        r.update(stage='complete',status='PASS')
    except Exception as e:
        r.update(error=type(e).__name__,status='FAIL')
        print('Local detail:',e)
    msg='FINLENS 1.7 / '+r['status']+' / '+r['stage']
    print(msg,flush=True)
    try:
        payload=json.dumps(r,indent=2)
        save(REPORT/'checks.json',payload.encode())
        LATEST.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=LATEST.parent) as tmp:
            zpath=Path(tmp)/'RESULTS.zip'
            with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED) as z:
                z.writestr('checks.json',payload)
                z.writestr('run.txt',msg)
            zpath.replace(LATEST)
        print('Upload reports/latest/RESULTS.zip')
    except OSError:
        print('Could not refresh output. Close the ZIP and retry. Do not send a stale file.')
        return 2
    return int(r['status']!='PASS')
if __name__=='__main__':
    sys.exit(main())
