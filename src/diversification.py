"""Matched comparisons of ten single-industry investments and a drifting basket."""

import numpy as np
import duckdb
import baseline
import performance
import stress
import database as db
from database import check
from performance import CODES

METRICS = {"return_pct": 1, "volatility_pct": -1, "max_drawdown_pct": 1}
EPS = 1e-9


def compare(scores):
    out = {}
    for metric, sign in METRICS.items():
        gaps = {k: sign * (scores["Basket"][metric] - scores[k][metric]) for k in CODES}
        better = sum(v > EPS for v in gaps.values())
        worse = sum(v < -EPS for v in gaps.values())
        out[metric] = dict(
            gap_pp=gaps, better=better, worse=worse, tied=10 - better - worse
        )
    return out


def weights(frame, daily):
    # End-of-session sleeve weights before any reset. Lag within month to earn returns.
    months = frame.index.str[:7]
    gross = (1 + frame).groupby(months).cumprod()
    close = gross.div(gross.sum(axis=1), axis=0)
    opening = close.groupby(months).shift(fill_value=0.1)
    check(
        (opening.values > 0).all()
        and np.allclose(opening.sum(axis=1), 1, rtol=0, atol=1e-12),
        "weight_sum",
    )
    check(
        np.allclose((opening * frame).sum(axis=1), daily, rtol=0, atol=1e-12),
        "weight_timing",
    )
    return {
        k: dict(
            low=float(100 * close[k].min()),
            high=float(100 * close[k].max()),
            end=float(100 * close[k].iloc[-1]),
        )
        for k in CODES
    }


def correlations(frame):
    check((frame.std() > 0).all(), "undefined_correlation")
    matrix = frame.corr().to_numpy()
    check(
        np.isfinite(matrix).all()
        and np.allclose(matrix, matrix.T)
        and np.allclose(matrix.diagonal(), 1),
        "matrix",
    )
    return matrix


def audit(con, frame, daily, metrics, matrix):
    # Reconstruct all 11 series from daily returns, including the independently
    # checked basket. Keep the SQL aggregate comparison separate from pandas.
    panel = frame.assign(Basket=daily)
    long = (
        panel.rename_axis("day")
        .reset_index()
        .melt(id_vars="day", var_name="k", value_name="r")
    )
    con.register("local_returns", long)
    try:
        rows = con.sql("""WITH wealth AS (
          SELECT k, day, r, product(1+r) OVER (PARTITION BY k ORDER BY day) AS w
          FROM local_returns), losses AS (
          SELECT *, w/greatest(1,max(w) OVER (PARTITION BY k ORDER BY day))-1 AS dd
          FROM wealth)
          SELECT k,count(*),100*(arg_max(w,day)-1),100*sqrt(252)*stddev_samp(r),
          100*min(dd) FROM losses GROUP BY k""").fetchall()
        check(len(rows) == 11, "sql_size")
        for k, n, *values in rows:
            check(
                n == len(frame)
                and np.allclose(
                    values, [metrics[k][m] for m in METRICS], atol=1e-7, rtol=0
                ),
                "sql_metrics_" + k,
            )
        pairs = con.sql("""SELECT a.k,b.k,count(*),corr(a.r,b.r) FROM local_returns a
           JOIN local_returns b ON a.day=b.day AND a.k<b.k
           WHERE a.k!='Basket' AND b.k!='Basket' GROUP BY 1,2""").fetchall()
        check(
            len(pairs) == 45
            and all(
                n == len(frame)
                and abs(v - matrix[CODES.index(i), CODES.index(j)]) < 1e-10
                for i, j, n, v in pairs
            ),
            "sql_pairs",
        )
    finally:
        con.unregister("local_returns")


def snapshot(con, frame, daily, base, prior=None):
    summary = performance.calculate(frame, base)
    scores = summary["metrics"]
    if prior:
        for k, m in scores.items():
            other = prior["metrics"][k]
            check(
                all(m[x] == other[x] for x in ["peak", "trough"])
                and all(
                    abs(m[x] - other[x]) < 1e-8
                    for x in ["return_pct", "max_drawdown_pct"]
                ),
                "stress_match",
            )
            m.update(
                recovery=other["recovery"],
                sessions_to_recover=other["trough_to_recovery"],
            )
    matrix = correlations(frame)
    audit(con, frame, daily, scores, matrix)
    pairs = matrix[np.triu_indices(10, 1)]
    return dict(
        **summary,
        comparison=compare(scores),
        weights=weights(frame, daily),
        mean_pair=float(pairs.mean()),
        matrix=matrix.tolist(),
    )


def run(r):
    stress.run(r)
    windows = r.pop("windows")
    r["stage"] = "portfolio_panel"
    with duckdb.connect(str(db.DB), read_only=True) as con:
        raw = con.sql(
            "SELECT trade_date,industry,return_decimal FROM study_returns ORDER BY 1,2"
        ).df()
        dates = [
            str(x[0])
            for x in con.sql(
                "SELECT trade_date FROM trading_session ORDER BY 1"
            ).fetchall()
        ]
        panel = raw.pivot(
            index="trade_date", columns="industry", values="return_decimal"
        )[CODES]
        panel.index = panel.index.strftime("%Y-%m-%d")
        daily, resets = baseline.series(panel, dates)
        check(resets == 311 and len(dates) == 6539, "study")
        r["stage"] = "comparisons"
        views = [snapshot(con, panel, daily, "Start")]
        for w in windows:
            sl = slice(w["first"], w["last"])
            views.append(snapshot(con, panel.loc[sl], daily.loc[sl], w["base"], w))
        r["stage"] = "calendar_years"
        annual = {}
        for year, part in panel.groupby(panel.index.str[:4]):
            pos = dates.index(part.index[0])
            result = performance.calculate(part, dates[pos - 1] if pos else "Start")
            b = result["metrics"]["Basket"]
            check(
                abs(100 * np.prod(1 + daily.loc[part.index]) - b["final"]) < 1e-8,
                "annual_alignment",
            )
            annual[year] = {
                metric: {k: m[k] for k in ("better", "worse", "tied")}
                for metric, m in compare(result["metrics"]).items()
            }
        check(list(annual) == list(map(str, range(2000, 2026))), "year_coverage")
        for key in stress.KEYS:
            path = 100 * np.cumprod(
                1 + (daily if key == "Basket" else panel[key]).values
            )
            m = views[0]["metrics"][key]
            top = 100 if m["peak"] == "Start" else path[dates.index(m["peak"])]
            i = dates.index(m["trough"])
            hit = next(
                (j for j in range(i + 1, len(path)) if path[j] >= top - 1e-10), None
            )
            check(
                (dates[hit] if hit else None) == m["recovery"]
                and (hit - i if hit else None) == m["sessions_to_recover"],
                "recovery_" + key,
            )
        r.update(views=views, annual=annual, sql_series=33, sql_pairs=135)
