"""Synthetic tests, independent of the private source archives."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
import baseline as b
from database import check, CheckFailed
import numpy as np
import pandas as pd


def verify():
    b.performance.tests()
    dates = pd.bdate_range('2014-08-01', periods=155).strftime('%Y-%m-%d')
    x = pd.Series(np.zeros(len(dates)), index=dates)
    x.iloc[58:68] = np.array([0, 0, 0, 0, 5, 1, 2, 3, 4, 5])/100
    rows = b.windows(x)
    b.crosscheck(x, rows)
    first = rows.iloc[0]
    check(rows.index[0] == dates[62] and rows.index[-1] == dates[-6] and
          first.outcome_start == dates[63] and first.outcome_end == dates[67], 'edges')
    check(np.isclose(first.prediction, np.sqrt(5*252)) and
          np.isclose(first.target, np.sqrt(2.5*252)), 'hand_calculation')
    altered = x.copy()
    altered.iloc[63:] = 0
    changed = b.windows(altered).iloc[0]
    check(changed.prediction == first.prediction and changed.risk21 == first.risk21
          and changed.target < 1e-6, 'future_shock')
    train, valid, threshold = b.split(rows, 2015)
    check(train.outcome_end.max() == '2014-12-31' and valid.index.min() == '2015-01-01',
          'synthetic_boundary')
    rows.loc[valid.index,'risk21'] = 999
    check(b.split(rows, 2015)[2] == threshold, 'training_only')
    panel = pd.DataFrame(np.zeros((len(x),10)), columns=b.performance.CODES, index=dates)
    for bad in (panel.drop(dates[71]), panel.iloc[::-1], pd.concat([panel,panel.iloc[-1:]]),
                panel.mask(panel.index.to_series() == dates[67], axis=0)):
        try:
            b.series(bad, dates)
        except CheckFailed:
            continue
        raise AssertionError('invalid panel accepted')
    try:
        b.evaluate(b.windows(x.rename(index={dates[-1]:'2020-01-02'})))
    except CheckFailed as error:
        check(str(error)=='holdout_boundary', 'wrong_guard')
    else:
        raise AssertionError('holdout accepted')


if __name__ == '__main__':
    verify()
    print('Baseline tests passed.')
