"""Check the ranking service against SQL and an independent drawdown scan."""
from pathlib import Path
from http.client import HTTPConnection
import sys
import json
from math import isclose

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import phase4_3 as explorer
import phase4_2 as runner
from phase4_1 import LOG, digest
from database import check

MILESTONE = "4.4"
REVISION = "rankings-1"


def build(r):
    shell = explorer.build(r)
    r["explorer_launcher"] = r["launcher"]
    r["launcher"] = digest(Path(__file__))
    r["api_hashes"]["api/rankings.py"] = digest(ROOT/"api/rankings.py")
    return shell


def scan(days, returns):
    value = high = 100.
    worst = 0.
    peak = low = hit = None
    high_index = 0
    for i, x in enumerate(returns, 1):
        value *= 1 + float(x)
        if value >= high:
            high, high_index = value, i
        drop = 100*(value/high-1)
        if drop < worst:
            worst, peak, low, target, hit = drop, high_index, i, high, None
        elif low and hit is None and value >= target-1e-10:
            hit = i
    return (worst, days[peak] if low else None, days[low] if low else None,
            days[hit] if hit else None, hit-low if hit else None,
            "no decline" if not low else "recovered" if hit else "unrecovered")


def verify(r, data, port, token):
    import duckdb
    from performance import CODES
    explorer.verify(r,data,port,token)
    r["stage"] = "ranking_checks"
    def get(query, expected=200, auth=True):
        con=HTTPConnection("127.0.0.1",port,timeout=20)
        try:
            con.request("GET","/v1/rankings"+query,headers={"X-Finlens":token} if auth else {})
            response=con.getresponse()
            check(response.status==expected,"ranking_http")
            if expected==200:
                check(response.getheader("Cache-Control")=="no-store","cache")
                return json.loads(response.read())
        finally:
            con.close()
    get("",403,False)
    for q in ("?start=2020-03-07&end=2020-03-08","?start=bad","?first=HiTec",
              "?start=2020-01-01&start=2010-01-01","?start=2020-12-31&end=2020-01-01"):
        get(q,422)
    check(scan([None,1,2,3,4],[.2,0,-.25,.4])[1:]==(2,3,4,1,"recovered"),"tie")
    windows=[("2000-01-01","2025-12-31"),("2008-01-01","2008-12-31"),
             ("2020-01-01","2020-12-31"),("2020-02-01","2020-04-30"),
             ("2020-01-15","2020-01-15"),("2020-03-07","2020-03-15")]
    fields={"final","return_pct","max_drawdown_pct","volatility_pct","peak","trough",
            "recovery","sessions_to_recover","status"}
    with duckdb.connect(":memory:") as sql:
        for start,end in windows:
            out=get("?start="+start+"&end="+end)
            panel=data.panel.loc[start:end,CODES]
            i=data.panel.index.get_loc(panel.index[0])
            days=[data.panel.index[i-1] if i else None]+panel.index.tolist()
            check(set(out["rows"])==set(CODES) and
                  [out["base"],out["first"],out["last"],out["sessions"]]==
                  [days[0],days[1],days[-1],len(panel)],"alignment")
            long=panel.reset_index(drop=True).rename_axis("n").reset_index().melt(
                id_vars="n",var_name="code",value_name="ret")
            sql.register("daily",long)
            totals=sql.sql("""SELECT code,100*product(1+ret ORDER BY n),
                    100*sqrt(252)*stddev_samp(ret) FROM daily GROUP BY code""").fetchall()
            check(len(totals)==10,"industry_count")
            for code,final,vol in totals:
                row=out["rows"][code]
                check(set(row)==fields and isclose(row["final"],final,abs_tol=1e-8)
                      and isclose(row["return_pct"],final-100,abs_tol=1e-8),"growth")
                check(row["volatility_pct"] is None if vol is None else
                      isclose(row["volatility_pct"],vol,abs_tol=1e-8),"volatility")
                loss,*dates=scan(days,panel[code].values)
                check(isclose(loss,row["max_drawdown_pct"],abs_tol=1e-8)
                      and dates==[row[k] for k in ("peak","trough","recovery","sessions_to_recover","status")],"episode")
    r.update(ranking_windows=len(windows),ranking_rows=10*len(windows),rejected_requests=6)


def record(r):
    heading="## Milestone 4.4 | Industry rankings"
    old=LOG.read_bytes() if LOG.exists() else b"# FINLENS progress"
    if heading.encode() not in old:
        runner.write_verified(LOG,old+f"""

{heading}

{r['utc'][:10]} UTC. Windows 4.3 accepted. Visual direction retained. User feedback
prompted an example alongside the charts and plain-language ranking questions.
Local checks passed on {sys.platform}. Six matched windows, 60 industry summaries,
SQL compounding and annualised volatility, independent drawdown and recovery scans.
The basket is excluded from industry rankings. No retuning. The 34 monthly exceptions
remain open. Pending Windows ZIP review, visual feedback and Git review.
""".encode())


if __name__=="__main__":
    sys.exit(runner.main(sys.modules[__name__]))
