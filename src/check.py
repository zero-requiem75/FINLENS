"""Compare Python arithmetic against a SQL query using synthetic data."""
import json, math, sys
from pathlib import Path
import duckdb

if sys.prefix == sys.base_prefix or not (3, 11) <= sys.version_info[:2] <= (3, 13):
    raise RuntimeError("Unsupported environment")
value = 100.0
values = []
for percent in [10, -10]:
    value = value * (1 + percent / 100)
    values.append(value)

with duckdb.connect(":memory:") as db:
    rows = db.execute(Path("sql/example.sql").read_text()).fetchall()
if len(rows) != 2:
    raise ValueError("Expected two observations")
for expected, python_value, (sql_value,) in zip([110, 99], values, rows, strict=True):
    if not all(math.isclose(v, expected, abs_tol=1e-9, rel_tol=0)
               for v in (python_value, sql_value)):
        raise ValueError("Unexpected growth")
print(json.dumps(dict(python=sys.version.split()[0], duckdb=duckdb.__version__,
                      synthetic=True, python_values=[round(v, 2) for v in values],
                      sql_values=[round(row[0], 2) for row in rows],
                      total_return_pct=round(value - 100, 2))))
