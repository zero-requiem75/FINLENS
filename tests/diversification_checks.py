"""Synthetic checks only. Run with uv run --locked python -I tests/diversification_checks.py."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import pandas as pd
import numpy as np
import diversification as d
from database import check, CheckFailed


def verify():
    dates = ["2024-01-02", "2024-01-03", "2024-01-31", "2024-02-01"]
    a = np.array([0.1, -0.1, 0.05, -0.05])
    frame = pd.DataFrame(np.tile(a[:, None], (1, 10)), index=dates, columns=d.CODES)
    with d.duckdb.connect() as con:
        identical = d.snapshot(con, frame, d.baseline.series(frame, dates)[0], "Start")
        check(all(m["tied"] == 10 for m in identical["comparison"].values()), "ties")
        check(abs(identical["mean_pair"] - 1) < 1e-12, "perfect_correlation")
        frame.iloc[:, 5:] *= -1
        daily, _ = d.baseline.series(frame, dates)
        split = d.snapshot(con, frame, daily, "Start")
        check(
            np.allclose(daily, [0, -0.01, 0, 0], rtol=0, atol=1e-12), "opening_weights"
        )
        check(
            abs(split["weights"]["NoDur"]["high"] - 11) < 1e-10
            and abs(split["weights"]["NoDur"]["end"] - 9.5) < 1e-10,
            "drift_reset",
        )
        check(
            split["matrix"][0][9] < -0.99999
            and split["comparison"]["volatility_pct"]["better"] == 10,
            "hedge",
        )
        check(split["comparison"]["return_pct"]["better"] == 10, "return_reset")
    for fn, arg in [
        (d.correlations, frame * 0),
        (lambda x: d.weights(frame, x), daily + 0.001),
    ]:
        try:
            fn(arg)
        except CheckFailed:
            continue
        raise AssertionError("invalid input accepted")


if __name__ == "__main__":
    verify()
    print("Diversification checks passed.")
