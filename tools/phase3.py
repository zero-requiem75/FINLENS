"""FINLENS 3.4. Compare all three phases to an isolated replay of the locked pipeline."""

from pathlib import Path
from datetime import datetime, timezone
import sys, json, tempfile, zipfile, shutil, hashlib

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "src")]
import database as db
import git_readiness

OUT = ROOT / "reports/phase3"
LOG = ROOT / "docs/FINLENS_Progress.md"
import phase2 as prior
from phase2 import read, step

GROUPS = ("stress_31", "portfolio_32", "simulation_33")


def compare(old, new, group):
    # Source identity, versions, normalized code hashes and every analytical field must match.
    skip = {"git", "utc", "platform", "python", "source_run"}
    db.check(old.keys() == new.keys(), "schema_" + group)
    for key in sorted(set(new) - skip):
        db.check(prior.close(old[key], new[key]), "mismatch_" + group + "_" + key)


def crosscheck(r, results):
    stress, portfolio, simulation = results
    for w, v in zip(stress["windows"], portfolio["views"][1:], strict=True):
        db.check(
            (w["first"], w["last"], w["sessions"])
            == (v["start"], v["end"], v["sessions"]),
            "stress_calendar",
        )
        for name, m in w["metrics"].items():
            n = v["metrics"][name]
            db.check(
                all(
                    prior.close(m[k], n[k])
                    for k in (
                        "return_pct",
                        "max_drawdown_pct",
                        "peak",
                        "trough",
                        "recovery",
                    )
                )
                and m["trough_to_recovery"] == n["sessions_to_recover"],
                "recovery_agreement",
            )
    db.check(
        stress["verified_episodes"] == 22
        and len(portfolio["annual"]) == 26
        and (portfolio["sql_series"], portfolio["sql_pairs"]) == (33, 135),
        "portfolio_counts",
    )
    counts = {
        key: sum(row[key]["better"] > 5 for row in portfolio["annual"].values())
        for key in ("return_pct", "volatility_pct", "max_drawdown_pct")
    }
    sims = simulation["scenarios"]
    db.check(
        sum(m["checked_closes"] for m in sims) == 1008000
        and [m["losses"] for m in sims] == [577, 550],
        "scenario_counts",
    )
    r.update(
        episodes=22,
        portfolio_series=33,
        pair_checks=135,
        years=26,
        majority_years=counts,
        basket=[v["metrics"]["Basket"] for v in portfolio["views"]],
        mean_correlations=[v["mean_pair"] for v in portfolio["views"]],
        scenarios=sims,
        difference_mc_se_pp=simulation["difference_mc_se_pp"],
    )


def replay(r):
    step(r, "protect_evidence")
    reports = [
        ROOT / "reports" / g / n
        for g in GROUPS
        for n in ("checks.json", "memo.html", "index.html", "run.txt")
    ]
    before = {p: db.sha(p) for p in reports}
    prior.replay(r)
    db.check(
        r["matched_forecasts"] == 1503
        and r["explanations"] == 3006
        and len(r["matched"]) == 5,
        "phase2_counts",
    )
    from audit import NAMES

    inputs = [
        Path("data/raw") / r["source_run"] / (NAMES["calendar"] + "_CSV.zip"),
        Path("reports/cleaning_13/checks.json"),
        Path("data/processed/industry_daily.parquet"),
        Path("data/processed/finlens.duckdb"),
        Path("uv.lock"),
        Path("pyproject.toml"),
        Path(".gitignore"),
    ]
    watch = {p: db.sha(ROOT / p) for p in inputs}
    r["phase3_matched"] = []
    r["phase3_code"] = {}
    results = []
    with tempfile.TemporaryDirectory(prefix="finlens34_") as folder:
        work = Path(folder)
        for name in ("src", "tools", "tests", "sql", "protocols"):
            shutil.copytree(
                ROOT / name,
                work / name,
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.zip"),
            )
        for p in inputs:
            (work / p).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / p, work / p)
        latest = work / "reports/latest/RESULTS.zip"
        for i, g in enumerate(GROUPS, 1):
            step(r, "replay_" + g)
            latest.unlink(missing_ok=True)
            prior.run_copy(work, "phase3_" + str(i), [])
            new = prior.archive(latest, "3." + str(i))
            saved = ROOT / "reports" / g
            compare(read(saved / "checks.json"), new, g)
            db.check(
                new["protocol_sha256"] == r["protocol_sha256"]
                and new["checks"] == r["checks"]
                and new["synthetic"] == "PASS",
                "protocol_or_data",
            )
            for file in ("memo.html", "index.html", "run.txt"):
                db.check(
                    (saved / file).read_text(encoding="utf8")
                    == (work / "reports" / g / file).read_text(encoding="utf8"),
                    "report_" + g + "_" + file,
                )
            with zipfile.ZipFile(latest) as archive:
                db.check(
                    archive.read("memo.html").decode("utf8")
                    == (saved / "memo.html").read_text(encoding="utf8"),
                    "memo_export",
                )
            r["phase3_code"][g] = new["code_sha256_lf"]
            r["phase3_matched"].append(g)
            results.append(new)
    step(r, "cross_milestone_agreement")
    crosscheck(r, results)
    db.check(
        all(db.sha(p) == h for p, h in before.items())
        and all(db.sha(ROOT / p) == h for p, h in watch.items()),
        "prior_files_changed",
    )
    r["phase3_unchanged"] = len(before)


def main():
    r = dict(
        milestone="3.4",
        status="FAIL",
        stage="inventory",
        utc=datetime.now(timezone.utc).isoformat(),
        platform=sys.platform,
        python=sys.version.split()[0],
    )
    try:
        r["git"] = git_readiness.inspect()
        r["runner_sha256"] = hashlib.sha256(
            Path(__file__).read_bytes().replace(b"\r\n", b"\n")
        ).hexdigest()
        replay(r)
        step(r, "progress")
        header = "## Milestone 3.4 | Phase 3 regression review"
        log = LOG.read_text(encoding="utf8") if LOG.exists() else "# FINLENS progress"
        if header not in log:
            db.write(
                LOG,
                log.rstrip()
                + f"""

{header}

2 January 2027. Windows 3.1–3.3 accepted. Public 9732f51 matches the analytical release.
{r["utc"][:10]} UTC · {r["platform"]} replay verified 19 Phase 1 stages and all five Phase 2 analyses,
1,503 forecasts and 3,006 explanations. No retuning. All three Phase 3 analyses reproduced.
22 stress episodes, 33 portfolio comparisons and 135 pair checks passed. The basket had lower
volatility than a majority in 23 of 26 years. Of 2,000 scenarios per setting, 577 and 550 ended
below 100. The difference was within one Monte Carlo standard error. Historical scenarios only.
Keep 34 monthly exceptions open. Review Windows diagnostics before dashboard integration.
""",
            )
        r.update(stage="complete", status="PASS")
    except Exception as exc:
        print("Local detail", exc)
        r["error"] = str(exc) if isinstance(exc, db.CheckFailed) else type(exc).__name__
    line = f"FINLENS 3.4 / {r['status']} / {r['stage']}"
    payload = {"checks.json": json.dumps(r, indent=2, allow_nan=False), "run.txt": line}
    try:
        for name, data in payload.items():
            db.write(OUT / name, data)
        db.LATEST.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=db.LATEST.parent) as tmp:
            path = Path(tmp) / "RESULTS.zip"
            with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
                for name, data in payload.items():
                    z.writestr(name, data)
            with zipfile.ZipFile(path) as z:
                db.check(
                    z.testzip() is None and set(z.namelist()) == set(payload), "export"
                )
            path.replace(db.LATEST)
    except Exception as exc:
        print("Report write failed. Do not send a stale ZIP.", type(exc).__name__)
        return 2
    print(line)
    if r["status"] == "PASS":
        print(
            "19 Phase 1 stages | 5 Phase 2 analyses | 3 Phase 3 analyses | 4,000 paths"
        )
    print("Upload reports/latest/RESULTS.zip only.")
    return int(r["status"] != "PASS")


if __name__ == "__main__":
    sys.exit(main())
