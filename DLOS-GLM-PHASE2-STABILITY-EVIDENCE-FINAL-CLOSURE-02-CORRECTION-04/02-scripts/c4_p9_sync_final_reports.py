#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Correction-04 p9: sync post-deployment final reports/evidence to Pages and verify SHA-256 per file."""
import datetime as dt
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

VERSION = "c4_p9_sync_final_reports.py/1.0"
ROOT = Path(__file__).resolve().parent.parent
LOGS = ROOT / "03-logs"
OWNER = "t528490844-wq"
REPO = "dlos-glm-phase2-stability-evidence-final-closure-02-correction-04"
PAGES = "https://%s.github.io/%s/" % (OWNER, REPO)
SYNC = {
    "05-reports/CORRECTION-04-VERIFICATION-SUMMARY.json": "07-correction-04/evidence/05-reports/CORRECTION-04-VERIFICATION-SUMMARY.json",
    "05-reports/CORRECTION-04-FINAL-REPORT.md": "07-correction-04/evidence/05-reports/CORRECTION-04-FINAL-REPORT.md",
    "05-reports/CORRECTION-04-EXECUTIVE-SUMMARY.md": "07-correction-04/evidence/05-reports/CORRECTION-04-EXECUTIVE-SUMMARY.md",
    "05-reports/CORRECTION-04-REPRODUCIBILITY-REPORT.md": "07-correction-04/evidence/05-reports/CORRECTION-04-REPRODUCIBILITY-REPORT.md",
    "05-reports/CORRECTION-04-ISSUE-AND-RESOLUTION-MATRIX.md": "07-correction-04/evidence/05-reports/CORRECTION-04-ISSUE-AND-RESOLUTION-MATRIX.md",
    "05-reports/CORRECTION-04-UNRESOLVED-ISSUES.md": "07-correction-04/evidence/05-reports/CORRECTION-04-UNRESOLVED-ISSUES.md",
    "03-logs/deployment-verification.log": "07-correction-04/evidence/03-logs/deployment-verification.log",
    "CORRECTION-04-DEPLOYMENT-MANIFEST.json": "07-correction-04/evidence/CORRECTION-04-DEPLOYMENT-MANIFEST.json",
}


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify-only", action="store_true", help="Skip push; re-verify all synced files")
    args = ap.parse_args()
    if not args.verify_only:
        token = subprocess.check_output(["git", "credential", "fill"],
                                        input=b"protocol=https\nhost=github.com\n\n").decode("utf-8")
        vals = dict(l.split("=", 1) for l in token.splitlines() if "=" in l)
        tok = vals["password"]
        tmp = Path(tempfile.mkdtemp(prefix="c4-sync-"))
        try:
            env = os.environ.copy()
            env["GIT_TERMINAL_PROMPT"] = "0"
            gitlog = open(LOGS / "deployment-git-sync.log", "w", encoding="utf-8")
            def run(*args):
                subprocess.check_call(["git"] + list(args), cwd=str(tmp), env=env,
                                      stdout=gitlog, stderr=subprocess.STDOUT)
            run("init", "-q", "-b", "main")
            run("config", "user.name", OWNER)
            run("config", "user.email", OWNER + "@users.noreply.github.com")
            run("remote", "add", "origin", "https://%s:%s@github.com/%s/%s.git" % (OWNER, tok, OWNER, REPO))
            run("fetch", "-q", "origin", "main")
            run("reset", "-q", "--hard", "origin/main")
            for local_rel, remote_rel in SYNC.items():
                d = tmp / remote_rel
                d.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / local_rel, d)
            run("add", "-A")
            rc = subprocess.call(["git", "commit", "-q", "-m", "Correction-04 final reports sync"],
                                 cwd=str(tmp), env=env, stdout=gitlog, stderr=subprocess.STDOUT)
            assert rc in (0, 1)
            run("push", "--progress", "origin", "main")
            run("remote", "set-url", "origin", "https://github.com/%s/%s.git" % (OWNER, REPO))
            gitlog.close()
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    results = []
    for local_rel, remote_rel in SYNC.items():
        url = PAGES + remote_rel
        ref = (ROOT / local_rel).stat().st_size, sha_file(ROOT / local_rel)
        got = None
        for _ in range(12):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Cache-Control": "no-cache"})
                with urllib.request.urlopen(req, timeout=45) as r:
                    b = r.read()
                    got = {"path": remote_rel, "http_status": r.status, "bytes": len(b),
                           "sha256": hashlib.sha256(b).hexdigest(),
                           "matches": r.status == 200 and len(b) == ref[0] and hashlib.sha256(b).hexdigest() == ref[1]}
                    break
            except Exception:
                pass
            if got is not None and got["matches"]:
                break
            time.sleep(4)
        if got is None or not got["matches"]:
            got = got or {"path": remote_rel, "http_status": "ERR", "matches": False}
        results.append(got)
    bad = [r for r in results if not r["matches"]]
    out = {"generated_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "script_version": VERSION,
           "checked_files": len(results), "matched_files": len(results) - len(bad),
           "mismatches": bad, "results": results,
           "SYNC_VERIFICATION_STATUS": "PASS" if not bad else "FAIL"}
    with open(LOGS / "final-report-sync-verification.log", "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(json.dumps({k: v for k, v in out.items() if k != "results"}, ensure_ascii=False, indent=1))
    return 0 if out["SYNC_VERIFICATION_STATUS"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
