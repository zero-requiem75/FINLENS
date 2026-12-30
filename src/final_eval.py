"""Locked 2020–2025 walk-forward evaluation. No tuning or validation-guard changes."""
from pathlib import Path
import sys, hashlib, json
sys.path.insert(0, str(Path(__file__).resolve().parent))
import duckdb
import numpy as np
import pandas as pd
import database as db
from database import check
import baseline as b
import linear
import boost

LOCK = '22715318b62b62e3fc3c2fefbf779ceddb5f0ee6bab77ffb8f8bf80a9191db80'
MODELS = ['baseline','linear','xgboost']
PAIRS = {'linear_minus_baseline':(1,0), 'xgboost_minus_baseline':(2,0),
         'xgboost_minus_linear':(2,1)}


def digest(path):
    return hashlib.sha256(path.read_bytes().replace(b'\r\n', b'\n')).hexdigest()


def protocol(root=db.ROOT):
    path = root/'protocols/final_24.json'
    check(digest(path)==LOCK, 'protocol_changed')
    p = json.loads(path.read_text(encoding='utf-8'))
    for name, expected in p['sha256_lf'].items():
        check(digest(root/name)==expected, 'frozen_input_changed_'+name)
    check({**boost.FIXED, **boost.GRID[p['xgb_key']]} == p['xgb_params']
          and linear.FEATURES==['prediction','risk21','risk63']
          and boost.xgb.__version__=='3.0.4', 'frozen_settings')
    return p


def windows(daily):
    rows = b.windows(daily)
    b.crosscheck(daily,rows)
    rows['risk63'] = daily.rolling(63).std(ddof=1)*b.SCALE
    v = np.lib.stride_tricks.sliding_window_view(daily.to_numpy(),68)
    for key,start,end in [('prediction',58,63),('risk21',42,63),('risk63',0,63),('target',63,68)]:
        check(np.allclose(rows[key], v[:, start:end].std(axis=1,ddof=1)*b.SCALE,
                          atol=1e-7,rtol=0), 'alignment_'+key)
    check(rows.index.equals(daily.index[62:-5]) and
          rows.outcome_start.tolist()==daily.index[63:-4].tolist() and
          rows.outcome_end.tolist()==daily.index[67:].tolist(), 'session_alignment')
    return rows


def fold(rows, year, p):
    check(year in p['test_years'], 'unexpected_year')
    train, test, median = b.split(rows, year)
    cutoff = f'{year}-01-01'
    check(train.index.max()<cutoff and train.outcome_end.max()<cutoff and
          (test.outcome_start>test.index).all(), 'fold_boundary')
    # Predictors receive only the three known inputs for the test year.
    x = test[linear.FEATURES]
    test['baseline'] = test.prediction
    test['linear'], ols = linear.fit_predict(train, x)
    test['xgboost'], _, clipped = boost.predict(train, x, p['xgb_key'])
    return test, dict(train_n=len(train), purged=5, threshold_pct=median,
                      ols=ols, xgb_clipped=clipped)


def errors(df):
    out = df[MODELS].to_numpy()-df.target.to_numpy()[:,None]
    check(len(df)>0 and np.isfinite(out).all() and (df[MODELS].values>=0).all(), 'paired_predictions')
    return out


def summary(df):
    err = errors(df)
    mae = dict(zip(MODELS,np.abs(err).mean(axis=0).tolist()))
    return dict(n=len(df),mae_pp=mae,bias_pp=dict(zip(MODELS,err.mean(axis=0).tolist())),
                winners=[name for name,v in mae.items() if v<=min(mae.values())+1e-9])


def intervals(loss,p):
    """Paired circular blocks. Precompute sums of all possible blocks for speed."""
    n = len(loss)
    diff = np.column_stack([loss[:,i]-loss[:,j] for i,j in PAIRS.values()])
    result = {}
    for size in p['block_sizes']:
        check(0<size<=n, 'block_length')
        rng = np.random.default_rng(p['seed'])
        whole, tail = divmod(n,size)
        starts = rng.integers(n,size=(p['draws'],whole+int(tail>0)))
        prefix = np.vstack([np.zeros(diff.shape[1]), np.cumsum(np.vstack([diff,diff[:size]]),axis=0)])
        boot = np.empty((p['draws'],diff.shape[1]))
        for first in range(0,p['draws'],100):
            batch = starts[first:first+100]
            idx = batch[:,:whole]
            total = (prefix[idx+size]-prefix[idx]).sum(axis=1)
            if tail:
                last = batch[:,-1]
                total += prefix[last+tail]-prefix[last]
            boot[first:first+len(batch)] = total/n
        bounds = np.percentile(boot,p['percentiles'],axis=0)
        result[str(size)] = {k:dict(delta_pp=float(diff[:,j].mean()),
                                    low_pp=float(bounds[0,j]),high_pp=float(bounds[1,j]))
                             for j,k in enumerate(PAIRS)}
    return result


def run(r):
    r['stage'] = 'protocol_check'
    p = protocol()
    r.update(protocol_sha256=LOCK, xgb_key=p['xgb_key'])
    dates = db.inputs(r)
    r['stage'] = 'verified_database'
    db.verify(duckdb,db.DB,dates,r)
    with duckdb.connect(str(db.DB), read_only=True) as con:
        raw = con.sql('SELECT trade_date,industry,return_decimal FROM study_returns ORDER BY 1,2').df()
    panel = raw.pivot(index='trade_date',columns='industry',values='return_decimal')[b.performance.CODES]
    panel.index = panel.index.strftime('%Y-%m-%d')
    r['stage'] = 'continuous_windows'
    daily, resets = b.series(panel, [str(d) for d in dates])
    check(resets==311 and len(daily)==6539,'coverage')
    rows = windows(daily)
    r['stage'] = 'annual_refits'
    pieces, annual = [], {}
    for year in p['test_years']:
        test, detail = fold(rows, year, p)
        annual[str(year)] = {**summary(test),**detail}
        pieces.append(test)
    full = pd.concat(pieces)
    check(full.index.equals(daily.index[daily.index>='2020-01-01'][:-5]) and
          full.index.is_unique and len(full)==1503 and full.outcome_end.max()=='2025-12-31',
          'test_coverage')
    sparse = full.iloc[::5]
    check((sparse.outcome_end.to_numpy()[:-1]<sparse.outcome_start.to_numpy()[1:]).all(),
          'overlap')
    r['annual'] = annual
    groups = dict(pooled=full, calm=full[full.calm], turbulent=full[~full.calm],
                  every_fifth=sparse, feb_apr_2020=full.loc['2020-02-01':'2020-04-30'],
                  years_2021_25=full.loc['2021-01-01':])
    r['scores'] = {name:summary(df) for name,df in groups.items()}
    r['stage'] = 'paired_bootstrap'
    r['intervals'] = intervals(np.abs(errors(full)),p)
    return full
