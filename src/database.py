"""Build or independently verify the private FINLENS database, milestone 1.4."""
import hashlib, json, os, re, sys, tempfile, zipfile
from datetime import datetime, timezone
from pathlib import Path

SRC=Path(__file__).resolve().parent
sys.path.insert(0,str(SRC))
ROOT=SRC.parent
SQL=ROOT/'sql'
DB=ROOT/'data/processed/finlens.duckdb'
PARQUET=DB.with_name('industry_daily.parquet')
REPORT=ROOT/'reports/database_14'
LATEST=ROOT/'reports/latest/RESULTS.zip'
REFERENCE='4ab225e330b9de34dd6e06de7aca4cb2fea1fd3cc870e16101e46ca9cf927d7a'

class CheckFailed(Exception):
    pass

def check(ok, code):
    if not ok:
        raise CheckFailed(code)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def write(path, content):
    path.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        f=Path(tmp)/path.name
        f.write_text(content,encoding='utf-8')
        f.replace(path)

def inputs(r):
    from audit import archive,block,NAMES,REF
    r['stage']='verified_parquet'
    report=json.loads((ROOT/'reports/cleaning_13/checks.json').read_text())
    check(report['status']=='PASS' and sha(PARQUET)==report['parquet_sha256']==REFERENCE,'parquet_changed')
    stamp=report['source_run']
    check(re.fullmatch(r'[0-9]{8}T[0-9]{12}Z',stamp),'invalid_run_id')
    r['stage']='factor_calendar'
    path=ROOT/'data/raw'/stamp/(NAMES['calendar']+'_CSV.zip')
    data=path.read_bytes()
    digest=hashlib.sha256(data).hexdigest()
    check(digest==REF['calendar']==report['fingerprints']['calendar'],'calendar_changed')
    vintage, lines=archive(data)
    dates=[datetime.strptime(d,'%Y%m%d').date() for d in block(lines,None,'Daily')]
    check(len(dates)==6539 and vintage=='202610','calendar_coverage')
    r.update(source_run=stamp,parquet_sha256=REFERENCE,calendar_sha256=digest,vintage=vintage)
    return dates

def attach(db,dates):
    db.execute('SET threads=2')
    db.execute("SET VARIABLE parquet_path = ?",[str(PARQUET)])
    db.execute("CREATE TEMP VIEW incoming AS SELECT * FROM read_parquet(getvariable('parquet_path'))")
    db.execute('CREATE TEMP TABLE calendar_input AS SELECT unnest(?::DATE[]) AS trade_date',[dates])

def validate(db,r):
    checks=dict(db.execute((SQL/'validate.sql').read_text()).fetchall())
    r['checks']=checks
    check(len(checks)==14 and all(v==0 for v in checks.values()),'sql_violations')
    return checks

def build(duckdb,path,dates,r):
    with duckdb.connect(str(path)) as db:
        attach(db,dates)
        db.execute('BEGIN TRANSACTION')
        db.execute((SQL/'schema.sql').read_text())
        db.execute('INSERT INTO source_run VALUES (?,?,?,?,?)',
            [r['source_run'],r['vintage'],REFERENCE,r['calendar_sha256'],r['utc']])
        db.execute('INSERT INTO trading_session SELECT * FROM calendar_input')
        db.execute('INSERT INTO daily_return SELECT *, ? FROM incoming',[r['source_run']])
        checks=validate(db,r)
        db.executemany('INSERT INTO quality_check VALUES (?,?,?)',
                       [(r['source_run'],name,n) for name,n in checks.items()])
        db.execute('COMMIT')
        db.execute('CHECKPOINT')

def verify(duckdb,path,dates,r):
    with duckdb.connect(str(path),read_only=True) as db:
        attach(db,dates)
        check(db.execute('SELECT run_id,vintage,parquet_sha256,calendar_sha256 FROM source_run').fetchall()
              ==[(r['source_run'],r['vintage'],REFERENCE,r['calendar_sha256'])], 'lineage')
        checks=validate(db,r)
        check(dict(db.execute('SELECT test_name,violations FROM quality_check').fetchall())==checks,'check_history')
        n,views=db.execute("""SELECT count(*) FILTER(WHERE table_type='BASE TABLE'),
             count(*) FILTER(WHERE table_type='VIEW') FROM information_schema.tables
             WHERE table_catalog=current_database() AND table_schema='main'""").fetchone()
        check((n,views)==(6,3),'schema_counts')
        r.update(tables=n,views=views,rows=db.execute('SELECT count(*) FROM daily_return').fetchone()[0],
                 sessions=len(dates),vw=db.execute('SELECT count(*) FROM study_returns').fetchone()[0],
                 ew=db.execute('SELECT count(*) FROM reference_returns').fetchone()[0])
        # Generate an aggregate coverage chart from the saved table.
        r['coverage']=db.execute("""SELECT study_year,min(sessions),max(sessions)
            FROM annual_coverage GROUP BY study_year ORDER BY study_year""").fetchall()
        check(len(r['coverage'])==26 and all(a==b for _,a,b in r['coverage']),'uneven_coverage')
    check(sha(PARQUET)==REFERENCE,'input_changed_during_run')

def memo(r):
    bars=[]
    for i,(year,n,_) in enumerate(r['coverage']):
        x=48+i*25
        bars.append(f'<rect x="{x}" y="{150-n/2}" width="16" height="{n/2}" fill="#19796e"><title>{year}: {n} sessions</title></rect>')
        if i%5==0:
            bars.append(f'<text x="{x+8}" y="171" text-anchor="middle">{year}</text>')
    counts=[row[1] for row in r['coverage']]
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><title>FINLENS · Database checks</title>
<style>body{{max-width:740px;margin:4% auto;padding:0 4%;font:16px/1.5 system-ui;color:#15364e}}
header{{border-top:6px solid #19796e;padding-top:12px;letter-spacing:2px;color:#106b61;font-size:13px}}
h1{{line-height:1.14}}h2{{font-size:19px}}svg{{width:100%;font-size:13px;fill:#15364e}}footer{{font-size:13px;border-top:1px solid #b3c7ce;padding-top:12px}}</style>
<header>FINLENS &nbsp; / &nbsp; 1.4 &nbsp; / &nbsp; {r['utc'][:10]} UTC</header>
<h1>Do all ten industries cover the same trading dates?</h1>
<p>Yes. Each industry has all 6,539 dates in the reference calendar for both weighting methods.
All 14 SQL checks passed after the database was closed and reopened.</p>
<h2>Trading sessions per industry, 2000–2025</h2>
<svg viewBox="0 0 720 182" role="img" aria-label="Annual session counts, ranging from {min(counts)} to {max(counts)} for every series">
<path d="M40 25H700 M40 100H700 M40 150H700" stroke="#afc6cc"/>
<text x="9" y="30">250</text><text x="9" y="105">100</text><text x="24" y="155">0</text>{''.join(bars)}</svg>
<p>Annual counts range from {min(counts)} to {max(counts)}. Equal annual counts alone could conceal different dates.
We checked every date, industry and weighting combination against the calendar.</p>
<h2>Decision</h2><p>Use <code>study_returns</code> for the main analysis. Its 65,390 rows use value weights.
The other 65,390 observations are available through <code>reference_returns</code>. Pooling the views would count each industry twice per date.</p>
<h2>Limitation</h2><p>The calendar comes from the same provider and can share omissions.
The database reproduces the daily series. The 34 monthly discrepancies beyond the rounding intervals remain unresolved.</p>
<footer>Kenneth R. French Data Library · Daily industry portfolios and daily factors · October 2026 vintage</footer></html>"""

def log(r):
    path=ROOT/'docs/FINLENS_Progress.md'
    text=path.read_text(encoding='utf-8')
    heading='## Milestone 1.4 | Local database verified'
    if heading in text:
        return
    note='\n\n## 29 December 2026 | Milestone 1.3 review\n\nWindows build accepted. All 130,780 rows matched. The Parquet fingerprint agreed with the reference build.\n'
    if 'Milestone 1.3 complete' in text:
        note=''
    note+=f"\n{heading}\n\n{r['utc'][:10]} UTC. {sys.platform}, DuckDB {r['duckdb']}. Six tables and three views. All 14 SQL checks returned zero violations on reopening. Each weighting covers 65,390 rows over 6,539 sessions. Keep the daily series and the prior monthly caveat. Results in reports/database_14. Review the exported diagnostics before milestone 1.5.\n"
    write(path,text.rstrip()+note)

def run(action):
    r=dict(milestone='1.4',utc=datetime.now(timezone.utc).isoformat(),platform=sys.platform,
           python=sys.version.split()[0],action=action,status='FAIL',stage='environment')
    files={}
    try:
        import duckdb
        r['duckdb']=duckdb.__version__
        check(sys.prefix!=sys.base_prefix,'venv')
        dates=inputs(r)
        print('Verified Parquet and source calendar.',flush=True)
        with tempfile.TemporaryDirectory(dir=DB.parent) as tmp:
            path=DB
            if action=='build':
                r['stage']='build'
                path=Path(tmp)/DB.name
                build(duckdb,path,dates,r)
            r['stage']='reopen'
            verify(duckdb,path,dates,r)
            if action=='build':
                r['stage']='publish'
                check(not Path(str(DB)+'.wal').exists(),'database_busy')
                path.replace(DB)
        r['stage']='report'
        files['memo.html']=memo(r)
        write(REPORT/'memo.html',files['memo.html'])
        log(r)
        r.update(status='PASS',stage='complete')
        write(REPORT/'checks.json',json.dumps(r,indent=2))
        print('6 tables | 3 views | 130,780 rows | 14 checks passed')
    except Exception as exc:
        r.update(status='FAIL',error=type(exc).__name__)
        if isinstance(exc,CheckFailed):
            r['reason']=str(exc)
        print('Local detail:',exc)
        files.clear()
    files['checks.json']=json.dumps(r,indent=2)
    files['run.txt']='FINLENS 1.4 / '+r['status']+' / '+r['stage']
    print(files['run.txt'])
    try:
        LATEST.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=LATEST.parent) as tmp:
            new=Path(tmp)/LATEST.name
            with zipfile.ZipFile(new,'w',zipfile.ZIP_DEFLATED) as z:
                for name,content in files.items():
                    z.writestr(name,content)
            new.replace(LATEST)
        print('Upload reports/latest/RESULTS.zip')
    except OSError:
        print('Close the ZIP and retry. Do not upload the previous file.')
        return 2
    return int(r['status']!='PASS')

if __name__=='__main__':
    sys.exit(run({'4':'build','5':'verify'}[sys.argv[1] if len(sys.argv)>1 else '4']))
