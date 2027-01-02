"""Offline synthetic checks. No private data required."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import numpy as np
import pandas as pd
from stress import episode, replay, baseline, performance, check, END


def verify():
    def case(values, stop):
        return episode(list(range(len(values))), values, stop)

    x = case([100, 80, 90, 50, 100], 2)
    check(
        x["return_pct"] == -10
        and abs(x["max_drawdown_pct"] + 20) < 1e-9
        and x["peak"] == 0
        and x["trough"] == 1
        and x["recovery"] == 4
        and x["trough_to_recovery"] == 3
        and x["peak_to_recovery"] == 4
        and x["status"] == "later",
        "fixed_window",
    )
    x = case([100, 120, 120, 90, 90, 100, 120], 6)
    check(
        (x["peak"], x["trough"], x["recovery"], x["status"]) == (2, 3, 6, "inside"),
        "ties",
    )
    x = case([100, 110, 80, 101, 109], 2)
    check(
        x["status"] == "unrecovered"
        and x["recovery"] is None
        and x["trough_to_recovery"] is None
        and x["observed_after_trough"] == 2,
        "censor",
    )
    x = case([100, 100, 105, 80], 2)
    check(
        x["status"] == "no decline"
        and x["peak"] is x["trough"] is x["recovery"] is None,
        "flat",
    )
    check(case([100, 80, 100, 80, 101], 4)["recovery"] == 2, "first_episode")
    # Half doubles, then halves before the month changes. Daily resetting would give 112.5.
    dates = ["2025-10-31", "2025-11-03", "2025-11-04", "2025-11-28", "2025-12-01", END]
    a = np.zeros((6, 10))
    a[1, :5], a[2, :5], a[3, :5], a[4, 5:] = 1, -0.5, 1, 1
    frame = pd.DataFrame(a, index=dates, columns=performance.CODES)
    daily, _ = baseline.series(frame, dates)
    check(
        np.allclose(100 * np.cumprod(1 + daily), [100, 150, 100, 150, 225, 225]),
        "month_reset",
    )
    result = replay(frame, daily, dates[0], dates[1], dates[2], 2)
    check(
        result["metrics"]["Basket"]["recovery"] == dates[3]
        and result["metrics"]["Basket"]["return_pct"] == 0
        and result["total_resets"] == 1,
        "carry",
    )
    flat = frame * 0
    result = replay(
        flat, baseline.series(flat, dates)[0], dates[0], dates[1], dates[2], 2
    )
    check(result["ties"] == 10, "equal_losses")


def independent(db, w):
    """Rebuild wealth in SQL and enumerate all ordered pairs for the historical audit."""
    rows = db.execute(
        """WITH sleeves AS (
    SELECT trade_date d,industry k,return_decimal r,product(1+return_decimal) over(partition by industry,date_trunc('month',trade_date) order by trade_date) g FROM study_returns WHERE trade_date>=?),
    mix AS (select d,avg(g) gross from sleeves group by d),
    allret AS (select d,k,r from sleeves union all select d,'Basket',gross/lag(gross,1,1) over(partition by date_trunc('month',d) order by d)-1 from mix)
    select k,d,100*product(1+r) over(partition by k order by d) from allret order by d""",
        [w["first"]],
    ).fetchall()
    for k, m in w["metrics"].items():
        v = [(w["base"], 100)] + [(str(d), p) for name, d, p in rows if name == k]
        n = w["sessions"]
        loss, i, j = min(
            (v[j][1] / v[i][1] - 1, i, j) for j in range(1, n + 1) for i in range(j)
        )
        hit = next((d for d, p in v[j + 1 :] if p >= v[i][1]), None)
        check(
            (v[i][0], v[j][0], hit) == (m["peak"], m["trough"], m["recovery"]),
            "sql_dates_" + k,
        )
        check(
            abs(loss * 100 - m["max_drawdown_pct"]) < 1e-8
            and abs(v[n][1] - 100 - m["return_pct"]) < 1e-8,
            "sql_loss_" + k,
        )


if __name__ == "__main__":
    verify()
    print("Stress checks passed.")
