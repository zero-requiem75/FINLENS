"""Run without private data. A direct resampler checks the efficient block sums."""
from pathlib import Path
import sys, tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import final_eval as m
import numpy as np
import pandas as pd
from database import check, CheckFailed


def verify():
    p = m.protocol()
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/'protocols'
        path.mkdir()
        (path/'final_24.json').write_text('{}')
        try:
            m.protocol(Path(tmp))
        except CheckFailed as exc:
            check(str(exc)=='protocol_changed','wrong_guard')
        else:
            raise AssertionError('modified protocol accepted')
    daily = pd.Series(np.random.default_rng(123).normal(0,.01,530),
                      index=pd.bdate_range('2019-01-01',periods=530).strftime('%Y-%m-%d'))
    rows = m.windows(daily)
    test, info = m.fold(rows,2020,p)
    poisoned = rows.copy()
    poisoned.loc[poisoned.outcome_end>='2020-01-01','target'] = 777
    again, info2 = m.fold(poisoned,2020,p)
    check(info==info2 and test[m.MODELS].equals(again[m.MODELS]),'target_leakage')
    altered = daily.copy()
    altered.loc[altered.index>test.index[0]] *= 3
    shock, _ = m.fold(m.windows(altered),2020,p)
    check(test.target.iloc[0]!=shock.target.iloc[0] and
          test[m.MODELS].iloc[0].equals(shock[m.MODELS].iloc[0]),'future_return_leakage')
    loss = np.random.default_rng(13).random((21,3))
    q = dict(p,draws=101,block_sizes=[4,7])
    for size, result in m.intervals(loss,q).items():
        size = int(size)
        starts = np.random.default_rng(q['seed']).integers(21,size=(101,(21+size-1)//size))
        sample = ((starts[:,:,None]+np.arange(size))%21).reshape(101,-1)[:,:21]
        for name,(i,j) in m.PAIRS.items():
            v = result[name]
            direct = (loss[:,i]-loss[:,j])[sample].mean(axis=1)
            check(np.allclose(np.percentile(direct,q['percentiles']),[v['low_pp'],v['high_pp']],
                              rtol=0,atol=1e-12),'bootstrap_mismatch')
    check(m.summary(test.assign(baseline=1.,linear=1.,xgboost=1.))['winners']==m.MODELS,'tie')


if __name__=='__main__':
    verify()
    print('Final protocol tests passed.')
