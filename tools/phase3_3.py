"""FINLENS 3.3 | Joint block simulation with summary-only export."""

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

OUT = ROOT / "reports/simulation_33"
LOG = ROOT / "docs/FINLENS_Progress.md"


def record(r):
    header = "## Milestone 3.3 | Joint historical block simulation"
    old = LOG.read_text(encoding="utf-8") if LOG.exists() else "# FINLENS progress"
    if header in old:
        return
    lines = [
        header,
        "",
        f"{r['utc'][:10]} UTC · {sys.platform} · Local checks passed.",
        "3.2 Windows verified 2 January 2027. GitHub b2d0047 matched the 3.2 files.",
        "Seed 42. Two independent streams. 252 sessions, 21-session resets. No Phase 2 retuning.",
    ]
    for m in r["scenarios"]:
        lines.append(
            f"{m['block']}-session blocks · {m['losses']}/2000 ended below 100. Terminal P05 / P50 / P95 "
            + " / ".join(f"{v:.3f}" for v in m["terminal"])
            + "."
        )
    lines.append(
        "Conditional simulations only. 34 monthly exceptions remain. Review Windows ZIP before Git and Phase 3 review."
    )
    db.write(LOG, old.rstrip() + "\n\n" + "\n".join(lines) + "\n")


def main():
    r = dict(
        milestone="3.3",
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
        import simulation
        import simulation_checks
        import simulation_report

        r["stage"] = "frozen_protocol"
        final_eval.protocol()
        r["protocol_sha256"] = final_eval.LOCK
        r["code_sha256_lf"] = {
            p: final_eval.digest(ROOT / p)
            for p in [
                "src/simulation.py",
                "src/simulation_report.py",
                "tests/simulation_checks.py",
                "tools/phase3_3.py",
            ]
        }
        r["stage"] = "synthetic"
        simulation_checks.verify()
        r["synthetic"] = "PASS"
        fans = simulation.run(r)
        r["stage"] = "historical_reference"
        simulation_checks.historical(r)
        r["stage"] = "reports"
        files["memo.html"] = simulation_report.memo(r, fans)
        db.write(OUT / "index.html", simulation_report.detail(r, fans))
        record(r)
        r.update(status="PASS", stage="complete")
    except Exception as exc:
        files.clear()
        r["error"] = str(exc) if isinstance(exc, db.CheckFailed) else type(exc).__name__
        print("Local detail", exc)
    line = f"FINLENS 3.3 / {r['status']} / {r['stage']}"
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
        print(
            "Open reports/simulation_33/memo.html and reports/simulation_33/index.html"
        )
    print("Upload reports/latest/RESULTS.zip only.")
    return int(r["status"] != "PASS")


if __name__ == "__main__":
    sys.exit(main())
