"""Synthetic sign, isolation, integrity and window-selection checks."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import explain as e
from database import check,CheckFailed
import numpy as np
import pandas as pd


def verify():
    p=e.f.protocol()
    rng=np.random.default_rng(42)
    train=pd.DataFrame(rng.uniform(1,8,(350,3)),columns=e.FEATURES)
    train['target']=10+train.prediction*2-train.risk21
    train['outcome_end']='2019-12-31'
    x=pd.DataFrame([[1.,2.,1.],[5.,6.,6.]],index=['2020-01-02','2020-01-03'],columns=e.FEATURES)
    raw,parts,meta=e.components(train,x,p['xgb_params'])
    check(np.allclose(meta['slopes'],[2,-1,0]) and np.allclose(raw['linear'],[10,14]),'known_model')
    check(np.allclose(parts['linear'][:,3],0) and parts['linear'][0,1]<0
          and parts['linear'][0,2]>0, 'centred_sign')
    e.validate(raw,parts,raw)
    altered=x.copy()
    altered.iloc[1]=100
    _,second,_=e.components(train,altered,p['xgb_params'])
    for k in e.MODELS:
        check(np.allclose(parts[k][0],second[k][0]),'later_features')
    for code,action in [('future_training_label',lambda:e.components(train.assign(outcome_end=x.index[0]),x,p['xgb_params'])),
                        ('replay_linear',lambda:e.validate(raw,parts,dict(raw,linear=raw['linear']+1))),
                        ('additivity_xgboost',lambda:e.validate(raw,dict(parts,xgboost=parts['xgboost']+1),raw))]:
        try:
            action()
        except CheckFailed as exc:
            check(str(exc)==code,'unexpected_guard')
        else:
            raise AssertionError(code)
    sample=pd.DataFrame(dict(outcome_start=[1,5,6],outcome_end=[5,9,10],linear=[5,5,3],target=[0,0,0]))
    check(e.separate(sample,'linear')==[0,2],'overlap_or_tie')


if __name__=='__main__':
    verify()
    print('Explanation tests passed.')
