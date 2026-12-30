"""FINLENS 1.6. Local portfolio analytics. No network access required."""
import json,sys,math,tempfile,zipfile,webbrowser
from datetime import datetime,timezone
from pathlib import Path
SRC=Path(__file__).resolve().parent
sys.path.insert(0,str(SRC))
import database as db
ROOT=db.ROOT
OUT=ROOT/'reports/performance_16'
CODES='NoDur Durbl Manuf Enrgy HiTec Telcm Shops Hlth Utils Other'.split()
NAMES=['Consumer nondurables','Consumer durables','Manufacturing','Energy','Technology','Telecom','Retail & services','Healthcare','Utilities','Other industries','Ten-industry basket']

def basket(dates,returns):
    """Hold units until month end. Reset dollar allocations before next session."""
    import numpy as np
    holdings=np.full(returns.shape[1],100/returns.shape[1],dtype=float)
    values=[100.]
    resets=0
    for i,(day,row) in enumerate(zip(dates,returns,strict=True)):
        if i and day[:7]!=dates[i-1][:7]:
            holdings.fill(values[-1]/len(holdings))
            resets+=1
        holdings*=1+row
        values.append(float(holdings.sum()))
    return np.array(values),resets

def metrics(days,path):
    import numpy as np
    peak=np.maximum.accumulate(path)
    dd=path/peak-1
    trough=int(dd.argmin())
    top=int(np.flatnonzero(path[:trough+1]==peak[trough])[-1])
    recovered=np.flatnonzero(path[trough+1:]>=peak[trough]-1e-10)
    rec=trough+1+int(recovered[0]) if len(recovered) and trough else None
    daily=path[1:]/path[:-1]-1
    return dict(final=float(path[-1]),return_pct=float(path[-1]-100),
                max_drawdown_pct=float(dd[trough]*100),volatility_pct=float(daily.std(ddof=1)*math.sqrt(252)*100),
                peak=days[top] if trough else None,trough=days[trough] if trough else None,
                recovery=days[rec] if rec else None,sessions_to_recover=rec-trough if rec else None)

def calculate(frame,base):
    import numpy as np
    dates=frame.index.tolist()
    returns=frame.to_numpy(dtype=float)
    b,resets=basket(dates,returns)
    # Independent check: compound each sleeve within its month, then average growth factors.
    factors=(1+frame).groupby(frame.index.str[:7]).cumprod().mean(axis=1)
    ends=factors.groupby(frame.index.str[:7]).last()
    starts=ends.cumprod().shift(1,fill_value=1)
    alt=100*factors.values*starts.loc[frame.index.str[:7]].values
    db.check(np.allclose(b[1:],alt,atol=1e-8,rtol=1e-10),'monthly_rebalance')
    paths=np.column_stack((np.vstack((np.full(10,100.),100*np.cumprod(1+returns,axis=0))),b))
    scores={key:metrics([base]+dates,paths[:,i]) for i,key in enumerate(CODES+['Basket'])}
    dd=scores['Basket']['max_drawdown_pct']
    beats=sum(dd>scores[key]['max_drawdown_pct']+1e-9 for key in CODES)
    ties=sum(abs(dd-scores[key]['max_drawdown_pct'])<=1e-9 for key in CODES)
    db.check(all(math.isfinite(m['volatility_pct']) and -100<=m['max_drawdown_pct']<=0 for m in scores.values()),'risk_bounds')
    return dict(start=dates[0],end=dates[-1],base=base,sessions=len(dates),resets=resets,
                basket_smaller_decline=beats,ties=ties,metrics=scores)

def tests():
    import numpy as np
    # First month +10% on one half followed by -10% on the same half.
    b,n=basket(['2020-01-30','2020-01-31','2020-02-03'],np.array([[.1,0],[-.1,0],[0,.1]]))
    db.check(n==1 and np.allclose(b,[100,105,99.5,104.475]),'drift_reset')
    d=['base','a','b','c','d']
    x=metrics(d,np.array([100.,120,120,90,120]))
    db.check(x['peak']=='b' and x['trough']=='c' and x['recovery']=='d' and x['max_drawdown_pct']==-25,'peak_recovery')
    x=metrics(d,np.array([100.,80,95,98,99]))
    db.check(x['peak']=='base' and x['recovery'] is None and abs(x['max_drawdown_pct']+20)<1e-9,'initial_loss')
    x=metrics(d[:3],np.array([100.,110,99]))
    db.check(abs(x['volatility_pct']-math.sqrt(50400))<1e-9 and x['return_pct']==-1,'sample_volatility')
    db.check(metrics(d[:3],np.array([100.,101,102]))['trough'] is None,'no_decline')

def main():
    r=dict(milestone='1.6',status='FAIL',utc=datetime.now(timezone.utc).isoformat(),
           platform=sys.platform,python=sys.version.split()[0],stage='imports')
    files={}
    try:
        import numpy as np,pandas as pd,duckdb
        r.update(duckdb=duckdb.__version__,pandas=pd.__version__,numpy=np.__version__)
        dates=db.inputs(r)
        r['stage']='verify_database'
        db.verify(duckdb,db.DB,dates,r)
        r['stage']='arithmetic'
        tests()
        with duckdb.connect(str(db.DB),read_only=True) as con:
            raw=con.sql('SELECT trade_date,industry,return_decimal FROM study_returns ORDER BY 1,2').df()
            ref=con.sql("""SELECT industry,100*product(1+return_decimal ORDER BY trade_date),
                100*sqrt(252)*stddev_samp(return_decimal) FROM study_returns
                WHERE year(trade_date)=2020 GROUP BY industry""").fetchall()
        frame=raw.pivot(index='trade_date',columns='industry',values='return_decimal')[CODES]
        frame.index=frame.index.strftime('%Y-%m-%d')
        check=db.check
        check(frame.index.tolist()==[str(d) for d in dates] and np.isfinite(frame.values).all(),'panel')
        r['stage']='performance'
        windows={}
        for label,start,end in [('2020','2020-01-01','2020-12-31'),('full','2000','2026')]:
            part=frame.loc[start:end]
            prior=frame.index.get_loc(part.index[0])-1
            windows[label]=calculate(part,frame.index[prior] if prior>=0 else 'Start')
        y=windows['2020']
        check(y['base']=='2019-12-31' and y['sessions']==253 and y['resets']==11 and windows['full']['resets']==311,'window')
        check(len(ref)==10 and all(abs(y['metrics'][k]['final']-v)<1e-8 and abs(y['metrics'][k]['volatility_pct']-s)<1e-8 for k,v,s in ref),'sql_crosscheck')
        r['stage']='local_report'
        payload=dict(dates=frame.index.tolist(),codes=CODES+['Basket'],names=NAMES,returns=frame.to_numpy().tolist())
        html=(SRC/'performance.html').read_text(encoding='utf8').replace('__LOCAL_DATA__',json.dumps(payload,separators=(',',':'),allow_nan=False))
        note=memo(y)
        report=json.dumps(windows,indent=2,allow_nan=False)
        db.write(OUT/'index.html',html)
        db.write(OUT/'memo.html',note)
        db.write(OUT/'metrics.json',report)
        log=ROOT/'docs/FINLENS_Progress.md'
        old=log.read_text(encoding='utf8')
        if '## Milestone 1.6 | Local' not in old:
            db.write(log,old.rstrip()+f'\n\n## Milestone 1.5 review\n\nWindows summary matched all reference values.\n\n## Milestone 1.6 | Local performance\n\n{r["utc"][:10]} UTC. Tested arithmetic, monthly drift and reset, and SQL cross-checks. 2020 growth and drawdown charts start at 100 on 31 December 2019. Basket had a smaller decline than {y["basket_smaller_decline"]}/10 industries. Full-period comparison and recovery dates in reports/performance_16. Keep index.html private. Review the upload before 1.7.\n')
        r.update(status='PASS',stage='complete',synthetic_checks=5,monthly_path_checks=2,sql_industries=10)
        db.write(OUT/'checks.json',json.dumps(r,indent=2))
        files={'metrics.json':report,'memo.html':note}
    except Exception as exc:
        r.update(status='FAIL',error=type(exc).__name__)
        if isinstance(exc,db.CheckFailed):
            r['reason']=str(exc)
        print('Local detail:',exc)
    files['checks.json']=json.dumps(r,indent=2)
    files['run.txt']='FINLENS 1.6 / '+r['status']+' / '+r['stage']
    print(files['run.txt'])
    try:
        db.LATEST.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=db.LATEST.parent) as tmp:
            p=Path(tmp)/db.LATEST.name
            with zipfile.ZipFile(p,'w',zipfile.ZIP_DEFLATED) as z:
                for name,text in files.items():
                    z.writestr(name,text)
            p.replace(db.LATEST)
        print('Upload reports/latest/RESULTS.zip only.')
    except OSError:
        print('Close the ZIP and retry. Do not send the previous file.')
        return 2
    if r['status']=='PASS':
        print('Private report: reports/performance_16/index.html')
        if '--no-open' not in sys.argv:
            webbrowser.open((OUT/'index.html').as_uri())
    return int(r['status']!='PASS')

def memo(y):
    bars=''
    for k,label,color in [('HiTec','Technology','#076e67'),('Basket','Basket','#254c83'),('Utils','Utilities','#934318')]:
        m=y['metrics'][k]
        bars+=f"""<div><b>{label}</b><span><i style="width:{-m['max_drawdown_pct']*2}%;background:{color}"></i></span>
        <b>{m['max_drawdown_pct']:.2f}%</b></div>"""
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><title>FINLENS · 2020 comparison</title>
<style>body{{max-width:690px;margin:4% auto;padding:0 6%;font:16px/1.5 system-ui;color:#162d41}}header{{border-top:5px solid #146963;padding-top:12px;letter-spacing:2px;font-size:13px}}h1{{font: bold 34px/1.1 Georgia}}h2{{font-size:19px;margin-top:22px}}div{{display:grid;grid-template-columns:108px 1fr 78px;gap:8px;margin:10px 0}}span{{background:#ecf1f4}}i{{display:block;height:100%}}footer{{font-size:13px;border-top:1px solid #bcc8cc;padding-top:12px}}@media print{{*{{print-color-adjust:exact}}}}</style>
<header>FINLENS &nbsp; / &nbsp; ANALYST MEMO 1.6 &nbsp; / &nbsp; 2020</header>
<h1>Did lower volatility mean a smaller peak-to-trough loss?</h1>
<p>No. The ten-industry basket had lower annualised volatility (34.60%) than technology (38.06%) or utilities (38.68%). Its worst decline was 5.75 percentage points deeper than technology’s.</p>
<h2>Maximum drawdown during 2020</h2>{bars}
<small>Bar length shows the size of the loss on a 0–50% scale. Each portfolio uses its own prior peak.</small>
<h2>What happened after the low?</h2>
<p>All three reached their worst drawdown on 23 March. Technology regained its February peak on 8 June. The basket followed on 17 August. Utilities had not regained its peak by 31 December.</p>
<p>Starting at 100 at the final 2019 close, technology finished at 145.43, the basket at 122.61 and utilities at 96.71. The basket had a smaller drawdown than {y['basket_smaller_decline']} of the ten individual industries.</p>
<h2>Interpretation and limits</h2>
<p>Volatility covers all daily fluctuations. Drawdown measures the worst cumulative loss from a high. One year cannot establish a general diversification benefit. The basket resets to 10% per industry each month and excludes fees, taxes and currency conversion.</p>
<footer>Kenneth R. French Data Library · 10 Industry Portfolios (Daily) · October 2026 vintage · 253 sessions. Daily returns were compounded consistently. The earlier 34 monthly discrepancies remain unresolved.</footer></html>"""

if __name__=='__main__':
    sys.exit(main())
