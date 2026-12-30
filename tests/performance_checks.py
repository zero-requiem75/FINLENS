"""Fast checks with synthetic values only. Use the project interpreter."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import numpy as np
from performance import tests,basket,metrics

tests()
values,resets=basket(['2020-12-30','2020-12-31','2021-01-04'],np.array([[.2,0],[0,.2],[.2,0]]))
assert resets==1 and np.allclose(values,[100,110,120,132])
m=metrics(['base','a','b','c','d'],np.array([100.,80.,100.,80.,90.]))
assert m['peak']=='base' and m['trough']=='a' and m['recovery']=='b'
print('Performance tests passed.')
