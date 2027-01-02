"""Public, deterministic examples. Never read the private archive."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import numpy as np
import simulation as s
from database import check, CheckFailed


def verify():
    # One eligible block. The horizon cuts the third draw after its first row.
    idx = s.indices(3, 3, 2, 7)
    check(idx.tolist() == [[0, 1, 2, 0, 1, 2, 0]] * 2, "partial_block")
    many = s.indices(8, 3, 100, 5)
    check(set(many[:, 0]) == set(range(6)) and many.max() == 7, "inclusive_end")
    check(
        np.array_equal(many, s.indices(8, 3, 100, 5))
        and not np.array_equal(many, s.indices(8, 3, 100, 5, 43)),
        "seed",
    )
    # Holdings 50/50 -> 100/50 -> 50/50 -> reset -> 50/100 -> 50/50.
    pair = np.array([[1.0, 0.0], [-0.5, 0.0], [0.0, 1.0], [0.0, -0.5]])
    days = np.array([[0, 1, 2, 3], [2, 3, 0, 1]])
    v = s.wealth(pair, days, 2)
    check(v.tolist() == [[100, 150, 100, 150, 100]] * 2, "sleeve_drift")
    check(s.audit(pair, days, v, 2) == 0, "independent")
    # Session 22 earns the new weights even if its sampled block began earlier.
    a = np.zeros((22, 2))
    a[20, 0] = 1
    a[21, 1] = 1
    dates = np.arange(22)[None, :]
    check(
        s.wealth(a, dates)[0, -1] == 225 and s.wealth(a, dates, 22)[0, -1] == 200,
        "reset_boundary",
    )
    # Negative co-movement cancels exactly for a one-session allocation.
    hedge = np.array([[0.25, -0.25], [-0.25, 0.25]])
    check(np.all(s.wealth(hedge, s.indices(2, 1, 50, 10), 1) == 100), "joint_rows")
    report, q = s.describe(
        np.array([[100.0, 80.0, 100.0], [100.0, 110.0, 99.0], [100.0, 90.0, 121.0]])
    )
    check(
        report["losses"] == 1
        and report["drawdown_20"] == 1
        and report["drawdown_20_and_no_end_loss"] == 1
        and np.allclose(q[:, -1], [99.1, 100.0, 118.9]),
        "percentiles_and_ties",
    )
    for fn in [
        lambda: s.indices(4, 5),
        lambda: s.indices(4, 0),
        lambda: s.wealth(pair, np.array([[-1]])),
        lambda: s.wealth(pair, np.array([[4]])),
        lambda: s.wealth(np.array([[np.nan]]), np.array([[0]])),
        lambda: s.wealth(np.array([[-1.0]]), np.array([[0]])),
        lambda: s.audit(pair, days, v + 1, 2),
    ]:
        try:
            fn()
        except CheckFailed:
            continue
        raise AssertionError("invalid input accepted")


def historical(r):
    # Regression fingerprints from the pinned Linux run. No fitting or selection.
    refs = [
        (
            5,
            577,
            450,
            109,
            [82.33266146, 109.87704162, 145.11951357],
            "591fde46299bf7fcf1a00ffab0579ed2931052bb2a472445a142b26e961ae3a7",
        ),
        (
            21,
            550,
            459,
            124,
            [82.32917141, 110.82134245, 140.61839184],
            "68b9b50c8941f181aeca293232c40cea49c9c9bd6aa3f8b5a8650376280daf4e",
        ),
    ]
    for m, (block, lost, deep, rebound, q, fingerprint) in zip(
        r["scenarios"], refs, strict=True
    ):
        check(
            (
                m["block"],
                m["losses"],
                m["drawdown_20"],
                m["drawdown_20_and_no_end_loss"],
            )
            == (block, lost, deep, rebound)
            and np.allclose(m["terminal"], q, rtol=0, atol=1e-7)
            and m["schedule_sha256"] == fingerprint
            and m["paths"] == 2000
            and m["checked_closes"] == 504000,
            "historical_" + str(block),
        )


if __name__ == "__main__":
    verify()
    print("Simulation checks passed.")
