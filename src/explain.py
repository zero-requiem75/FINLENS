"""Post-evaluation explanations. No inputs from future outcomes enter the attributions."""
from pathlib import Path
import sys,json
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd
import duckdb
import final_eval as f
import database as db
from database import check

SAVED = db.ROOT/'reports/final_24'
FEATURES = f.linear.FEATURES
KEYS = ['base','s5','s21','s63']
MODELS = ['linear','xgboost']


def components(train, x, params):
    check(list(x.columns)==FEATURES and train.outcome_end.max()<x.index.min(), 'future_training_label')
    a = train[FEATURES].to_numpy()
    z = x.to_numpy()
    y = train.target.to_numpy()
    ols = f.linear.LinearRegression().fit(a,y)
    center = a.mean(axis=0)
    base = float(ols.intercept_ + center @ ols.coef_)
    lin = np.column_stack((np.full(len(z),base), (z-center)*ols.coef_))
    model = f.boost.xgb.XGBRegressor(**params).fit(a.astype('float32'),y)
    dx = f.boost.xgb.DMatrix(z.astype('float32'),nthread=1)
    tree = model.get_booster().predict(dx,pred_contribs=True,approx_contribs=False)
    check(tree.shape==(len(z),4) and np.isfinite(tree).all() and
          np.ptp(tree[:,-1])<1e-5, 'shap_shape')
    parts = dict(linear=lin,xgboost=tree[:,[3,0,1,2]].astype(float))
    raw = dict(linear=ols.predict(z),xgboost=model.predict(z.astype('float32')).astype(float))
    meta = dict(intercept=float(ols.intercept_),slopes=ols.coef_.tolist(),
                training_means=center.tolist(),linear_base=base,tree_base=float(tree[0,-1]))
    return raw,parts,meta


def validate(raw, parts, saved):
    result = {}
    for k in MODELS:
        err = float(np.abs(parts[k].sum(axis=1)-raw[k]).max())
        check(err <= (1e-8 if k=='linear' else 1e-4),'additivity_'+k)
        check(np.allclose(np.maximum(raw[k],0),saved[k],atol=1e-6,rtol=0),'replay_'+k)
        check((raw[k]>=0).all(),'unexpected_clipping')
        result[k]=err
    return result


def separate(data, key, count=5):
    """Greedy, largest absolute error first, earliest date for exact ties."""
    order = (data[key]-data.target).abs().sort_values(ascending=False,kind='stable')
    chosen=[]
    for date in order.index:
        a,b = data.at[date,'outcome_start'],data.at[date,'outcome_end']
        if all(b<data.at[t,'outcome_start'] or a>data.at[t,'outcome_end'] for t in chosen):
            chosen.append(date)
        if len(chosen)==count:
            break
    return chosen


def stats(data):
    result={}
    for k in f.MODELS:
        diff=data[k]-data.target
        result[k]=dict(mae=float(diff.abs().mean()),bias=float(diff.mean()),
                       under=int((diff<0).sum()),p95=float(diff.abs().quantile(.95)),
                       worst=float(diff.abs().max()))
        if k in MODELS:
            result[k]['mean_abs_pp']=data[[k+'_'+v for v in KEYS[1:]]].abs().mean().tolist()
    return dict(n=len(data),models=result)


def verify_saved(saved,rows):
    expected = rows.loc['2020-01-01':]
    check(saved.index.is_unique and saved.index.equals(expected.index) and len(saved)==1503,
          'saved_origins')
    for key in ['outcome_start','outcome_end']:
        check(saved[key].equals(expected[key]),'saved_'+key)
    for name,field in [('baseline','prediction'),('risk21','risk21'),('risk63','risk63'),('target','target')]:
        check(np.allclose(saved[name],expected[field],atol=1e-8,rtol=0),'saved_'+name)


def run(r):
    r['stage']='frozen_inputs'
    p=f.protocol()
    old=json.loads((SAVED/'checks.json').read_text(encoding='utf8'))
    check(old['milestone']=='2.4' and old['status']=='PASS' and old['protocol_sha256']==f.LOCK
          and old['private_roundtrip']=='PASS','prior_status')
    check(f.digest(db.SRC/'final_eval.py')==old['code_sha256_lf']['src/final_eval.py'],'evaluator_changed')
    r['protocol_sha256']=f.LOCK
    path=SAVED/'predictions.parquet'
    r['stage']='private_predictions'
    before=db.sha(path)
    with duckdb.connect() as con:
        saved=con.read_parquet(str(path)).order('origin').df().set_index('origin')
    dates=db.inputs(r)
    r['stage']='verify_database'
    db.verify(duckdb,db.DB,dates,r)
    with duckdb.connect(str(db.DB),read_only=True) as con:
        raw=con.sql('SELECT trade_date,industry,return_decimal FROM study_returns ORDER BY 1,2').df()
    panel=raw.pivot(index='trade_date',columns='industry',values='return_decimal')[f.b.performance.CODES]
    panel.index=panel.index.strftime('%Y-%m-%d')
    daily,resets=f.b.series(panel,[str(d) for d in dates])
    r['stage']='match_windows'
    rows=f.windows(daily)
    verify_saved(saved,rows)
    check(resets==311,'basket_resets')
    annual={}
    pieces=[]
    for year in p['test_years']:
        r['stage']='explain_'+str(year)
        train,test,median=f.b.split(rows,year)
        local=saved.loc[test.index].copy()
        check(local.calm.equals(test.calm),'regime')
        raw,parts,meta=components(train,test[FEATURES],p['xgb_params'])
        residual=validate(raw,parts,local)
        for k in MODELS:
            local[[k+'_'+v for v in KEYS]]=parts[k]
        pieces.append(local)
        annual[str(year)]=dict(**stats(local),**meta,max_residual=residual,train_n=len(train))
    data=pd.concat(pieces)
    r['stage']='reconcile_scores'
    r['annual']=annual
    shock=data.loc['2020-02-01':'2020-04-30']
    r['groups']={key:stats(g) for key,g in dict(pooled=data,calm=data[data.calm],
                 turbulent=data[~data.calm],feb_apr_2020=shock).items()}
    for key,group in {**annual,**r['groups']}.items():
        ref=old['annual'][key] if key in annual else old['scores'][key]
        check(group['n']==ref['n'] and all(abs(group['models'][k]['mae']-ref['mae_pp'][k])<1e-8
              for k in f.MODELS),'prior_mae_'+key)
    check(before==db.sha(path),'predictions_changed')
    r['reconstructed']=len(data)*2
    r['max_residual_pp']={k:max(v['max_residual'][k] for v in annual.values()) for k in MODELS}
    return data


def explorer(frame,r):
    payload=dict(rows=frame.rename_axis('origin').reset_index().to_dict('records'),
                 annual=r['annual'],groups=r['groups'])
    template=(db.SRC/'explain.html').read_text(encoding='utf8')
    check(template.count('__LOCAL_EXPLANATIONS__')==1,'template')
    return template.replace('__LOCAL_EXPLANATIONS__',json.dumps(payload,allow_nan=False).replace('<',r'\u003c'))
