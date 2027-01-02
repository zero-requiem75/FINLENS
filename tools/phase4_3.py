"""FINLENS 4.3 | Serve the compiled client through the existing private launcher."""
from pathlib import Path
from http.client import HTTPConnection
import sys
import json

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT / "tools"))
import phase4_2 as runner
from database import check
from phase4_1 import digest, LOG

FRONT = ROOT / "frontend"


def build(r):
    files = ["Explorer.tsx", "design.css", "package.json", "package-lock.json",
             "vite.config.js", "tsconfig.json","build/explorer.js","build/LICENSES.txt"]
    hashes = {name:digest(FRONT/name) for name in files}
    check(hashes == json.loads((FRONT/"manifest.json").read_text(encoding="utf8")),
          "frontend_changed")
    r["frontend"] = hashes
    r["launcher"] = digest(Path(__file__))
    script = (FRONT/"build/explorer.js").read_text(encoding="utf8")
    check("</script" not in script.lower(),"script_boundary")
    return """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; base-uri 'none'; form-action 'none'">
<title>FINLENS · Industry explorer</title></head><body style="background:#0d1116">
<div id="root"></div><script>""" + script + "</script></body></html>"


def verify(r,data,port,token):
    from performance import CODES
    r["stage"]="explorer_checks"
    for i, first in enumerate(CODES):
        second=CODES[(i+1)%len(CODES)]
        basket=bool(i%2)
        start,end=[("2000-01-01","2025-12-31"),("2008-01-01","2008-12-31"),
                   ("2020-02-01","2020-04-30"),("2025-01-01","2025-12-31"),
                   ("2020-01-15","2020-01-15")][i%5]
        con=HTTPConnection("127.0.0.1",port,timeout=20)
        try:
            path=f"/v1/compare?first={first}&second={second}&start={start}&end={end}&basket={str(basket).lower()}"
            con.request("GET",path,headers={"X-Finlens":token})
            reply=con.getresponse()
            check(reply.status==200,"explorer_response")
            result=json.loads(reply.read())
        finally:
            con.close()
        expected=data.compare(first,second,start,end,basket)
        check(result["dates"]==expected["dates"] and result["series"]==expected["series"],"explorer_values")
        check(len(result["dates"])==1+result["sessions"] and
              all(t["growth"][0]==100 and t["drawdown_pct"][0]==0 and
                  len(t["growth"])==len(t["drawdown_pct"])==len(result["dates"])
                  for t in result["series"].values()),"aligned")
    r["industry_requests"]=len(CODES)
    r["browser_review"]="manual"


def record(r):
    title="## Milestone 4.3 | React industry explorer"
    old=LOG.read_bytes() if LOG.exists() else b"# FINLENS progress"
    if title.encode() in old:
        return
    entry=f"""

{title}

{r['utc'][:10]} UTC. Windows 4.2 accepted and GitHub 164548f verified.
The React, TypeScript and ECharts client uses the private comparison API.
Local 4.3 checks passed on {sys.platform}. Ten comparison requests covered
all industries and both basket settings. 14 SQL rules, 6,539 sessions,
311 resets and three historical references verified. No frozen files changed.
34 monthly exceptions remain. Browser review, Git review and deployment pending.
"""
    runner.write_verified(LOG, old+entry.encode())


if __name__=="__main__":
    sys.exit(runner.main(sys.modules[__name__]))
