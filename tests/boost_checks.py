"""Synthetic tests for the order of fitting, selection and scoring."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
import boost as m
import pandas as pd
import numpy as np
from database import check, CheckFailed


def verify():
    check(m.select([],2015)==(m.DEFAULT,0,{}),'first_year')
    table = pd.DataFrame(1., index=['2015-11-03','2015-12-31'],columns=list(m.GRID))
    table['outcome_end'] = ['2015-11-10','2016-01-08']
    table.loc['2015-12-31',m.DEFAULT] = 10000
    choice, n, _ = m.select([table],2016)
    check(n==1 and choice==m.DEFAULT,'ignore_unfinished_and_break_tie')
    table.loc['2015-11-03','d3_n120'] = .2
    check(m.select([table],2016)[0]=='d3_n120','prior_only')
    try:
        m.select([table],2015)
    except CheckFailed as e:
        check(str(e)=='selection_order','wrong_guard')
    else:
        raise AssertionError('current fold accepted')
    # Changing all later returns must leave the first prediction unaltered.
    daily = pd.Series(np.random.default_rng(13).normal(0,.01,450),
                      index=pd.bdate_range('2014-01-01',periods=450).strftime('%Y-%m-%d'))
    def fold(x):
        return m.linear.b.split(m.linear.features(x,m.linear.b.windows(x)),2015)[:2]
    train, valid = fold(daily)
    prediction = m.predict(train, valid, m.DEFAULT)[0]
    altered = daily.copy()
    altered.iloc[daily.index.get_loc(valid.index[0])+1:] *= 4
    train2, valid2 = fold(altered)
    check(train.equals(train2) and valid2.target.iloc[0]!=valid.target.iloc[0]
          and prediction[0]==m.predict(train2,valid2,m.DEFAULT)[0][0], 'future_shock')
    check(np.array_equal(prediction, m.predict(train,valid.assign(target=999),m.DEFAULT)[0]),
          'validation_target_used')
    try:
        m.evaluate(valid.assign(outcome_end='2020-01-02'))
    except CheckFailed as e:
        check(str(e)=='holdout_boundary','wrong_guard')
    else:
        raise AssertionError('holdout included')
    tie = pd.DataFrame({'error':[1.], 'linear_error':[1.], 'boost_error':[2.]})
    check(m.compare(tie)['winners']==['baseline','linear'],'tie_reporting')


if __name__ == '__main__':
    verify()
    print('Boosting tests passed.')
