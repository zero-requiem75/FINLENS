"""Local inventory only. Do not transmit paths, identity values or remote URLs."""
from pathlib import Path
import shutil, subprocess, tempfile, re

ROOT = Path(__file__).resolve().parents[1]
PROBES = ['data/raw/test.zip','data/processed/finlens.duckdb','data/processed/example.parquet',
          'reports/latest/RESULTS.zip','reports/performance_16/index.html','.env',
          '.venv/pyvenv.cfg','docs/FINLENS_Progress.md','.vscode/settings.json','file.pem',
          'sample.csv','reports/baseline_21/memo.html']


def inspect():
    if not shutil.which('git'):
        return {'repository':'git_unavailable'}
    def call(*args, cwd=ROOT):
        return subprocess.run(['git', *args], cwd=cwd, capture_output=True, timeout=20)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            if call('init','-q',cwd=tmp).returncode:
                return {'repository':'probe_failed'}
            shutil.copyfile(ROOT/'.gitignore', Path(tmp)/'.gitignore')
            result = call('-c','core.excludesFile='+str(Path(tmp)/'empty'),
                          'check-ignore','--no-index','--',*PROBES,cwd=tmp)
            report = dict(ignore_matches=len(result.stdout.splitlines()), probes=len(PROBES))
        root = call('rev-parse','--show-toplevel')
        if root.returncode:
            report['repository'] = 'unavailable' if (ROOT/'.git').exists() else 'not_detected'
            return report
        if Path(root.stdout.decode().strip()).resolve() != ROOT:
            report['repository'] = 'parent_repository_review'
            return report
        tracked = call('ls-files','-z')
        ignored = call('ls-files','-ci','--exclude-standard','-z')
        remote = call('remote')
        if any(p.returncode for p in (tracked,ignored,remote)):
            return dict(report, repository='inventory_failed')
        names = [n for n in tracked.stdout.split(b'\0') if n]
        danger = rb'(^|/)(data/|reports/|\.venv/|\.env|docs/FINLENS_Progress)|\.(csv|parquet|zip|duckdb.*|pem|key)$'
        flagged = set(filter(None,ignored.stdout.split(b'\0')))
        flagged.update(n for n in names if re.search(danger,n,re.I))
        report.update(repository='root', tracked=len(names), flagged=len(flagged),
                      has_commit=call('rev-parse','--verify','HEAD').returncode==0,
                      identity_configured=all(call('config','--get',k).stdout.strip()
                                              for k in ('user.name','user.email')),
                      remotes=len(remote.stdout.splitlines()))
        return report
    except (OSError, UnicodeError, subprocess.TimeoutExpired):
        return {'repository':'inventory_failed'}


if __name__ == '__main__':
    print(inspect())
