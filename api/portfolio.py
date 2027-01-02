"""Private, matched-date comparisons for the fixed monthly basket."""
import numpy as np
from database import check
from performance import CODES
from rankings import summarise
from diversification import compare


def allocations(panel, start, end):
    # Include the start month's earlier sessions to retain drift at a mid-month boundary.
    frame = panel.loc[start[:7]:end]
    returns = frame[CODES]
    groups = frame.index.str[:7]
    gross = (1 + returns).groupby(groups).cumprod()
    close = gross.div(gross.sum(axis=1), axis=0)
    opening = close.groupby(groups).shift(fill_value=.1)
    check(np.allclose((opening * returns).sum(axis=1), frame.Basket, atol=1e-12, rtol=0),
          "lab_holdings")
    check(np.allclose(close.sum(axis=1), 1, atol=1e-12, rtol=0), "lab_total")
    selected = close.loc[start:end]
    months = []
    for key, rows in selected.groupby(selected.index.str[:7]):
        first, last = rows.index[0], rows.index[-1]
        months.append(dict(month=key, first=first, last=last,
                           reset=frame.index[frame.index.searchsorted(key)] == first,
                           opening=(100 * opening.loc[first]).tolist(),
                           closing=(100 * rows.iloc[-1]).tolist()))
    return months


def report(snapshot, start, end):
    result = summarise(snapshot, start, end)
    basket = snapshot.compare("HiTec","Utils",start,end)["series"]["Basket"]
    scores = result["rows"]
    scores["Basket"] = {k:v for k,v in basket.items() if k not in ("growth","drawdown_pct")}
    first,last = result["first"],result["last"]
    frame = snapshot.panel.loc[first:last,CODES]
    if len(frame)>1:
        counts = compare(scores)
    else:
        dummy = {k:dict(v,volatility_pct=0.) for k,v in scores.items()}
        counts = compare(dummy)
        counts["volatility_pct"] = None
    matrix = frame.corr(min_periods=2).to_numpy()
    pairs = matrix[np.triu_indices(10,1)]
    valid = pairs[np.isfinite(pairs)]
    return dict(**result, codes=CODES, comparison=counts,
                matrix=[[float(x) if np.isfinite(x) else None for x in row] for row in matrix],
                pair_count=len(valid), mean=float(valid.mean()) if len(valid) else None,
                months=allocations(snapshot.panel,first,last))
