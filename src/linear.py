"""FINLENS 2.2. Ordinary least squares on expanding annual folds."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
import baseline as b
from database import check

FEATURES = ['prediction', 'risk21', 'risk63']  # prediction is trailing 5-day risk
YEARS = range(2015, 2020)


def features(daily, rows):
    check(daily.index.max() < '2020-01-01' and rows.outcome_end.max() < '2020-01-01',
          'holdout_boundary')
    check(rows.index.equals(daily.index[62:-5]) and
          rows.outcome_start.tolist() == daily.index[63:-4].tolist() and
          rows.outcome_end.tolist() == daily.index[67:].tolist(), 'origin_alignment')
    frame = rows.copy()
    frame['risk63'] = daily.rolling(63).std(ddof=1)*b.SCALE
    # Independent direct slices end at t. The five-day outcome starts at t+1.
    vectors = np.lib.stride_tricks.sliding_window_view(daily.to_numpy(), 68)
    for name, width in zip(FEATURES, (5, 21, 63), strict=True):
        expected = vectors[:, 63-width:63].std(axis=1, ddof=1)*b.SCALE
        check(np.allclose(frame[name], expected, rtol=0, atol=1e-7), 'window_'+name)
    check(np.allclose(frame.target, vectors[:, 63:].std(axis=1, ddof=1)*b.SCALE,
                      rtol=0, atol=1e-7), 'future_window')
    return frame


def fit_predict(train, valid):
    check(train.outcome_end.max() < valid.index.min(), 'label_overlap')
    x = train[FEATURES].to_numpy()
    y = train.target.to_numpy()
    future = valid[FEATURES].to_numpy()
    model = LinearRegression(fit_intercept=True).fit(x, y)
    raw = model.predict(future)
    # Compare with a separate design matrix containing an explicit intercept.
    beta, _, rank, _ = np.linalg.lstsq(np.column_stack((np.ones(len(x)), x)), y, rcond=None)
    check(rank == 4 and np.isfinite(raw).all() and
          np.allclose(raw, beta[0]+future @ beta[1:], rtol=1e-9, atol=1e-8), 'ols_check')
    detail = dict(intercept_pp=float(model.intercept_), weights_5_21_63=model.coef_.tolist(),
                  clipped=int((raw < 0).sum()))
    return np.maximum(raw, 0), detail


def compare(frame):
    base = float(frame.error.mean())
    linear = float(frame.linear_error.mean())
    check(len(frame) and np.isfinite([base, linear]).all(), 'invalid_scores')
    gap = base-linear
    return dict(n=len(frame), baseline_pp=base, linear_pp=linear,
                reduction_pp=gap, reduction_pct=100*gap/base if base else None,
                winner='tie' if abs(gap)<1e-9 else ('linear' if gap>0 else 'baseline'))


def evaluate(frame, reference):
    check(frame.outcome_end.max() < '2020-01-01', 'holdout_boundary')
    pieces, annual = [], {}
    for year in YEARS:
        train, valid, median = b.split(frame, year)
        valid['linear'], detail = fit_predict(train, valid)
        valid['linear_error'] = (valid.linear-valid.target).abs()
        annual[year] = dict(**compare(valid), **detail, training_eligible=len(train),
                            purged=5, median21_pct=median)
        pieces.append(valid)
    all_rows = pd.concat(pieces)
    check(all_rows.index.is_unique and all_rows.index.equals(frame.index[frame.index >= '2015']),
          'paired_dates')
    sparse = all_rows.iloc[::5]
    check((sparse.outcome_end.to_numpy()[:-1] < sparse.outcome_start.to_numpy()[1:]).all(),
          'sparse_overlap')
    result = dict(pooled=compare(all_rows), calm=compare(all_rows[all_rows.calm]),
                  turbulent=compare(all_rows[~all_rows.calm]), every_fifth=compare(sparse))
    for group, values in list(result.items())+list(annual.items()):
        ref = reference['annual'][group] if isinstance(group, int) else reference[group]
        check(values['n'] == ref['n'] and abs(values['baseline_pp']-ref['mae_pp']) < 1e-9,
              'paired_baseline')
    result['annual'] = annual
    return result


def run(report):
    daily, rows = b.run(report)
    report['stage'] = 'feature_alignment'
    frame = features(daily, rows)
    report['stage'] = 'walk_forward_ols'
    report['comparison'] = evaluate(frame, report.pop('scores'))
