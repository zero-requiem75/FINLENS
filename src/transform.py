"""Source validation and lossless conversion to a long-format daily table."""
import hashlib
import json
import re
from pathlib import Path
import duckdb
import numpy as np
import pandas as pd
from audit import IND, REF, NAMES, archive, block, require

def read_verified(raw, report):
    stamp = (raw/'latest_verified.txt').read_text().strip()
    require(re.fullmatch(r'[0-9]{8}T[0-9]{12}Z', stamp), 'snapshot_id')
    folder = raw/stamp
    manifest = json.loads((folder/'manifest.json').read_text())
    require(manifest['status']=='PASS' and manifest['milestone']=='1.2', 'audit_status')
    sources = {}
    for name, filename in NAMES.items():
        report['stage'] = 'fingerprint_' + name
        data = (folder/(filename+'_CSV.zip')).read_bytes()
        sha = hashlib.sha256(data).hexdigest()
        require(sha == REF[name] == manifest['sources'][name]['sha256'], 'fingerprint_mismatch')
        vintage, sources[name] = archive(data)
        require(vintage == '202610', 'unexpected_vintage')
    report.update(source_run=stamp, vintage='202610', fingerprints=REF)
    report['stage'] = 'parse'
    # The monthly archive stays separate. Use the factor file only for dates.
    dates = list(block(sources['calendar'], None, 'Daily'))
    require(len(dates)==6539 and dates[0]=='20000103' and dates[-1]=='20251231', 'coverage')
    frames = []
    for name, code in [('Value','VW'),('Equal','EW')]:
        data = block(sources['daily'], name, 'Daily')
        require(list(data)==dates, 'calendar_mismatch')
        wide = pd.DataFrame.from_dict(data, orient='index', columns=IND)
        wide.index = pd.to_datetime(wide.index, format='%Y%m%d')
        # Turn ten industry columns into ten records per day per weighting.
        long = wide.rename_axis('trade_date').reset_index().melt(
            id_vars='trade_date', var_name='industry', value_name='return_pct')
        long['weighting'] = code
        long['return_decimal'] = long['return_pct'] / 100.0
        # Invert the reshape and compare each cell with the input, including its keys.
        rebuilt = long.pivot(index='trade_date', columns='industry', values='return_pct')
        require(rebuilt[IND].equals(wide), 'reshape_changed_values')
        frames.append(long)
    keys = ['trade_date','industry','weighting']
    df = pd.concat(frames, ignore_index=True)[keys+['return_pct','return_decimal']]
    require(not df.duplicated(keys).any() and not df.isna().any().any(), 'null_or_duplicate')
    arr = df.return_pct.to_numpy()
    require(np.isfinite(arr).all() and not np.isin(arr,[-99.99,-999]).any(), 'invalid_number')
    require(np.allclose(df.return_decimal*100, arr, rtol=0, atol=1e-10), 'units')
    return df

def parquet(df, path, build, report):
    with duckdb.connect(':memory:') as db:
        db.execute('SET threads=2')
        db.register('input_df',df)
        db.execute("""CREATE VIEW expected AS
          SELECT trade_date::DATE AS trade_date, industry, weighting, return_pct, return_decimal
          FROM input_df""")
        if build:
            report['stage']='write_candidate'
            db.sql('SELECT * FROM expected ORDER BY trade_date,industry,weighting').write_parquet(
                str(path),compression='zstd')
        report['stage']='verify_parquet'
        db.read_parquet(str(path)).create_view('saved')
        require(db.sql('DESCRIBE saved').fetchall()==db.sql('DESCRIBE expected').fetchall(), 'schema')
        diff = db.sql("""SELECT count(*) FROM (
            (SELECT * FROM saved EXCEPT ALL SELECT * FROM expected)
            UNION ALL
            (SELECT * FROM expected EXCEPT ALL SELECT * FROM saved))""").fetchone()[0]
        require(diff==0,'parquet_diff')
        total,keys,days,vw,ew,industries,first,last = db.sql("""
            SELECT count(*),count(DISTINCT (trade_date,industry,weighting)),
            count(DISTINCT trade_date),count(*) FILTER (WHERE weighting='VW'),
            count(*) FILTER (WHERE weighting='EW'), count(DISTINCT industry),
            min(trade_date),max(trade_date) FROM saved""").fetchone()
        require((total,keys,days,vw,ew,industries)==(130780,130780,6539,65390,65390,10),'row_counts')
        report.update(rows=total,duplicate_keys=total-keys,sessions=days,VW=vw,EW=ew,
                      industries=industries,first=str(first),last=str(last),roundtrip_diff=diff,
                      nulls=0,imputed=0,removed_in_window=0)
    report['parquet_bytes']=path.stat().st_size
    report['parquet_sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
