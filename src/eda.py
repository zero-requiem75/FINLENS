"""FINLENS 1.5 | Read-only exploration of the verified value-weighted view."""
from datetime import datetime,timezone
from pathlib import Path
import json,sys,tempfile,zipfile,os
SRC=Path(__file__).resolve().parent
sys.path.insert(0,str(SRC))
import database as db
ROOT=db.ROOT
OUT=ROOT/'reports/eda_15'
CODES='NoDur Durbl Manuf Enrgy HiTec Telcm Shops Hlth Utils Other'.split()
LABELS=['Consumer nondurables','Consumer durables','Manufacturing','Energy','Business equipment & technology','Telecom','Retail & services','Healthcare','Utilities','Other industries']

def analyse(con,r):
    import numpy as np
    import pandas as pd
    from database import check
    raw=con.sql('SELECT trade_date,industry,return_pct FROM study_returns ORDER BY trade_date,industry').df()
    x=raw.pivot(index='trade_date',columns='industry',values='return_pct')[CODES]
    check(x.shape==(6539,10) and np.isfinite(x.values).all(),'daily_panel')
    q1,q3=x.quantile(.25),x.quantile(.75)
    outside=(x<q1-1.5*(q3-q1)) | (x>q3+1.5*(q3-q1))
    large=x.abs().ge(5)
    summary=pd.DataFrame(dict(sessions=x.count(),mean_pct=x.mean(),median_pct=x.median(),
        sd_pct=x.std(ddof=1),min_pct=x.min(),max_pct=x.max(),
        large_moves=large.sum(),iqr_flags=outside.sum()))
    yearly=((1+x/100).groupby(x.index.year).prod()-1)*100
    corr=x.corr()
    sql=(ROOT/'sql/eda.sql').read_text().split(';')
    first=con.sql(sql[0]).df().set_index('industry').loc[CODES]
    annual=con.sql(sql[1]).df().pivot(index='yr',columns='industry',values='gain')[CODES]
    pairs=con.sql(sql[2]).fetchall()
    check(list(first.columns)==list(summary.columns) and np.allclose(first,summary,atol=1e-9,rtol=0),'summary_compare')
    check(list(annual.index)==list(yearly.index)==list(range(2000,2026)) and
          np.allclose(annual,yearly,atol=1e-8,rtol=0),'annual_compare')
    check(len(set((a,b) for a,b,v in pairs))==45 and
          all(abs(corr.loc[a,b]-v)<1e-10 for a,b,v in pairs),'correlation_compare')
    edges=np.r_[-np.inf,np.arange(-6,6.01,.5),np.inf]
    hist=np.array([np.histogram(x[c],edges)[0] for c in CODES])
    check((hist.sum(axis=1)==6539).all(),'histograms')
    breadth=large.sum(axis=1)
    events=pd.DataFrame(dict(large_moves=breadth,down=x.le(-5).sum(axis=1),up=x.ge(5).sum(axis=1)))
    events.index.name='date'
    events=events[events.large_moves>=5].sort_values('large_moves',ascending=False,kind='stable')
    flags=raw.merge(outside.rename_axis(index='trade_date',columns='industry').stack().rename('iqr_flag').reset_index(),
                    on=['trade_date','industry'],validate='one_to_one')
    flags['large_move']=flags.return_pct.abs()>=5
    flags=flags[flags.iqr_flag | flags.large_move]
    years=list(yearly.index)
    counts=large.groupby(x.index.year).sum()
    def rounded(frame):
        return frame.round(8).to_numpy().tolist()
    metrics=dict(codes=CODES,labels=LABELS,years=years,stats=summary.round(8).to_dict(orient='index'),
        annual=rounded(yearly),correlation=rounded(corr),hist=hist.tolist(),
        counts=counts.values.tolist(),broad_days=len(events),all_ten=int((breadth==10).sum()))
    r.update(rows=len(raw),sessions=len(x),annual_cells=yearly.size,correlation_pairs=len(pairs),
        histogram_totals=hist.sum(axis=1).tolist(),iqr_flags=int(outside.sum().sum()),
        large_moves=int(large.sum().sum()),broad_days=len(events),all_ten=metrics['all_ten'],
        cross_checks=['summary','annual_compounding','correlations','histogram_counts'])
    return metrics,{'summary.csv':summary,'annual.csv':yearly,'correlations.csv':corr,
                    'broad_days.csv':events,'flagged_observations.csv':flags.set_index('trade_date')}

def memo(m):
    a=m['stats']
    hi=max(a,key=lambda k:a[k]['sd_pct'])
    lo=min(a,key=lambda k:a[k]['sd_pct'])
    rows=''
    for k in sorted(a,key=lambda k:-a[k]['sd_pct']):
        sd=a[k]['sd_pct']
        rows+=f'<div><b>{k}</b><span><i style="width:{100*sd/a[hi]["sd_pct"]:.4f}%"></i></span><b>{sd:.3f}%</b></div>'
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><title>FINLENS · Analyst memo 1.5</title>
<style>body{{max-width:690px;margin:4% auto;padding:0 5%;font:16px/1.48 system-ui;color:#183044}}header{{letter-spacing:2px;color:#076d60;border-top:6px solid;padding-top:12px;font-size:12px}}div{{display:grid;grid-template-columns:70px 1fr 75px;gap:10px;margin:5px 0;font-size:14px}}span{{background:#eff3f4}}i{{display:block;height:100%;background:#0d776b}}h1{{line-height:1.1}}h2{{font-size:18px}}footer{{font-size:13px;border-top:1px solid #bacccc;padding-top:10px}}@media print{{*{{print-color-adjust:exact}}}}</style>
<header>FINLENS &nbsp; / &nbsp; ANALYST MEMO 1.5 &nbsp; / &nbsp; 2000–2025</header>
<h1>Which industry had the widest daily swings?</h1>
<p>Consumer durables ({hi}) had {a[hi]['sd_pct']/a[lo]['sd_pct']:.2f} times the daily standard deviation of consumer nondurables ({lo}). Both series cover the same 6,539 sessions.</p>
<h2>Daily sample standard deviation · percentage points</h2>{rows}
<p>Each bar starts at zero. The two consumer groups sit at opposite ends of the ranking, so treating them as a single category would hide this difference.</p>
<h2>How often were large moves widespread?</h2>
<p>On {m['broad_days']} dates at least five industries moved by 5% or more in absolute terms. All ten crossed the threshold on {m['all_ten']} dates. The screen includes both gains and losses.</p>
<h2>Limitations</h2><p>The threshold is descriptive. All flagged observations remain in the data. Full-period results can conceal changes over time and are excluded from predictive model fitting.</p>
<footer>Kenneth R. French Data Library · 10 Industry Portfolios · daily value-weighted returns · October 2026 vintage. The 34 monthly differences beyond rounding remain unresolved.</footer></html>"""

def main():
    r=dict(milestone='1.5',status='FAIL',stage='load',utc=datetime.now(timezone.utc).isoformat(),
           platform=sys.platform,python=sys.version.split()[0])
    files={}
    try:
        import duckdb,pandas,numpy
        r.update(duckdb=duckdb.__version__,pandas=pandas.__version__,numpy=numpy.__version__)
        dates=db.inputs(r)
        r['stage']='database_validation'
        db.verify(duckdb,db.DB,dates,r)
        r['stage']='analysis'
        with duckdb.connect(str(db.DB),read_only=True) as con:
            m,tables=analyse(con,r)
        r['stage']='reports'
        metrics=json.dumps(m,allow_nan=False,separators=(',',':'))
        html=(SRC/'explorer.html').read_text(encoding='utf-8').replace('__SUMMARY__',metrics)
        note=memo(m)
        for filename,table in tables.items():
            db.write(OUT/filename,table.to_csv(float_format='%.10f'))
        db.write(OUT/'index.html',html)
        db.write(OUT/'memo.html',note)
        log=ROOT/'docs/FINLENS_Progress.md'
        old=log.read_text(encoding='utf-8')
        header='## Milestone 1.5 | Local EDA'
        if header not in old:
            db.write(log,old.rstrip()+f'\n\n## Milestone 1.4 review\n\nWindows results matched the reference on all 14 checks.\n\n{header}\n\n{r["utc"][:10]} UTC. Analysed 65,390 VW rows over 6,539 dates. Verified 260 annual returns and 45 pairs in SQL and Python. {r["large_moves"]} industry observations moved at least 5% in absolute terms. {r["broad_days"]} dates affected at least five industries. No observations removed. See reports/eda_15. Keep full-sample EDA out of predictive fitting. Review the upload before 1.6.\n')
        r.update(status='PASS',stage='complete')
        db.write(OUT/'checks.json',json.dumps(r,indent=2))
        files={'summary.json':metrics,'memo.html':note}
        print('Open reports/eda_15/index.html')
    except Exception as exc:
        r.update(status='FAIL',error=type(exc).__name__)
        if isinstance(exc,db.CheckFailed):
            r['reason']=str(exc)
        print('Local detail:',exc)
    files['checks.json']=json.dumps(r,indent=2)
    files['run.txt']='FINLENS 1.5 / '+r['status']+' / '+r['stage']
    print(files['run.txt'])
    try:
        db.LATEST.parent.mkdir(exist_ok=True,parents=True)
        with tempfile.TemporaryDirectory(dir=db.LATEST.parent) as tmp:
            p=Path(tmp)/db.LATEST.name
            with zipfile.ZipFile(p,'w',zipfile.ZIP_DEFLATED) as z:
                for k,v in files.items():
                    z.writestr(k,v)
            p.replace(db.LATEST)
        print('Upload reports/latest/RESULTS.zip')
    except OSError:
        print('Close the ZIP, then retry. Do not upload an old report.')
        return 2
    return int(r['status']!='PASS')

if __name__=='__main__':
    sys.exit(main())
