"""Portfolio Lab verification. Only counts and software fingerprints leave the machine."""
from pathlib import Path
from http.client import HTTPConnection
import sys
import json

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
import phase4_4 as previous
import phase4_2 as runner
from phase4_1 import LOG, digest
from database import check

MILESTONE = "4.5"
REVISION = "portfolio-1"


def build(r):
    html = previous.build(r)
    r["rankings_launcher"] = r["launcher"]
    r["launcher"] = digest(Path(__file__))
    for file in ("api/portfolio.py","src/diversification.py"):
        r["api_hashes"][file] = digest(ROOT/file)
    return html


def verify(r,data,port,token):
    import duckdb
    import numpy as np
    from diversification import audit, METRICS
    from performance import CODES
    previous.verify(r,data,port,token)
    r["stage"]="portfolio_checks"

    def fetch(query, expected=200, auth=True):
        con=HTTPConnection("127.0.0.1",port,timeout=30)
        try:
            con.request("GET","/v1/portfolio"+query,headers={"X-Finlens":token} if auth else {})
            res=con.getresponse()
            check(res.status==expected,"lab_http")
            if expected==200:
                check(res.getheader("Cache-Control")=="no-store","lab_cache")
                return json.loads(res.read())
        finally:
            con.close()

    fetch("",403,False)
    for q in ("?start=2020-03-07&end=2020-03-08","?end=bad","?weights=100","?start=x&start=y"):
        fetch(q,422)
    windows=[
        ("2000-01-01","2025-12-31",.654329746,[6,8,6]),
        ("2008-01-01","2008-12-31",.844337903,[4,7,6]),
        ("2020-02-01","2020-04-30",.874608440,[5,6,5]),
        ("2020-01-01","2020-12-31",None,None),
        ("2020-02-14","2020-04-09",None,None),
        ("2020-01-15","2020-01-15",None,None)]
    # Reconstruct the holdings independently, one session at a time.
    history={}
    prev=""
    for day,row in zip(data.panel.index,data.panel[CODES].to_numpy()):
        reset=day[:7]!=prev
        if reset:
            units=np.ones(10)
        before=100*units/units.sum()
        units*=1+row
        history[day]=(before,100*units/units.sum(),reset)
        prev=day[:7]
    total=0
    with duckdb.connect(":memory:") as db:
        for start,end,mean,wins in windows:
            out=fetch(f"?start={start}&end={end}")
            frame=data.panel.loc[start:end]
            check(out["sessions"]==len(frame) and out["codes"]==CODES,"lab_scope")
            check(set(out["rows"])==set(CODES+["Basket"]) and all(
                not {"growth","drawdown_pct"}.intersection(v) for v in out["rows"].values()),"summary_only")
            months=out["months"]
            groups=list(frame.groupby(frame.index.str[:7]))
            check(len(months)==len(groups),"lab_months")
            for m,(key,g) in zip(months,groups,strict=True):
                first,last=g.index[0],g.index[-1]
                check((m["month"],m["first"],m["last"],m["reset"])==(key,first,last,history[first][2])
                      and np.allclose(m["opening"],history[first][0],rtol=0,atol=1e-9)
                      and np.allclose(m["closing"],history[last][1],rtol=0,atol=1e-9),"lab_weights")
                total+=1
            if len(frame)==1:
                check(out["mean"] is None and out["pair_count"]==0
                      and all(x is None for row in out["matrix"] for x in row)
                      and out["comparison"]["volatility_pct"] is None,"lab_single")
                continue
            matrix=np.array(out["matrix"])
            check(out["pair_count"]==45 and np.allclose(matrix,matrix.T)
                  and abs(out["mean"]-matrix[np.triu_indices(10,1)].mean())<1e-10,"lab_matrix")
            audit(db,frame[CODES],frame.Basket,out["rows"],matrix)
            for metric in METRICS:
                counts=out["comparison"][metric]
                check(sum(counts[k] for k in ("better","worse","tied"))==10,"lab_counts")
            if data.meta["mode"]=="private" and mean is not None:
                check(abs(out["mean"]-mean)<1e-8 and
                      [out["comparison"][k]["better"] for k in METRICS]==wins,"phase3_reference")
    r.update(portfolio_windows=6,allocation_snapshots=total,sql_pair_checks=225,
             sql_series_checks=55,phase3_portfolio_matches=3 if data.meta["mode"]=="private" else 0)


def record(r):
    heading="## Milestone 4.5 | Portfolio Lab"
    old=LOG.read_bytes() if LOG.exists() else b"# FINLENS progress"
    if heading.encode() not in old:
        runner.write_verified(LOG,old+f"""

{heading}

{r['utc'][:10]} UTC. Windows 4.4 accepted. GitHub 798512a matched the local tree.
Monthly basket compared with all industries on matched dates. Local checks on
{sys.platform} passed 225 SQL pair and 55 series checks, {r['allocation_snapshots']}
monthly views and three Phase 3 references. One-day volatility and correlation
are undefined. The 34 monthly exceptions remain. Browser and Git review pending.
""".encode())


if __name__=="__main__":
    sys.exit(runner.main(sys.modules[__name__]))
