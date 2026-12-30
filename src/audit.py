"""FINLENS 1.2. Private source snapshots, aggregate-only export."""
import csv, hashlib, io, json, math, os, re, shutil, statistics, sys, time
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import urlopen
from urllib.error import HTTPError
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT/'data/raw'
OUT = ROOT/'reports/audit_12'
BASE = 'https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/'
NAMES = {'daily':'10_Industry_Portfolios_daily','monthly':'10_Industry_Portfolios',
         'calendar':'F-F_Research_Data_Factors_daily'}
REF = dict(daily='2726b844b8097e5622b53c6701987509f729e4ce6d74230bb0c4f62e74c00231',
 monthly='33f09b685ca024356d8240c4e9c7be3d4c445687a275714b9b94d64aefbb1ad1',
 calendar='22ddbe90cb8a14084074524f6c5c2b7d64f79ae31c7575143cefc0e68e0199fa')
IND = 'NoDur Durbl Manuf Enrgy HiTec Telcm Shops Hlth Utils Other'.split()
MONTHS = [f'{y}{m:02}' for y in range(2000,2026) for m in range(1,13)]
LIMIT = 16_000_000

class AuditError(Exception):
    pass

def require(condition, code):
    if not condition:
        raise AuditError(code)

def fetch(url, local):
    if local:
        require(local.stat().st_size < LIMIT, 'oversized_input')
        return local.read_bytes()
    for attempt in range(3):
        try:
            with urlopen(url,timeout=40) as response:
                data = response.read(LIMIT)
                require(len(data)<LIMIT, 'oversized_download')
                return data
        except OSError:
            if attempt==2:
                raise
            time.sleep(2**attempt)

def archive(data):
    with ZipFile(io.BytesIO(data)) as z:
        entries = [e for e in z.infolist() if e.filename.lower().endswith('.csv')]
        require(len(entries)==1 and entries[0].file_size<LIMIT,'zip_layout')
        lines = z.read(entries[0]).decode('utf-8-sig').splitlines()
    match = re.search(r'(\d{6}) CRSP database',lines[0])
    require(match is not None,'unknown_vintage')
    return match[1], lines

def block(lines, weight, freq):
    daily = freq=='Daily'
    header = [''] + (IND if weight else ['Mkt-RF','SMB','HML','RF'])
    marker = f'Average {weight} Weighted Returns -- {freq}' if weight else ',Mkt-RF,SMB,HML,RF'
    starts = [i for i,line in enumerate(lines) if line.strip()==marker]
    require(len(starts)==1,'section')
    rows = csv.reader(lines[starts[0]+int(bool(weight)):])
    require([v.strip() for v in next(rows)]==header,'columns')
    values = {}
    previous = ''
    for row in rows:
        if not row or not any(s.strip() for s in row):
            break
        key = row[0].strip()
        require(key.isdigit() and len(key)==(8 if daily else 6),'date_format')
        datetime.strptime(key,'%Y%m%d' if daily else '%Y%m')
        require(key>previous,'duplicate_or_unsorted')
        previous = key
        if not '2000'<=key[:4]<='2025':
            continue
        require(len(row)==len(header),'width')
        nums = [float(s) for s in row[1:]]
        require(all(math.isfinite(x) and x not in (-99.99,-999) for x in nums),'invalid_or_missing')
        if weight:
            require(min(nums)>=-100,'below_minus_100')
        values[key] = nums
    require(values,'empty')
    return values

def compare(daily,monthly):
    grouped = {m:[] for m in MONTHS}
    for date, row in daily.items():
        grouped[date[:6]].append(row)
    require(list(monthly)==MONTHS and all(grouped.values()),'month_coverage')
    results = []
    for m,rows in grouped.items():
        for i,label in enumerate(IND):
            def compound(offset):
                return 100*(math.prod(1+(row[i]+offset)/100 for row in rows)-1)
            actual, published = compound(0), monthly[m][i]
            low,high = compound(-0.005),compound(0.005)
            # Both daily and monthly figures are assumed rounded to nearest 0.01 pp.
            outside = low>published+0.005+1e-10 or high<published-0.005-1e-10
            results.append(dict(month=m,industry=label,sessions=len(rows),compound_pct=actual,
                published_pct=published,gap_pp=abs(actual-published),outside=outside,
                bound_pp=max(actual-low,high-actual)+0.005))
    return results

def audit(info, run, inbox):
    tables = {}
    for key,name in NAMES.items():
        info['stage']=key
        filename=name+'_CSV.zip'
        url=BASE+filename
        print('Reading',key,flush=True)
        data=fetch(url,inbox/filename if inbox else None)
        sha=hashlib.sha256(data).hexdigest()
        (run/filename).write_bytes(data)
        vintage,lines=archive(data)
        info['sources'][key]=dict(url=url,sha256=sha,vintage=vintage,reference_match=sha==REF[key])
        tables[key]=lines
    info['stage']='parse'
    require(len({s['vintage'] for s in info['sources'].values()})==1,'mixed_vintages')
    daily=block(tables['daily'],'Value','Daily')
    equal=block(tables['daily'],'Equal','Daily')
    monthly=block(tables['monthly'],'Value','Monthly')
    calendar=block(tables['calendar'],None,'Daily')
    require(list(daily)==list(equal)==list(calendar),'calendar_mismatch')
    require(next(iter(daily))=='20000103' and list(daily)[-1]=='20251231','endpoints')
    info['sessions']=len(daily)
    info['stage']='sql'
    import duckdb
    info['duckdb']=duckdb.__version__
    buf=io.StringIO()
    writer=csv.writer(buf)
    writer.writerow(['session_id','industry','weighting','pct','decimal_return'])
    for weight,table in [('VW',daily),('EW',equal)]:
        writer.writerows((day,ind,weight,x,x/100) for day,row in table.items() for ind,x in zip(IND,row))
    import tempfile
    with tempfile.TemporaryDirectory(dir=run) as tmp, duckdb.connect(':memory:') as db:
        path=Path(tmp)/'checks.csv'
        path.write_bytes(buf.getvalue().encode())
        db.read_csv(str(path),header=True).create_view('observations')
        count,unique,dates,bad=db.execute((ROOT/'sql/audit.sql').read_text()).fetchone()
    info['sql']=dict(rows=count,unique_keys=unique,dates=dates,invalid=bad)
    require(count==unique==20*len(daily) and dates==len(daily) and bad==0,'sql_checks')
    info['stage']='comparison'
    results=compare(daily,monthly)
    with (run/'private_comparisons.csv').open('w',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=results[0])
        w.writeheader()
        w.writerows(results)
    gaps=[r['gap_pp'] for r in results]
    tel=next(r for r in results if r['month']=='200006' and r['industry']=='Telcm')
    worst=max(results,key=lambda r:r['gap_pp'])
    info.update(comparisons=len(gaps),median_gap_pp=round(statistics.median(gaps),6),
        flagged=sum(g>=0.05 for g in gaps),outside_rounding=sum(r['outside'] for r in results),
        largest=dict(month=worst['month'],industry=worst['industry'],gap_pp=round(max(gaps),6)),
        telecom={k:round(tel[k],6) if isinstance(tel[k],float) else tel[k]
                 for k in ('sessions','gap_pp','bound_pp','outside')})
    same=all(s['reference_match'] for s in info['sources'].values())
    if same:
        require(len(daily)==6539 and info['flagged']==86 and abs(max(gaps)-0.84169)<0.00001,'reference_mismatch')
    info['status']='PASS' if same else 'REVIEW'
    info['stage']='complete'

def memo(s):
    t=s['telecom']
    scale=max(t['gap_pp'],t['bound_pp'],0.001)
    verdict='Rounding alone cannot explain this gap.' if t['outside'] else 'Rounding remains a possible explanation.'
    def bar(label,num,color):
        return f'<p>{label} <b>{num:.4f} pp</b></p><div style="background:#edf1f5"><div style="height:18px;background:{color};width:{100*num/scale}%"></div></div>'
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><title>FINLENS | Source audit</title>
<style>body{{font:16px/1.45 system-ui;color:#153048;max-width:720px;margin:4% auto;padding:0 4%}}
header{{letter-spacing:2px;font-size:12px;color:#09685f;border-top:5px solid;padding-top:12px}}
h1{{line-height:1.14}}h2{{font-size:19px;margin-top:1.3em}}b{{float:right}}
footer{{border-top:1px solid #adbcca;padding-top:10px;font-size:13px}}a{{color:#00635a}}
@media print{{body{{font-size:11pt;margin:0}}*{{print-color-adjust:exact}}}}</style>
<header>FINLENS &nbsp; / &nbsp; 01.02 &nbsp; / &nbsp; {s['utc'][:10]} UTC &nbsp; / &nbsp; {s['status']}</header>
<h1>Can rounding explain the June 2000 telecom gap?</h1>
<p>{verdict} The chart compares the absolute difference between the published monthly return and the return reconstructed from {t['sessions']} daily observations with a conservative rounding limit.</p>
{bar('Observed difference',t['gap_pp'],'#153a5b')}{bar('Maximum allowed by rounding (upper bound)',t['bound_pp'],'#098779')}
<p><small>Both bars start at zero. One pp is one percentage point.</small></p>
<h2>Evidence across ten US industries, 2000–2025</h2>
<p>Across {s['comparisons']:,} value-weighted industry-months, {s['flagged']} gaps reached 0.05 pp. In {s['outside_rounding']} cases the ranges allowed by rounding did not overlap. The median absolute gap was {s['median_gap_pp']:.4f} pp. The largest was {s['largest']['gap_pp']:.4f} pp ({s['largest']['industry']}, {s['largest']['month']}).</p>
<h2>How we checked</h2>
<p>Assuming nearest-hundredth rounding, we shifted each daily percentage down and up by 0.005 pp and compounded both paths. We compared this interval with the published month ±0.005 pp. The chart uses the larger daily-path deviation plus the monthly allowance.</p>
<h2>Decision and limitation</h2>
<p>Use daily observations consistently for FINLENS. Keep published months as independent calculations for comparison. The provider assigns industries each June. Its notes do not establish the cause of this gap. Matching {s['sessions']:,} sessions with another file from the same provider cannot detect shared omissions.</p>
<footer>Source &nbsp; Kenneth R. French Data Library · CRSP {s['sources']['daily']['vintage']} ·
<a href="https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html">Data and methodology</a> ·
<a href="https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/Data_Library/det_10_ind_port.html">Industry construction</a></footer></html>"""

def main():
    now=datetime.now(timezone.utc)
    stamp=now.strftime('%Y%m%dT%H%M%S%fZ')
    info=dict(milestone='1.2',utc=now.isoformat(),status='FAIL',stage='setup',
              python=sys.version.split()[0],platform=sys.platform,sources={})
    run=RAW/stamp
    files={}
    try:
        require(sys.prefix!=sys.base_prefix,'environment')
        run.mkdir(parents=True)
        inbox=RAW/'inbox' if '--local' in sys.argv else None
        info['mode']='local' if inbox else 'download'
        audit(info,run,inbox)
        files['memo.html']=memo(info)
        (run/'manifest.json').write_text(json.dumps(info,indent=2))
        if info['status']=='PASS':
            tmp=RAW/'latest_verified.tmp'
            tmp.write_text(stamp)
            tmp.replace(RAW/'latest_verified.txt')
    except Exception as exc:
        info['status']='FAIL'
        info['error']=str(exc) if isinstance(exc,AuditError) else type(exc).__name__
        if isinstance(exc,HTTPError):
            info['http_status']=exc.code
        files.clear()
    files['audit.json']=json.dumps(info,indent=2)
    files['run.txt']='FINLENS 1.2 / '+info['status']+' / '+info['stage']+' / '+info.get('error','')
    print(files['run.txt'])
    try:
        OUT.mkdir(parents=True,exist_ok=True)
        for name,content in files.items():
            (OUT/name).write_text(content,encoding='utf-8')
        if 'memo.html' not in files:
            (OUT/'memo.html').unlink(missing_ok=True)
        with ZipFile(OUT/'RESULTS.tmp','w',ZIP_DEFLATED) as z:
            for name,content in files.items():
                z.writestr(name,content)
        (OUT/'RESULTS.tmp').replace(OUT/'RESULTS.zip')
        print('Send reports/audit_12/RESULTS.zip only.')
    except OSError:
        print('Report write failed. Send the status line above instead.')
        return 2
    return int(info['status']!='PASS')

if __name__=='__main__':
    sys.exit(main())
