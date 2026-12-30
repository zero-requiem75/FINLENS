"""Synthetic regression and timing checks. No market files required."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
import linear as m
from database import check, CheckFailed
import numpy as np
import pandas as pd


def reject(fn, code):
    try:
        fn()
    except CheckFailed as exc:
        check(str(exc)==code, 'unexpected_guard')
    else:
        raise AssertionError('guard failed')


def verify():
    # Known linear relationship with independent predictors and a negative extrapolation.
    x = np.array([[1,1,1], [2,1,1], [1,2,1], [1,1,2], [2,2,2]], dtype=float)
    train = pd.DataFrame(x, columns=m.FEATURES)
    train['target'] = 3 + x @ [2, 1, -2]
    train['outcome_end'] = '2014-12-31'
    valid = pd.DataFrame([[2,3,1],[1,1,5]], columns=m.FEATURES,
                         index=['2015-01-02','2015-01-05'])
    prediction, detail = m.fit_predict(train, valid)
    check(np.allclose(prediction,[8,0]) and detail['clipped']==1 and
          np.allclose(detail['weights_5_21_63'],[2,1,-2]), 'known_coefficients')
    reject(lambda: m.fit_predict(train.assign(outcome_end='2015-01-02'),valid),
           'label_overlap')

    daily = pd.Series(np.random.default_rng(42).normal(0,.01,400),
                      index=pd.bdate_range('2014-01-01', periods=400).strftime('%Y-%m-%d'))
    def make(x):
        return m.features(x, m.b.windows(x))
    rows = make(daily)
    history, test, _ = m.b.split(rows, 2015)
    i = daily.index.get_loc(test.index[0])
    shocked = daily.copy()
    shocked.iloc[i+1] += .30
    history2, test2, _ = m.b.split(make(shocked), 2015)
    check(history.equals(history2) and test.target.iloc[0] != test2.target.iloc[0]
          and test[m.FEATURES].iloc[0].equals(test2[m.FEATURES].iloc[0])
          and np.isclose(m.fit_predict(history,test)[0][0],
                         m.fit_predict(history2,test2)[0][0]), 'future_shock')
    poison = rows.copy()
    poison.loc[poison.index[i-62-5:i-62], 'target'] = 999
    check(m.b.split(poison, 2015)[0].equals(history), 'purge_mutation')
    reject(lambda: make(daily.rename(index={daily.index[-1]:'2020-01-02'})), 'holdout_boundary')
    reject(lambda: m.features(daily,rows.assign(risk21=rows.risk21.shift(-1))), 'window_risk21')
    for a, b, label in [(1,2,'baseline'), (2,1,'linear'), (1,1,'tie')]:
        check(m.compare(pd.DataFrame(dict(error=[a], linear_error=[b])))['winner']==label,
              'winner_logic')


if __name__ == '__main__':
    verify()
    print('Linear regression tests passed.')
