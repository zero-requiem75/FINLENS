"""Fixed historical windows. Only recovery may use subsequent closes."""

import numpy as np
import duckdb
import baseline
import performance
import database as db
from database import check

WINDOWS = [
    ("2007-12-31", "2008-01-02", "2008-12-31", 253),
    ("2020-01-31", "2020-02-03", "2020-04-30", 62),
]
END = "2025-12-31"
KEYS = performance.CODES + ["Basket"]


def episode(days, wealth, stop):
    """stop indexes the last stress close, including base at position zero."""
    w = np.asarray(wealth, dtype=float)
    check(
        len(days) == len(w)
        and 0 < stop < len(w)
        and w[0] == 100
        and np.isfinite(w).all()
        and (w > 0).all(),
        "path",
    )
    window = w[: stop + 1]
    dd = window / np.maximum.accumulate(window) - 1
    low = int(np.flatnonzero(dd <= dd.min() + 1e-12)[0])
    top = int(np.flatnonzero(w[: low + 1] >= w[: low + 1].max() - 1e-10)[-1])
    target = float(w[: low + 1].max())
    hit = (
        next((i for i in range(low + 1, len(w)) if w[i] >= target - 1e-10), None)
        if low
        else None
    )
    state = (
        "no decline"
        if not low
        else "unrecovered"
        if hit is None
        else "inside"
        if hit <= stop
        else "later"
    )
    # Independent audit over every ordered peak/trough pair in the window.
    worst = min(float(window[j] / max(window[: j + 1]) - 1) for j in range(stop + 1))
    check(abs(dd[low] - worst) < 2e-12, "drawdown")
    if low:
        check(np.all(w[low + 1 : hit] < target - 1e-10), "earlier_hit")
    return dict(
        return_pct=float(w[stop] - 100),
        max_drawdown_pct=float(dd[low] * 100),
        peak=days[top] if low else None,
        trough=days[low] if low else None,
        recovery=days[hit] if hit else None,
        status=state,
        trough_to_recovery=hit - low if hit else None,
        peak_to_recovery=hit - top if hit else None,
        observed_after_trough=len(days) - 1 - low if low else None,
    )


def replay(panel, daily, base, first, last, count):
    frame = panel.loc[first:END]
    dates = frame.index.tolist()
    check(
        panel.index[panel.index.get_loc(first) - 1] == base
        and dates[0] == first
        and dates[count - 1] == last
        and dates[-1] == END,
        "window_bounds",
    )
    a = frame.to_numpy()
    basket, resets = performance.basket(dates, a)
    check(
        np.allclose(
            basket[1:],
            100 * np.cumprod(1 + daily.loc[first:END].values),
            atol=1e-8,
            rtol=0,
        ),
        "continuous_basket",
    )
    paths = np.column_stack(
        (np.vstack((np.full(10, 100.0), 100 * np.cumprod(1 + a, axis=0))), basket)
    )
    scores = {
        name: episode([base] + dates, paths[:, j], count) for j, name in enumerate(KEYS)
    }
    ref = performance.calculate(frame.iloc[:count], base)
    for key, row in scores.items():
        old = ref["metrics"][key]
        check(
            all(abs(old[k] - row[k]) < 1e-8 for k in ("return_pct", "max_drawdown_pct"))
            and all(old[k] == row[k] for k in ("peak", "trough"))
            and old["recovery"]
            == (row["recovery"] if row["status"] == "inside" else None),
            "phase1_window_" + key,
        )
    gaps = {
        k: scores["Basket"]["max_drawdown_pct"] - scores[k]["max_drawdown_pct"]
        for k in performance.CODES
    }
    wins = sum(v > 1e-9 for v in gaps.values())
    ties = sum(abs(v) <= 1e-9 for v in gaps.values())
    check((wins, ties) == (ref["basket_smaller_decline"], ref["ties"]), "comparison")
    return dict(
        base=base,
        first=first,
        last=last,
        sessions=count,
        through=END,
        window_resets=ref["resets"],
        total_resets=resets,
        metrics=scores,
        basket_advantage_pp=gaps,
        smaller=wins,
        ties=ties,
        larger=10 - wins - ties,
    )


def run(r):
    dates = db.inputs(r)
    r["stage"] = "verify_database"
    db.verify(duckdb, db.DB, dates, r)
    r["stage"] = "continuous_panel"
    with duckdb.connect(str(db.DB), read_only=True) as con:
        raw = con.sql(
            "SELECT trade_date,industry,return_decimal FROM study_returns ORDER BY 1,2"
        ).df()
    panel = raw.pivot(index="trade_date", columns="industry", values="return_decimal")
    panel.index = panel.index.strftime("%Y-%m-%d")
    check(
        panel.shape == (6539, 10) and (panel.values > -1).all(), "panel_shape_or_loss"
    )
    panel = panel[performance.CODES]
    daily, resets = baseline.series(panel, [str(d) for d in dates])
    check(resets == 311, "full_resets")
    r["stage"] = "stress_replay"
    r["windows"] = [replay(panel, daily, *spec) for spec in WINDOWS]
