"""Industry summaries on the same inclusive dates as the comparison view."""
from performance import CODES


def summarise(snapshot, start, end):
    rows = {}
    for a, b in zip(CODES[::2], CODES[1::2], strict=True):
        pair = snapshot.compare(a, b, start, end, False)
        for code, track in pair["series"].items():
            rows[code] = {k:v for k,v in track.items() if k not in ("growth","drawdown_pct")}
    dates = pair["dates"]
    return dict(first=dates[1], last=dates[-1], base=dates[0],
                sessions=pair["sessions"], rows=rows)
