"""Regression tests. All changes happen inside a disposable copy."""
from pathlib import Path
import sys,tempfile,shutil,json,zipfile,subprocess,hashlib
import duckdb

base=Path(__file__).resolve().parents[1]
def digest(p):
    return hashlib.sha256(p.read_bytes()).digest()
with tempfile.TemporaryDirectory() as folder:
    root=Path(folder)/'test project'
    for name in ('src','sql','docs'):
        shutil.copytree(base/name,root/name)
    report=Path('reports/cleaning_13/checks.json')
    stamp=json.loads((base/report).read_text())['source_run']
    pq=Path('data/processed/industry_daily.parquet')
    for name in [report,pq,Path('data/raw')/stamp/'F-F_Research_Data_Factors_daily_CSV.zip']:
        (root/name).parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(base/name,root/name)
    def launch(action,expected):
        code=subprocess.run([sys.executable,'-I',root/'src/database.py',str(action)]).returncode
        assert code==expected
        with zipfile.ZipFile(root/'reports/latest/RESULTS.zip') as z:
            assert set(z.namelist())==({'checks.json','run.txt'} if expected else {'checks.json','run.txt','memo.html'})
            return json.loads(z.read('checks.json'))
    launch(4,0)
    db=root/'data/processed/finlens.duckdb'
    old=digest(db)
    launch(5,0)
    assert digest(db)==old
    with (root/pq).open('ab') as f:
        f.write(b'changed')
    assert launch(4,1)['reason']=='parquet_changed'
    assert digest(db)==old
    shutil.copyfile(base/pq,root/pq)
    with duckdb.connect(str(db)) as conn:
        for sql in (base/'sql/explore.sql').read_text().split(';'):
            if sql.strip():
                assert conn.execute(sql).fetchall()
        for statement in [
            'INSERT INTO daily_return SELECT * FROM daily_return LIMIT 1',
            "INSERT INTO daily_return SELECT * REPLACE ('BAD' AS industry) FROM daily_return LIMIT 1",
            "UPDATE daily_return SET return_decimal=return_decimal+1 WHERE trade_date='2000-01-03'",
            "UPDATE daily_return SET return_pct=-99.99,return_decimal=-0.9999 WHERE trade_date='2000-01-03'"]:
            try:
                conn.execute(statement)
            except duckdb.ConstraintException:
                continue
            raise AssertionError('Constraint failed to reject '+statement)
        conn.execute("DELETE FROM daily_return WHERE trade_date='2000-01-03' AND industry='HiTec' AND weighting='VW'")
    invalid=launch(5,1)
    assert invalid['checks']['missing_combinations']==1 and invalid['checks']['parquet_differences']==1
    print('All database regression tests passed.')
