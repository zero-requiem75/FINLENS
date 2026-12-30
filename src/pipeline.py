"""FINLENS 1.3. Run through FINLENS.cmd, or pass 1, 2 or 3 to this file."""
import hashlib, json, os, subprocess, sys, tempfile, zipfile
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path

SRC=Path(__file__).resolve().parent
ROOT=SRC.parent
sys.path.insert(0,str(SRC))
LATEST=ROOT/'reports/latest'
EVIDENCE=ROOT/'reports/cleaning_13'
PROCESSED=ROOT/'data/processed'
TARGET=PROCESSED/'industry_daily.parquet'
LOG=ROOT/'docs/FINLENS_Progress.md'

def atomic(path, data):
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        candidate=Path(tmp)/path.name
        candidate.write_bytes(data)
        candidate.replace(path)

def organise():
    # Archive exact released copies only. Leave edited or unfamiliar files alone.
    originals={
    'START.cmd':'66d22ec156df10aec87853758dd31cb1d3ba056e498ea5bf3ccc6af8d1b1083c',
    'AUDIT.cmd':'eae73326508fcc052474a2e88614073ccfda821cba515ce7b28be5fc9bf5caec',
    'docs/FINLENS_Progress_1.2.md':'0066b9be8e8195ee66171dd165100ead2c43e02571eaf37313a007a2b290763c',
    'docs/FINLENS_Progress_1.1.md':'52664f874862015e9a255610b6972ba25cdf7c76a0024348885bf5dc98b142af',
    'docs/Run_Audit.txt':'1d64b96f5ef90e10710ef909235a8925a3cb306edc84f51d27d60d48d466d972',
    'RESULTS.zip':'e2929586acba673ada83f0303115387ce6e5de3801cd7db683345727dfece679',
    'reports/audit_12/RESULTS.zip':'cdf01b292926cd9e93c0251deb724629791bc63916e387851d094fb203486498'}
    moved=0
    for key,sha in originals.items():
        old=ROOT/key
        dest=ROOT/'reports/archive/pre_13'/key
        if old.is_file() and not old.is_symlink() and not dest.exists() and old.stat().st_size<100000:
            if hashlib.sha256(old.read_bytes()).hexdigest()==sha:
                dest.parent.mkdir(parents=True,exist_ok=True)
                old.rename(dest)
                moved+=1
    return moved

def dependencies():
    pins=dict(line.split('==') for line in (SRC/'analytics.txt').read_text().splitlines() if line)
    def installed(k):
        try:
            return metadata.version(k)
        except metadata.PackageNotFoundError:
            return None
    if any(installed(k)!=v for k,v in pins.items()):
        print('Installing project libraries into .venv ...',flush=True)
        subprocess.run([sys.executable,'-I','-m','pip','--disable-pip-version-check','install',
                        '--only-binary=:all:','-r',str(SRC/'analytics.txt')],check=True,timeout=600)
    return {k:installed(k) for k in pins}

def memo(r):
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><title>FINLENS | Clean data</title>
<style>body{{font:16px/1.5 system-ui;color:#173349;max-width:690px;margin:5% auto;padding:0 5%}}
header{{border-top:6px solid #127f74;padding-top:14px;color:#12695d;letter-spacing:2px;font-size:13px}}
h1{{line-height:1.12}}h2{{font-size:19px}}section{{display:flex;text-align:center;color:white}}
section div{{width:50%;padding:14px 0;background:#135c69}}section div+div{{background:#344563}}
strong{{font-size:23px}}footer{{font-size:13px;border-top:1px solid #c3d2d2;padding-top:12px}}</style>
<header>FINLENS &nbsp; / &nbsp; 1.3 &nbsp; / &nbsp; {r['utc'][:10]} UTC</header>
<h1>Did reshaping preserve every daily observation?</h1>
<p>Yes. Both the reconstruction of the source table and the comparison after saving returned zero differences. The study covers {r['first']} through {r['last']}.</p>
<h2>{r['rows']:,} verified observations by weighting method</h2>
<section><div>Value-weighted · Main study<br><strong>{r['VW']:,}</strong></div>
<div>Equal-weighted · Reference<br><strong>{r['EW']:,}</strong></div></section>
<p>Each half covers {r['sessions']:,} sessions and ten industries. The two methods share dates and industries. Counting both as one series would double the observations.</p>
<h2>Checks and decision</h2>
<p>No missing values, duplicate keys or substitutions were found in the study window. Each original percentage has a decimal equivalent. Use the VW rows for subsequent analysis.</p>
<h2>Limitation</h2>
<p>These checks establish that the saved table reproduces the selected source. They cannot resolve the 34 monthly comparisons outside the rounding intervals. Published monthly returns remain separate.</p>
<footer>Kenneth R. French Data Library · 10 Industry Portfolios (Daily) · CRSP October 2026<br>
Calendar check · Fama/French daily factors · DuckDB, pandas and NumPy</footer></html>"""

def progress(r):
    seed=SRC/'progress_13.md'
    if not seed.exists() and LOG.exists():
        return
    base=seed.read_text(encoding='utf-8').rstrip()
    current=LOG.read_text(encoding='utf-8').rstrip() if LOG.exists() else ''
    if current and not base.startswith(current):
        if '## Milestone 1.3 | Local verification' in current:
            return
        # Preserve any hand edits in full before consolidating the cumulative log.
        save=ROOT/'reports/archive/pre_13/docs'/('notes_'+hashlib.sha256(current.encode()).hexdigest()[:12]+'.md')
        if not save.exists():
            atomic(save,LOG.read_bytes())
        print('Custom progress notes retained and backed up in reports/archive/pre_13/docs.')
        base=current+'\n\n'+base[base.index('## 29 December 2026 | Milestone 1.3'):]
    text=base+'\n\n## Milestone 1.3 | Local verification\n\n'+r['utc'][:10]+' UTC. PASS on '+sys.platform+'. All 130,780 records matched the verified source after saving. Latest checks in reports/cleaning_13. Next step is review of the exported results.\n'
    atomic(LOG,text.encode())
    archived=ROOT/'reports/archive/pre_13/progress_13.md'
    archived.parent.mkdir(parents=True,exist_ok=True)
    if not archived.exists():
        seed.rename(archived)

def export(r, files):
    LATEST.mkdir(parents=True,exist_ok=True)
    files['checks.json']=json.dumps(r,indent=2)
    files['run.txt']='FINLENS 1.3 / '+r['status']+' / '+r['stage']+' / '+r.get('error','')
    with tempfile.TemporaryDirectory(dir=LATEST) as tmp:
        zpath=Path(tmp)/'RESULTS.zip'
        with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED) as z:
            for key,value in files.items():
                z.writestr(key,value)
        zpath.replace(LATEST/'RESULTS.zip')
    print(files['run.txt'])
    print('Upload reports/latest/RESULTS.zip')

def main(action):
    os.chdir(ROOT)
    r=dict(milestone='1.3',action=action,utc=datetime.now(timezone.utc).isoformat(),
           platform=sys.platform,python=sys.version.split()[0],status='FAIL',stage='environment')
    files={}
    try:
        if sys.prefix==sys.base_prefix:
            raise RuntimeError('Use FINLENS.cmd')
        if action=='setup':
            r['stage']='setup_test'
            subprocess.run([sys.executable,'-I','src/check.py'],check=True)
            r['status']='PASS'
        else:
            r['stage']='dependencies'
            r['packages']=dependencies()
            r['stage']='imports'
            from transform import read_verified,parquet
            r['stage']='source_pointer'
            df=read_verified(ROOT/'data/raw',r)
            PROCESSED.mkdir(parents=True,exist_ok=True)
            with tempfile.TemporaryDirectory(dir=PROCESSED) as tmp:
                build=action=='build'
                path=Path(tmp)/TARGET.name if build else TARGET
                parquet(df,path,build,r)
                r['stage']='publish'
                if build:
                    path.replace(TARGET)
            r['stage']='organise'
            r['archived_files']=organise()
            progress(r)
            r['stage']='evidence'
            files['memo.html']=memo(r)
            for key,value in files.items():
                atomic(EVIDENCE/key,value.encode())
            r.update(status='PASS',stage='complete')
            atomic(EVIDENCE/'checks.json',json.dumps(r,indent=2).encode())
            print('Verified 130,780 records. Source and saved data agree.')
    except Exception as exc:
        r['status']='FAIL'
        r['error']=type(exc).__name__
        if type(exc).__name__=='AuditError' and str(exc).replace('_','').isalnum():
            r['reason']=str(exc)[:60]
        if isinstance(exc,subprocess.CalledProcessError):
            r['exit_code']=exc.returncode
        print('Local error:',exc)
        files.clear()
    try:
        export(r,files)
    except OSError:
        print('Could not replace RESULTS.zip. Close the ZIP and rerun. Do not send an old archive.')
        return 2
    return int(r['status']!='PASS')

if __name__=='__main__':
    sys.exit(main({'1':'build','2':'verify','3':'setup'}[sys.argv[1] if len(sys.argv)>1 else '1']))
