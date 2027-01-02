"""Local, immutable snapshots. Raw inputs never cross the HTTP boundary."""

from datetime import date, datetime, timezone
import duckdb
import numpy as np
import pandas as pd

import baseline
import database as db
from database import check
from performance import CODES, metrics


def now():
    return datetime.now(timezone.utc).isoformat()


def panel_from(connection, calendar):
    raw = connection.sql(
        "SELECT trade_date,industry,return_decimal FROM study_returns ORDER BY 1,2"
    ).df()
    panel = raw.pivot(index="trade_date", columns="industry", values="return_decimal")
    panel.index = panel.index.strftime("%Y-%m-%d")
    check(set(panel.columns) == set(CODES), "industry_set")
    panel = panel[CODES]
    check((panel.values > -1).all(), "invalid_return")
    daily, resets = baseline.series(panel, calendar)
    panel["Basket"] = daily
    return panel, resets


def load():
    r = {}
    calendar = db.inputs(r)
    before = db.sha(db.DB)
    db.verify(duckdb, db.DB, calendar, r)
    with duckdb.connect(str(db.DB), read_only=True) as con:
        panel, resets = panel_from(con, list(map(str, calendar)))
        built = con.sql("SELECT built_utc FROM source_run").fetchone()[0]
    check(db.sha(db.DB) == before, "database_changed")
    check(r["vw"] == 65390 and resets == 311 and len(panel) == 6539, "coverage")
    return Snapshot(panel, "private", r["vintage"], built.isoformat())


def describe(days, returns):
    path = np.r_[100.0, 100 * np.cumprod(1 + returns)]
    loss = 100 * (path / np.maximum.accumulate(path) - 1)
    if len(returns) > 1:
        summary = metrics(days, path)
    else:
        down = path[1] < 100
        summary = dict(
            final=float(path[1]),
            return_pct=float(path[1] - 100),
            max_drawdown_pct=float(loss[1]),
            volatility_pct=None,
            peak=days[0] if down else None,
            trough=days[1] if down else None,
            recovery=None,
            sessions_to_recover=None,
        )
    state = (
        "no decline"
        if summary["trough"] is None
        else "recovered"
        if summary["recovery"]
        else "unrecovered"
    )
    return dict(
        **summary, status=state, growth=path.tolist(), drawdown_pct=loss.tolist()
    )


class Snapshot:
    def __init__(self, panel, mode, vintage, built):
        self.panel = panel
        self.meta = dict(
            mode=mode,
            vintage=vintage,
            database_built=built,
            validated=now(),
            first=panel.index[0],
            last=panel.index[-1],
            sessions=len(panel),
            monthly_exceptions=34 if mode == "private" else None,
        )

    def compare(
        self,
        first="HiTec",
        second="Utils",
        start="2020-01-01",
        end="2020-12-31",
        basket=True,
    ):
        if first == second or first not in CODES or second not in CODES:
            raise ValueError("industries")
        if any(date.fromisoformat(s).isoformat() != s for s in (start, end)):
            raise ValueError("dates")
        if not self.meta["first"][:4] + "-01-01" <= start <= end <= self.meta["last"]:
            raise ValueError("range")
        idx = self.panel.index
        i, k = int(idx.searchsorted(start)), int(idx.searchsorted(end, side="right"))
        if i >= k:
            raise ValueError("no sessions")
        # The study has no verified predecessor for its first session.
        days = [idx[i - 1] if i else None] + idx[i:k].tolist()
        keys = [first, second] + (["Basket"] if basket else [])
        return dict(
            source=self.meta,
            dates=days,
            sessions=k - i,
            series={key: describe(days, self.panel[key].values[i:k]) for key in keys},
        )


def synthetic(extended=False):
    """Independent in-memory DuckDB fixture with real date types, no private files."""
    dates = (pd.bdate_range("2000-01-03", "2025-12-31") if extended else
             pd.bdate_range("2019-12-31", "2020-12-31"))
    values = np.random.default_rng(42).normal(0.0003, 0.012, (len(dates), 10))
    offset = dates.get_loc("2019-12-31")
    values[offset+40:offset+56] -= 0.018
    fixture = pd.DataFrame(
        dict(
            trade_date=dates.repeat(10),
            industry=CODES * len(dates),
            return_decimal=values.ravel(),
        )
    )
    with duckdb.connect(":memory:") as con:
        con.register("study_returns", fixture)
        panel, resets = panel_from(con, dates.strftime("%Y-%m-%d").tolist())
    check(resets == (311 if extended else 12), "fixture_resets")
    return Snapshot(panel, "synthetic", "fixture", None)
