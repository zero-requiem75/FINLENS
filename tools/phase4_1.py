"""Read-only source checks and offline design review. No market inputs."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import webbrowser
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import git_readiness

PAGE = ROOT / "dashboard/FINLENS_4.1.html"
LOG = ROOT / "docs/FINLENS_Progress.md"
OUT = ROOT / "reports/dashboard_41"
LATEST = ROOT / "reports/latest/RESULTS.zip"
EXPECTED = "73a9c3d6f18c44704a67dd378b59d87de091e05c69a5f8ed7da7bca42e073974"


def digest(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def verify(condition):
    if not condition:
        raise ValueError("Check failed")


def run():
    r = dict(milestone="4.1", revision=2, utc=datetime.now(timezone.utc).isoformat(),
             status="FAIL", stage="git", platform=sys.platform,
             python=sys.version.split()[0], mode="synthetic", browser="manual review pending")
    try:
        g = r["git"] = git_readiness.inspect()
        verify(g.get("repository") == "root" and g.get("flagged") == 0
               and g["ignore_matches"] == g["probes"] == 12)
        r["stage"] = "protocol"
        path = ROOT / "protocols/final_24.json"
        verify(digest(path) == "22715318b62b62e3fc3c2fefbf779ceddb5f0ee6bab77ffb8f8bf80a9191db80")
        frozen = json.loads(path.read_text(encoding="utf8"))["sha256_lf"]
        verify(all(digest(ROOT / p) == sha for p, sha in frozen.items()))
        r["frozen_files"] = len(frozen)
        r["stage"] = "phase3_runner"
        verify(digest(ROOT / "tools/phase3.py") == "e276e02e8aa4383f5b4be4e336353e5e74b29f2a4eae57b7fcfa3a9b19869813")
        r["stage"] = "prototype"
        r["html_sha256_lf"] = digest(PAGE)
        verify(r["html_sha256_lf"] == EXPECTED)
        r["stage"] = "progress"
        heading = "## Milestone 4.1 | Revised dashboard design"
        previous = LOG.read_bytes() if LOG.exists() else b"# FINLENS progress\n"
        if heading.encode() not in previous:
            entry = f"""
{heading}

{r['utc'][:10]} UTC. Phase 3 Windows review accepted. GitHub main ea07c5f verified
2 January 2027. Frozen protocol, eight pinned files and Phase 3 runner matched.
Original 4.1 verified on Windows. Dark layout with serif headings and guided drops uses generated weekday observations only. Compare growth,
worst drawdown and recovery on aligned dates. No new historical findings.
Keep the 34 monthly exceptions open. Pending visual choice, Windows browser
review, Git review and separate private API. No deployment or user study yet.
"""
            with tempfile.TemporaryDirectory(dir=LOG.parent) as tmp:
                draft = Path(tmp) / LOG.name
                draft.write_bytes(previous + entry.encode())
                draft.replace(LOG)
        r.update(status="PASS", stage="complete")
    except Exception as exc:
        r["error"] = type(exc).__name__
    line = f"FINLENS 4.1 / {r['status']} / {r['stage']}"
    payload = {"checks.json": json.dumps(r, indent=2), "run.txt": line}
    try:
        OUT.mkdir(parents=True, exist_ok=True)
        LATEST.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=LATEST.parent) as tmp:
            path = Path(tmp) / LATEST.name
            with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
                for name, data in payload.items():
                    (OUT / name).write_text(data, encoding="utf8")
                    z.writestr(name, data)
            with zipfile.ZipFile(path) as z:
                verify(z.testzip() is None and set(z.namelist()) == set(payload))
            path.replace(LATEST)
    except Exception as exc:
        print("Export failed. Do not send a stale ZIP.", type(exc).__name__)
        return 2
    print(line)
    print("Share only reports/latest/RESULTS.zip")
    if r["status"] == "FAIL":
        return 1
    print("Review the revised design in dashboard/FINLENS_4.1.html")
    if "--check-only" not in sys.argv:
        webbrowser.open(PAGE.as_uri())
    return 0


if __name__ == "__main__":
    sys.exit(run())
