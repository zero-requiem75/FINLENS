"""Exercise boundaries and the running HTTP service without exporting responses."""

from http.client import HTTPConnection
import json
import numpy as np
from database import check
from market import describe, synthetic


def arithmetic():
    sample = synthetic()
    x = describe([None, "a", "b", "c", "d"], np.array([0.2, 0, -0.25, 0.4]))
    check(
        x["peak"] == "b"
        and x["trough"] == "c"
        and x["recovery"] == "d"
        and abs(x["max_drawdown_pct"] + 25) < 1e-9,
        "ties",
    )
    check(describe(["a", "b"], np.array([0.1]))["status"] == "no decline", "gain")
    check(describe(["a", "b"], np.array([-0.1]))["status"] == "unrecovered", "loss")
    out = sample.compare(start="2020-03-07", end="2020-03-10")
    check(out["dates"] == ["2020-03-06", "2020-03-09", "2020-03-10"], "snap")
    check(
        abs(
            out["series"]["Basket"]["growth"][1]
            - 100 * (1 + sample.panel.loc["2020-03-09", "Basket"])
        )
        < 1e-10,
        "drift",
    )
    return sample


def historical(snapshot):
    for start, end, ret, loss, count in [
        ("2008-01-01", "2008-12-31", -35.17515167, -46.57311303, 253),
        ("2020-02-01", "2020-04-30", -10.93262321, -36.52791237, 62),
    ]:
        out = snapshot.compare(start=start, end=end)
        b = out["series"]["Basket"]
        check(
            abs(b["return_pct"] - ret) < 1e-6
            and abs(b["max_drawdown_pct"] - loss) < 1e-6
            and out["sessions"] == count
            and b["status"] == "unrecovered",
            "phase3_window",
        )
    full = snapshot.compare(start="2000-01-01", end="2025-12-31")
    b = full["series"]["Basket"]
    check(
        full["dates"][0] is None
        and full["sessions"] == 6539
        and abs(b["final"] - 976.44) < 0.0051
        and b["recovery"] == "2011-01-12"
        and b["trough"] == "2009-03-09",
        "phase3_full",
    )


def network(port, token, snapshot, expected_shell=None):
    def get(path, code=200, headers=None):
        con = HTTPConnection("127.0.0.1", port, timeout=10)
        try:
            con.request(
                "GET",
                path,
                headers={"X-Finlens": token} if headers is None else headers,
            )
            response = con.getresponse()
            data = response.read()
            check(response.status == code, "http_" + str(code))
            if code == 200:
                check(response.getheader("Cache-Control") == "no-store", "cache")
                return data.decode() if path == "/" else json.loads(data)
        finally:
            con.close()

    shell = get("/")
    check(
        "function generate" not in shell
        and token not in shell
        and "invented for" not in shell
        and "Fictional weekday" not in shell
        and ("await request" in shell if expected_shell is None else shell == expected_shell),
        "shell",
    )
    get("/v1/compare", 403, {})
    get("/v1/status", 403, {"X-Finlens": token, "Origin": "https://example.org"})
    get("/v1/status", 403, {"X-Finlens": token, "Host": "example.org"})
    get("/docs", 404)
    get("/reports/latest/RESULTS.zip", 404)
    for query in [
        "first=Utils",
        "second=Basket",
        "first=bad",
        "start=2020-03-07&end=2020-03-08",
        "start=2020-02-30",
        "end=2019-12-31",
        "first=Utils&first=HiTec",
        "sql=x",
    ]:
        get("/v1/compare?" + query, 422)
    check(not get("/v1/status")["stale"], "stale")
    import performance

    reference = performance.calculate(
        snapshot.panel.loc["2020-01-01":"2020-12-31", performance.CODES], "2019-12-31"
    )
    main = get("/v1/compare")
    for name, values in main["series"].items():
        old = reference["metrics"][name]
        check(
            all(
                abs(old[field] - values[field]) < 1e-8
                for field in ("final", "max_drawdown_pct", "volatility_pct")
            )
            and all(
                old[field] == values[field] for field in ("peak", "trough", "recovery")
            ),
            "phase1_chart",
        )
    check(
        main == snapshot.compare() | {"source": dict(snapshot.meta, stale=False)},
        "wire",
    )
    check(
        main["dates"][0] == "2019-12-31" and main["dates"][-1] == "2020-12-31", "year"
    )
    if snapshot.meta["mode"] == "private":
        check(main["sessions"] == 253, "sessions_2020")
    one = get(
        "/v1/compare?first=Enrgy&second=Hlth&basket=false&start=2020-01-02&end=2020-01-02"
    )
    check(
        set(one["series"]) == {"Enrgy", "Hlth"}
        and one["sessions"] == 1
        and one["series"]["Hlth"]["volatility_pct"] is None,
        "single",
    )
    return main["sessions"]
