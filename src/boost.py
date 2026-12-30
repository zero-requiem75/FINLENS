"""Milestone 2.3. Prequential model selection using completed validation labels."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd
import xgboost as xgb
import linear
from database import check

# This insertion order also breaks ties, favouring shallower then shorter models.
GRID = {f'd{d}_n{n}': dict(max_depth=d, n_estimators=n)
        for d in (2, 3) for n in (60, 120)}
DEFAULT = 'd2_n60'
FIXED = dict(objective='reg:squarederror', learning_rate=0.05, min_child_weight=20,
             subsample=1.0, colsample_bytree=1.0, reg_lambda=1.0, reg_alpha=0.0,
             max_bin=256, tree_method='hist', device='cpu', n_jobs=1, random_state=42)


def select(history, year):
    """Only previous out-of-fold errors for outcomes observable at the cutoff."""
    if not history:
        check(year == 2015, 'missing_selection_history')
        return DEFAULT, 0, {}
    past = pd.concat(history)
    cutoff = f'{year}-01-01'
    check(past.index.is_unique and past.index.is_monotonic_increasing
          and past.index.max() < cutoff, 'selection_order')
    complete = past.loc[past.outcome_end < cutoff, list(GRID)]
    check(len(complete) and np.isfinite(complete.to_numpy()).all(), 'selection_errors')
    scores = {k:float(complete[k].mean()) for k in GRID}
    choice = next(k for k in GRID if scores[k] <= min(scores.values()) + 1e-9)
    return choice, len(complete), scores


def predict(train, valid, key):
    check(train.outcome_end.max() < valid.index.min(), 'training_overlap')
    x = train[linear.FEATURES].to_numpy(dtype=np.float32)
    y = train.target.to_numpy()
    z = valid[linear.FEATURES].to_numpy(dtype=np.float32)
    model = xgb.XGBRegressor(**FIXED, **GRID[key])
    model.fit(x, y)
    raw = model.predict(z).astype(float)
    fitted = model.predict(x).astype(float).clip(min=0)
    check(np.isfinite(raw).all() and np.isfinite(fitted).all(), 'finite_predictions')
    return raw.clip(min=0), float(np.abs(y-fitted).mean()), int((raw < 0).sum())


def compare(frame):
    errors = dict(baseline='error', linear='linear_error', xgboost='boost_error')
    check(len(frame)>0 and np.isfinite(frame[list(errors.values())].values).all(), 'paired_errors')
    scores = {k:float(frame[v].mean()) for k,v in errors.items()}
    winners = [k for k,v in scores.items() if v <= min(scores.values())+1e-9]
    return dict(n=len(frame), mae_pp=scores, winners=winners,
                xgb_minus_linear_pp=scores['xgboost']-scores['linear'])


def evaluate(frame):
    check(frame.index.is_unique and frame.index.is_monotonic_increasing and
          frame.index.max() < '2020-01-01' and frame.outcome_end.max() < '2020-01-01',
          'holdout_boundary')
    history, pieces, annual = [], [], {}
    for year in linear.YEARS:
        key, n, prior = select(history, year)
        train, valid, median = linear.b.split(frame, year)
        check(n == len(train.loc[train.index >= '2015-01-01']), 'selection_coverage')
        valid['linear'], _ = linear.fit_predict(train, valid)
        valid['linear_error'] = (valid.linear-valid.target).abs()
        errors = valid[['outcome_end']].copy()
        candidates = {}
        for name in GRID:
            prediction, training, clipped = predict(train, valid, name)
            errors[name] = np.abs(prediction-valid.target.to_numpy())
            test = float(errors[name].mean())
            candidates[name] = dict(train_pp=training, validation_pp=test,
                                    validation_minus_train_pp=test-training, clipped=clipped)
        valid['boost_error'] = errors[key]
        annual[year] = dict(**compare(valid), selected=key, tuning_n=n,
                            prior_mae_pp=prior, candidates=candidates,
                            training_n=len(train), purged=5, threshold_pct=median)
        history.append(errors)
        pieces.append(valid)
    full = pd.concat(pieces)
    check(full.index.equals(frame.index[frame.index >= '2015-01-01']), 'paired_dates')
    sparse = full.iloc[::5]
    check((sparse.outcome_end.to_numpy()[:-1] < sparse.outcome_start.to_numpy()[1:]).all(),
          'nonoverlap')
    candidate, n, pooled = select(history, 2020)
    check(n == len(full), 'incomplete_selection')
    return dict(annual=annual, pooled=compare(full), every_fifth=compare(sparse),
                calm=compare(full[full.calm]), turbulent=compare(full[~full.calm]),
                tuning_only=dict(preferred=candidate, n=n, fixed_candidate_mae_pp=pooled))


def run(r):
    r.update(xgboost=xgb.__version__, grid=GRID, fixed=FIXED, first_year=DEFAULT)
    daily, rows = linear.b.run(r)
    r['stage'] = 'window_and_linear_checks'
    frame = linear.features(daily, rows)
    r['linear_reference'] = linear.evaluate(frame, r.pop('scores'))
    r['stage'] = 'walk_forward_boosting'
    r['comparison'] = evaluate(frame)
    for key in [*linear.YEARS, 'pooled','every_fifth','calm','turbulent']:
        def get(group):
            return group['annual'][key] if isinstance(key,int) else group[key]
        actual, prior = get(r['comparison']), get(r['linear_reference'])
        check(actual['n']==prior['n'] and all(abs(actual['mae_pp'][model]-prior[model+'_pp'])<1e-9
              for model in ('baseline','linear')), 'prior_scores')
