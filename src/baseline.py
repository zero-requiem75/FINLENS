"""Validation only. All dates denote trading sessions in the verified calendar."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import duckdb
import numpy as np
import pandas as pd
import performance
import database as db
from database import check

SCALE = 100 * np.sqrt(252)
HORIZON = 5
HISTORY = 63


def series(panel, calendar):
    dates = panel.index
    check(dates.is_unique and dates.is_monotonic_increasing and
          dates.tolist() == list(calendar), 'session_gap_or_order')
    check(list(panel.columns) == performance.CODES and
          np.isfinite(panel.values).all(), 'industry_panel')
    path, resets = performance.basket(dates.tolist(), panel.to_numpy())
    check(np.isfinite(path).all() and (path > 0).all(), 'basket_values')
    daily = path[1:] / path[:-1] - 1
    # Check drifting weights independently, starting each month with equal sleeves.
    gross = (1 + panel).groupby(dates.str[:7]).cumprod().mean(axis=1)
    prior = gross.groupby(dates.str[:7]).shift(fill_value=1)
    check(np.allclose(daily, gross / prior - 1, atol=1e-12, rtol=0), 'monthly_drift')
    return pd.Series(daily, index=dates, name='ret'), resets


def windows(daily):
    check(len(daily) >= HISTORY + HORIZON and daily.index.is_unique and
          daily.index.is_monotonic_increasing and np.isfinite(daily).all(), 'daily_input')
    # Shift a completed trailing statistic back only for the outcome.
    risk = daily.rolling(HORIZON).std(ddof=1) * SCALE
    dates = daily.index.to_series()
    rows = pd.DataFrame(dict(prediction=risk, risk21=daily.rolling(21).std(ddof=1)*SCALE,
                             target=risk.shift(-HORIZON), outcome_start=dates.shift(-1),
                             outcome_end=dates.shift(-HORIZON))).iloc[HISTORY-1:-HORIZON].copy()
    check(not rows.isna().any().any(), 'incomplete_window')
    return rows


def crosscheck(daily, rows):
    with duckdb.connect() as con:
        con.register('daily_basket', daily.rename('ret').rename_axis('trade_date').reset_index())
        ref = con.sql((db.SQL/'baseline_21.sql').read_text()).df().set_index('trade_date')
    check(rows.index.equals(ref.index) and rows.outcome_end.equals(ref.outcome_end)
          and np.allclose(rows[['prediction','target']], ref[['prediction','target']],
                          atol=1e-7, rtol=0), 'sql_windows')


def split(rows, year):
    cutoff = f'{year}-01-01'
    earlier = rows.loc[rows.index < cutoff]
    train = earlier.loc[earlier.outcome_end < cutoff]
    valid = rows.loc[rows.index.str[:4] == str(year)].copy()
    check(len(earlier)-len(train) == HORIZON and len(train) and len(valid)
          and train.outcome_end.max() < valid.index.min(), 'boundary_purge')
    median = float(train.risk21.median())
    valid['calm'] = valid.risk21 <= median
    valid['error'] = (valid.prediction - valid.target).abs()
    return train, valid, median


def score(rows):
    return dict(n=len(rows), mae_pp=float(rows.error.mean()) if len(rows) else None)


def evaluate(rows):
    check(rows.outcome_end.max() < '2020-01-01', 'holdout_boundary')
    folds, pieces = {}, []
    for year in range(2015, 2020):
        train, valid, median = split(rows, year)
        folds[year] = dict(training_eligible=len(train), purged=HORIZON,
                           median21_pct=median, **score(valid))
        pieces.append(valid)
    valid = pd.concat(pieces)
    check(valid.index.equals(rows.index[rows.index >= '2015-01-01']), 'validation_coverage')
    sparse = valid.iloc[::HORIZON]
    check((sparse.outcome_end.to_numpy()[:-1] < sparse.outcome_start.to_numpy()[1:]).all(),
          'overlap')
    return dict(annual=folds, pooled=score(valid), every_fifth=score(sparse),
                calm=score(valid[valid.calm]), turbulent=score(valid[~valid.calm]))


def run(report):
    report.update(duckdb=duckdb.__version__, numpy=np.__version__, pandas=pd.__version__)
    dates = db.inputs(report)
    report['stage'] = 'verify_database'
    db.verify(duckdb, db.DB, dates, report)
    report['stage'] = 'development_panel'
    with duckdb.connect(str(db.DB), read_only=True) as con:
        raw = con.sql("""SELECT trade_date, industry, return_decimal FROM study_returns
                         WHERE trade_date < DATE '2020-01-01' ORDER BY 1,2""").df()
    panel = raw.pivot(index='trade_date', columns='industry', values='return_decimal')
    panel.index = panel.index.strftime('%Y-%m-%d')
    check(set(panel.columns) == set(performance.CODES), 'industry_set')
    daily, resets = series(panel[performance.CODES], [str(d) for d in dates if d.year < 2020])
    check(resets == 239, 'month_count')
    report['stage'] = 'alignment'
    rows = windows(daily)
    crosscheck(daily, rows)
    report.update(development_sessions=len(daily), resets=resets, eligible=len(rows),
                  warmup=HISTORY-1, incomplete=HORIZON)
    report['stage'] = 'annual_validation'
    report['scores'] = evaluate(rows)
    return daily, rows  # Reuse the verified, pre-2020 panel in downstream experiments.
