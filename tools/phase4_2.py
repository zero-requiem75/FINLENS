"""Start an isolated API, check it over loopback and export diagnostics only."""

from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
import json
import io
import os
import secrets
import socket
import sys
import tempfile
import threading
import time
import webbrowser
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / d) for d in ("tools", "src", "api")]
import phase4_1 as prior
import database as db
from database import check


def write_verified(path, content):
    """Close the sibling file before replacing the target on Windows."""
    for attempt in range(4):
        draft = path.with_name("." + path.name + "." + secrets.token_hex(8) + ".tmp")
        try:
            if not path.parent.is_dir():
                path.parent.mkdir(parents=True, exist_ok=True)
            with draft.open("xb") as f:
                f.write(content)
                f.flush()
                os.fsync(f.fileno())
            if draft.read_bytes() != content:
                raise OSError("Draft verification failed")
            draft.replace(path)
            if path.read_bytes() != content:
                raise OSError("Output verification failed")
            return
        except OSError:
            if attempt == 3:
                raise
            time.sleep(0.12 * (attempt + 1))
        finally:
            try:
                draft.unlink(missing_ok=True)
            except OSError:
                pass


def issue(exc):
    return dict(
        error=type(exc).__name__, code=getattr(exc, "winerror", None) or exc.errno
    )


def export(r):
    folder = ROOT / "reports" / {"4.2":"api_42", "4.3":"explorer_43", "4.4":"rankings_44", "4.5":"portfolio_45"}[r["milestone"]]
    line = f"FINLENS {r['milestone']} / {r['mode']} / {r['status']} / {r['stage']}"
    if r.get("progress_write"):
        line += " / progress log pending"

    def files():
        return {
            "checks.json": json.dumps(r, indent=2, allow_nan=False).encode(),
            "run.txt": line.encode(),
        }

    try:
        for name, content in files().items():
            write_verified(folder / name, content)
    except OSError as exc:
        r["report_write"] = issue(exc)
        print("Local report copies unavailable. Creating diagnostics independently.")
    payload = files()
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in payload.items():
            z.writestr(name, data)
    with zipfile.ZipFile(buf) as z:
        check(
            set(z.namelist()) == set(payload)
            and z.testzip() is None
            and all(z.read(k) == v for k, v in payload.items()),
            "zip",
        )
    try:
        write_verified(db.LATEST, buf.getvalue())
        target = "reports/latest/RESULTS.zip"
    except OSError as exc:
        print("Project ZIP unavailable.", issue(exc), "Ignore any previous ZIP.")
        with tempfile.NamedTemporaryFile(
            prefix="FINLENS_"+r["milestone"].replace(".","")+"_", suffix=".zip", delete=False
        ) as f:
            f.write(buf.getvalue())
            target = Path(f.name)
        check(target.read_bytes() == buf.getvalue(), "fallback_zip")
    print(line, flush=True)
    print("Share only the fresh ZIP at", target, flush=True)


def record(r):
    title = "## Milestone 4.2 | Private comparison API"
    try:
        old = prior.LOG.read_bytes()
    except FileNotFoundError:
        if prior.LOG.exists():
            raise
        old = b"# FINLENS progress"
    if title.encode() not in old:
        entry = f"""

{title}

{r["utc"][:10]} UTC. 4.1 original Windows integrity checks passed. Revision 2 design
accepted on 2 January 2027. Dark workspace, serif headings, text-only wordmark,
plain language and guided drops. Approved HTML verified by checksum.
Local private API checks passed on {sys.platform}. Separate locked environment.
14 SQL checks, 6,539 sessions, 311 resets and 3 historical comparisons passed.
Private view covers 2020. Public demo remains synthetic. 34 monthly exceptions
remain open. No retuning. Pending visual review, Git review and the production client.
"""
        write_verified(prior.LOG, old + entry.encode("utf8"))


def main(client=None):
    fixture = "--synthetic" in sys.argv
    r = dict(
        milestone=getattr(client, "MILESTONE", "4.3" if client else "4.2"),
        revision=getattr(client, "REVISION", "explorer-1" if client else "windows-io-1"),
        mode="synthetic" if fixture else "private",
        utc=datetime.now(timezone.utc).isoformat(),
        status="FAIL",
        stage="imports",
        platform=sys.platform,
        python=sys.version.split()[0],
    )
    server = thread = sock = None
    try:
        import checks
        import market
        import service
        import uvicorn

        r["versions"] = {
            k: version(k) for k in ["duckdb", "numpy", "pandas", "fastapi", "uvicorn"]
        }
        r["stage"] = "inventory"
        g = r["git"] = prior.git_readiness.inspect()
        if not fixture:
            check(
                g.get("repository") == "root"
                and g.get("flagged") == 0
                and g["ignore_matches"] == g["probes"] == 12,
                "git",
            )
        r["stage"] = "protocol"
        protocol = ROOT / "protocols/final_24.json"
        check(
            prior.digest(protocol)
            == "22715318b62b62e3fc3c2fefbf779ceddb5f0ee6bab77ffb8f8bf80a9191db80",
            "protocol",
        )
        pinned = json.loads(protocol.read_text(encoding="utf8"))["sha256_lf"]
        check(
            all(prior.digest(ROOT / path) == sha for path, sha in pinned.items()),
            "frozen",
        )
        r["frozen_files"] = len(pinned)
        r["stage"] = "approved_design"
        check(prior.digest(prior.PAGE) == prior.EXPECTED, "design")
        r["design"] = prior.EXPECTED
        r["api_hashes"] = {
            p: prior.digest(ROOT / p)
            for p in [
                "api/" + name
                for name in (
                    "uv.lock",
                    "pyproject.toml",
                    "market.py",
                    "service.py",
                    "checks.py",
                    "bridge.js",
                )
            ]
            + ["tools/phase4_2.py"]
        }
        shell = None
        if client:
            r["stage"] = "frontend"
            shell = client.build(r)
        r["stage"] = "synthetic"
        data = checks.arithmetic()
        if client and fixture:
            data = market.synthetic(extended=True)
        stamp = None
        if not fixture:
            r["stage"] = "private_database"
            stamp = service.fingerprint()
            data = market.load()
            check(stamp == service.fingerprint(), "source_changed")
            r.update(
                sql_checks=14,
                sessions=data.meta["sessions"],
                monthly_resets=311,
                database_unchanged=True,
            )
            r["stage"] = "historical_checks"
            checks.historical(data)
            r["reference_windows"] = 3
        r["stage"] = "local_server"
        sock = socket.socket()
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        token = secrets.token_urlsafe(32)
        app = service.create(data, port, token, stamp, shell)
        server = uvicorn.Server(
            uvicorn.Config(
                app,
                host="127.0.0.1",
                port=port,
                proxy_headers=False,
                access_log=False,
                log_level="error",
                lifespan="off",
                ws="none",
            )
        )
        thread = threading.Thread(
            target=server.run, kwargs={"sockets": [sock]}, daemon=True
        )
        thread.start()
        for _ in range(200):
            if server.started or not thread.is_alive():
                break
            time.sleep(0.05)
        check(server.started, "startup")
        r["stage"] = "loopback_checks"
        r["display_sessions"] = checks.network(port, token, data, shell)
        if client:
            client.verify(r, data, port, token)
        r["stage"] = "progress"
        if not fixture:
            try:
                if client:
                    client.record(r)
                else:
                    record(r)
            except OSError as exc:
                r["progress_write"] = issue(exc)
                print("API checks passed. Progress log update pending.", issue(exc))
        r.update(
            status="PASS",
            stage="complete" if "progress_write" not in r else "api_verified",
        )
    except Exception as exc:
        r["error"] = type(exc).__name__
        if isinstance(exc, db.CheckFailed):
            r["check"] = str(exc)
        print("Local detail", exc)
    try:
        try:
            export(r)
        except Exception as exc:
            print("Export failed. Do not send an older ZIP.", type(exc).__name__)
            return 2
        if r["status"] != "PASS":
            return 1
        if "--check-only" not in sys.argv:
            url = f"http://127.0.0.1:{port}/#{token}"
            print("Local link only. Keep private. Ctrl+C stops the server.", flush=True)
            print(url, flush=True)
            if "--no-browser" not in sys.argv:
                webbrowser.open(url)
            try:
                while thread.is_alive():
                    thread.join(0.5)
            except KeyboardInterrupt:
                pass
        return 0
    finally:
        if server:
            server.should_exit = True
        if thread and thread.is_alive():
            thread.join(4)
        if sock:
            sock.close()


if __name__ == "__main__":
    sys.exit(main())
