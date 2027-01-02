"""Single-session, loopback-only application. No file routes or CORS."""

from pathlib import Path
import secrets
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, Response
import database as db

HERE = Path(__file__).resolve().parent


def page():
    import phase4_1

    phase4_1.verify(phase4_1.digest(phase4_1.PAGE) == phase4_1.EXPECTED)
    html = phase4_1.PAGE.read_text(encoding="utf8")
    start, stop = html.index("const dates ="), html.index("function analyse(")
    html = html[:start] + (HERE / "bridge.js").read_text(encoding="utf8") + html[stop:]
    return (
        html.replace("default-src 'none';", "default-src 'none'; connect-src 'self';")
        .replace(
            "<script>",
            """<script>
            document.querySelector("main").hidden = true;
            (async()=>{""",
        )
        .replace(
            "</script>",
            """document.querySelector("main").hidden=false;
            draw();
            })().catch(()=>{document.querySelector("main").hidden=true;
            document.querySelector(".badge").textContent="Session unavailable. Reopen from the launcher.";});
            </script>""",
        )
        .replace("Synthetic demo", "Connecting…")
        .replace("ten fictional", "ten")
        .replace(
            "Weekends snap inward. All figures are invented for\n      design review.",
            "Non-trading dates snap inward. The view covers 2020 only.",
        )
        .replace("2020 weekday", "2020 trading day")
        .replace("if (value > peak)", "if (value >= peak)")
        .replace("v >= growth[prior]", "v >= growth[prior]-1e-10")
        .replace('$("status").textContent = "Illustrative values only";', "")
        .replace(
            "Fictional weekday returns &nbsp; / &nbsp; Example v1.1 · 02 Jan 2027\n        &nbsp; / &nbsp; No historical market data",
            "Checking source…",
        )
    )


def fingerprint():
    return tuple(
        (f.stat().st_size, f.stat().st_mtime_ns)
        for f in (db.DB, db.PARQUET, db.ROOT / "reports/cleaning_13/checks.json")
    )


def create(snapshot, port, token, stamp=None, shell=None):
    app = FastAPI(openapi_url=None, docs_url=None, redoc_url=None)
    host = f"127.0.0.1:{port}"
    if shell is None:
        shell = page()
    stale = False

    @app.middleware("http")
    async def restrict(request: Request, call_next):
        h = request.headers
        if (
            request.client.host != "127.0.0.1"
            or h.get("host") != host
            or h.get("origin") not in (None, "http://" + host)
            or h.get("sec-fetch-site") not in (None, "same-origin", "none")
            or (
                request.url.path != "/"
                and not secrets.compare_digest(
                    h.get("x-finlens", "").encode(), token.encode()
                )
            )
        ):
            return Response(status_code=403)
        response = await call_next(request)
        response.headers.update(
            {
                "Cache-Control": "no-store",
                "Referrer-Policy": "no-referrer",
                "X-Content-Type-Options": "nosniff",
                "X-Frame-Options": "DENY",
                "Content-Security-Policy": "frame-ancestors 'none'",
            }
        )
        return response

    @app.get("/")
    def home():
        return HTMLResponse(shell)

    @app.get("/v1/status")
    def status():
        nonlocal stale
        if stamp is not None:
            try:
                stale = stale or fingerprint() != stamp
            except OSError:
                stale = True
        return dict(**snapshot.meta, stale=stale)

    @app.get("/v1/compare")
    def compare(
        request: Request,
        first: str = "HiTec",
        second: str = "Utils",
        start: str = "2020-01-01",
        end: str = "2020-12-31",
        basket: bool = True,
    ):
        params = request.query_params
        if set(params) - {"first", "second", "start", "end", "basket"} or len(
            params.multi_items()
        ) != len(set(params)):
            raise HTTPException(422, "Invalid parameters")
        try:
            result = snapshot.compare(first, second, start, end, basket)
        except ValueError:
            raise HTTPException(
                422, "Choose two distinct industries and a valid study window."
            )
        result["source"] = status()
        return result

    @app.get("/v1/rankings")
    def rankings(request: Request, start: str="2020-01-01", end: str="2020-12-31"):
        from rankings import summarise
        params = request.query_params
        if set(params)-{"start","end"} or len(params.multi_items()) != len(set(params)):
            raise HTTPException(422, "Invalid parameters")
        try:
            return summarise(snapshot,start,end)
        except ValueError:
            raise HTTPException(422, "Invalid study window")

    @app.get("/v1/portfolio")
    def portfolio(request: Request, start: str="2020-01-01", end: str="2020-12-31"):
        from portfolio import report
        params = request.query_params
        if set(params)-{"start","end"} or len(params.multi_items()) != len(set(params)):
            raise HTTPException(422, "Invalid parameters")
        try:
            return report(snapshot,start,end)
        except ValueError:
            raise HTTPException(422, "Invalid study window")

    return app
