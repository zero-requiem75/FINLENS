"""Historical moving-block bootstrap of joint industry returns. No model inputs."""

from hashlib import sha256
import numpy as np
import duckdb
import baseline
import database as db
import performance
from database import check

N, HORIZON, RESET, SEED = 2000, 252, 21, 42
BLOCKS = (5, 21)


def indices(size, block, n=N, horizon=HORIZON, seed=SEED):
    """Independent, order-invariant stream per block length. No year-end wrapping."""
    check(0 < block <= size and n > 0 and horizon > 0, "sampling_dimensions")
    seq = np.random.SeedSequence(seed, spawn_key=(block,))
    rng = np.random.Generator(np.random.PCG64(seq))
    starts = rng.integers(
        0, size - block + 1, size=(n, (horizon + block - 1) // block), dtype=np.int64
    )
    days = (starts[:, :, None] + np.arange(block)).reshape(n, -1)[:, :horizon]
    check(days.min() >= 0 and days.max() < size, "bounds")
    check(np.array_equal(days[:, ::block], starts), "start_alignment")
    check(
        np.all(np.diff(days, axis=1)[:, np.arange(1, horizon) % block != 0] == 1),
        "consecutive",
    )
    return days


def wealth(returns, days, reset=RESET):
    """Each row index selects all sleeves together. No reset at a sampled seam."""
    check(
        returns.ndim == 2
        and returns.shape[1] > 0
        and np.isfinite(returns).all()
        and (returns > -1).all(),
        "returns",
    )
    check(
        reset > 0
        and days.ndim == 2
        and days.size
        and np.issubdtype(days.dtype, np.integer)
        and days.min() >= 0
        and days.max() < len(returns),
        "indices",
    )
    paths, horizon = days.shape
    k = returns.shape[1]
    value = np.empty((paths, horizon + 1))
    value[:, 0] = 100.0
    for t in range(horizon):
        if t % reset == 0:
            holdings = np.repeat(value[:, t, None] / k, k, axis=1)
        holdings *= 1 + returns[days[:, t]]
        value[:, t + 1] = holdings.sum(axis=1)
    check(np.isfinite(value).all() and (value > 0).all(), "wealth_bounds")
    return value


def audit(returns, days, value, reset=RESET):
    """Compound sleeves separately inside each allocation period, then chain factors."""
    capital = np.full(len(days), 100.0)
    largest = 0.0
    for t in range(0, days.shape[1], reset):
        gross = np.cumprod(1 + returns[days[:, t : t + reset]], axis=1).mean(axis=2)
        alt = capital[:, None] * gross
        largest = max(
            largest, float(np.max(np.abs(value[:, t + 1 : t + 1 + reset] - alt)))
        )
        capital = alt[:, -1]
    check(largest < 1e-8, "sleeve_compounding")
    return largest


def describe(value):
    check((value[:, 0] == 100).all(), "initial_wealth")
    q = np.quantile(value, [0.05, 0.5, 0.95], axis=0, method="linear")
    check((np.diff(q, axis=0) >= 0).all(), "quantile_order")
    n = len(value)
    below = int((value[:, -1] < 100).sum())
    p = below / n
    dd = 100 * (value / np.maximum.accumulate(value, axis=1) - 1).min(axis=1)
    deep = dd <= -20 + 1e-10
    return dict(
        paths=n,
        terminal=q[:, -1].tolist(),
        losses=below,
        loss_pct=100 * p,
        mc_se_pp=100 * float(np.sqrt(p * (1 - p) / n)),
        median_max_drawdown_pct=float(np.median(dd)),
        drawdown_20=int(deep.sum()),
        drawdown_20_and_no_end_loss=int((deep & (value[:, -1] >= 100)).sum()),
    ), q


def simulate(returns, block):
    days = indices(len(returns), block)
    check(np.array_equal(days, indices(len(returns), block)), "repeat_seed")
    paths = wealth(returns, days)
    residual = audit(returns, days, paths)
    result, q = describe(paths)
    result.update(
        block=block,
        valid_starts=len(returns) - block + 1,
        blocks_per_path=(HORIZON + block - 1) // block,
        last_block_used=(HORIZON - 1) % block + 1,
        schedule_sha256=sha256(days.astype("<i8").tobytes()).hexdigest(),
        max_check_error=residual,
        checked_closes=int(days.size),
    )
    return result, q


def run(r):
    dates = db.inputs(r)
    r["stage"] = "verify_database"
    db.verify(duckdb, db.DB, dates, r)
    r["stage"] = "joint_history"
    with duckdb.connect(str(db.DB), read_only=True) as con:
        raw = con.sql(
            "SELECT trade_date,industry,return_decimal FROM study_returns ORDER BY 1,2"
        ).df()
    panel = raw.pivot(index="trade_date", columns="industry", values="return_decimal")[
        performance.CODES
    ]
    panel.index = panel.index.strftime("%Y-%m-%d")
    _, resets = baseline.series(panel, [str(d) for d in dates])
    check(
        panel.shape == (6539, 10)
        and resets == 311
        and panel.index[0] == "2000-01-03"
        and panel.index[-1] == "2025-12-31",
        "sample",
    )
    r.update(
        sample=[panel.index[0], panel.index[-1]],
        seed=SEED,
        generator="PCG64 / spawn_key=(block,)",
        horizon=HORIZON,
        reset=RESET,
        effective_resets=(HORIZON - 1) // RESET,
        scenarios=[],
    )
    fans = []
    for block in BLOCKS:
        r["stage"] = f"block_{block}"
        result, q = simulate(panel.to_numpy(dtype=float), block)
        r["scenarios"].append(result)
        fans.append(q)
    a, b = r["scenarios"]
    r["loss_difference_pp"] = b["loss_pct"] - a["loss_pct"]
    r["difference_mc_se_pp"] = float(np.hypot(a["mc_se_pp"], b["mc_se_pp"]))
    return fans
