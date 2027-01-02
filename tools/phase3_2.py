"""FINLENS 3.2 | Portfolio comparison with summary-only export."""

from pathlib import Path
from datetime import datetime, timezone
from importlib.metadata import version
import json
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / d) for d in ("src", "tests", "tools")]
import database as db
import git_readiness

OUT = ROOT / "reports/portfolio_32"
LOG = ROOT / "docs/FINLENS_Progress.md"


def record(r):
    header = "## Milestone 3.2 | Portfolio comparison and diversification"
    old = LOG.read_text(encoding="utf-8") if LOG.exists() else "# FINLENS progress"
    if header in old:
        return
    lines = [
        header,
        "",
        f"{r['utc'][:10]} UTC · {sys.platform} · Local checks passed.",
        "3.1 Windows results accepted on 2 January 2027. GitHub 4a8bc8b matched the five-file update.",
        "Descriptive analysis only. Phase 2 remains frozen. 33 SQL series checks and 135 pair checks passed.",
    ]
    for v in r["views"]:
        b = v["metrics"]["Basket"]
        lines.append(
            f"{v['start']} to {v['end']} · basket return {b['return_pct']:.3f}%, volatility {b['volatility_pct']:.3f}%, "
            f"drawdown {b['max_drawdown_pct']:.3f}%, mean pair correlation {v['mean_pair']:.4f}."
        )
    lines.append(
        "34 monthly exceptions remain. Review Windows ZIP before publication and 3.3 simulation."
    )
    db.write(LOG, old.rstrip() + "\n\n" + "\n".join(lines) + "\n")


def main():
    r = dict(
        milestone="3.2",
        status="FAIL",
        stage="environment",
        platform=sys.platform,
        utc=datetime.now(timezone.utc).isoformat(),
        python=sys.version.split()[0],
    )
    files = {}
    try:
        r["git"] = git_readiness.inspect()
        r["versions"] = {p: version(p) for p in ["numpy", "pandas", "duckdb"]}
        import final_eval

        r["versions"]["xgboost"] = final_eval.boost.xgb.__version__
        import diversification_checks
        import diversification
        import portfolio_report
        import stress_checks

        r["stage"] = "frozen_protocol"
        final_eval.protocol()
        r["protocol_sha256"] = final_eval.LOCK
        r["code_sha256_lf"] = {
            p: final_eval.digest(ROOT / p)
            for p in [
                "tools/phase3_2.py",
                "tests/diversification_checks.py",
                "src/stress.py",
                "src/diversification.py",
                "src/portfolio_report.py",
                "tests/stress_checks.py",
            ]
        }
        r["stage"] = "synthetic"
        diversification_checks.verify()
        stress_checks.verify()
        r["synthetic"] = "PASS"
        diversification.run(r)
        r["stage"] = "historical_reference"
        for view, (vol, corr, counts) in zip(
            r["views"],
            [
                (18.39171346, 0.654329746, [6, 8, 6]),
                (38.80478484, 0.844337903, [4, 7, 6]),
                (60.84280760, 0.874608440, [5, 6, 5]),
            ],
            strict=True,
        ):
            db.check(
                abs(view["metrics"]["Basket"]["volatility_pct"] - vol) < 1e-6
                and abs(view["mean_pair"] - corr) < 1e-8
                and [x["better"] for x in view["comparison"].values()] == counts,
                "historical_reference",
            )
        db.check(
            [
                sum(y[m]["better"] > 5 for y in r["annual"].values())
                for m in diversification.METRICS
            ]
            == [9, 23, 20],
            "annual_reference",
        )
        r["stage"] = "reports"
        files["memo.html"] = portfolio_report.memo(r)
        db.write(OUT / "index.html", portfolio_report.detail(r))
        record(r)
        r.update(status="PASS", stage="complete")
    except Exception as exc:
        files.clear()
        r["error"] = str(exc) if isinstance(exc, db.CheckFailed) else type(exc).__name__
        print("Local detail", exc)
    line = f"FINLENS 3.2 / {r['status']} / {r['stage']}"
    files.update(
        {"checks.json": json.dumps(r, indent=2, allow_nan=False), "run.txt": line}
    )
    try:
        for name, content in files.items():
            db.write(OUT / name, content)
        db.LATEST.parent.mkdir(exist_ok=True, parents=True)
        with tempfile.TemporaryDirectory(dir=db.LATEST.parent) as tmp:
            path = Path(tmp) / "RESULTS.zip"
            with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
                for name, content in files.items():
                    z.writestr(name, content)
            with zipfile.ZipFile(path) as z:
                db.check(
                    z.testzip() is None and set(z.namelist()) == set(files),
                    "zip_integrity",
                )
            path.replace(db.LATEST)
    except Exception as exc:
        print("Export failed. Do not share an older ZIP.", type(exc).__name__)
        return 2
    print(line)
    if r["status"] == "PASS":
        print("Open reports/portfolio_32/memo.html and reports/portfolio_32/index.html")
    print("Upload reports/latest/RESULTS.zip only.")
    return int(r["status"] != "PASS")


if __name__ == "__main__":
    sys.exit(main())
