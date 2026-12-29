#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Correction-03 p4: non-overwriting GitHub Pages deployment of review materials + SHA-256 verification."""
import concurrent.futures
import datetime as dt
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

VERSION = "c3_p4_deploy_verify.py/1.2-final-dag"
sys.path.insert(0, str(Path(__file__).resolve().parent))
import portable_paths as pp
ROOT = pp.DEFAULT_PROJECT_ROOT
OUT = ROOT / "06-repro-tests"
OWNER = "t528490844-wq"
REPO = "dlos-glm-phase2-stability-evidence-final-closure-02-correction-03"
PAGES = "https://%s.github.io/%s/" % (OWNER, REPO)

# Generated after deployment / archive build: excluded from both staging and verification (strict DAG).
EXCLUDED_SELF_OUTPUTS = (
    "06-repro-tests/DEPLOYMENT-GIT-LOG.txt",
    "06-repro-tests/FINAL-DEPLOYMENT-VERIFICATION-LOG.json",
    "06-repro-tests/CORRECTION-03-ARCHIVE-IDENTITY.json",
    "06-repro-tests/FINAL-ARCHIVE-MEMBER-LIST.txt",
    "06-repro-tests/FINAL-DIRECTORY-INVENTORY.json",
    "06-repro-tests/FINAL-ARCHIVE-SHA256.txt",
)
# Correction-02 key entry files published as review context; full frozen trees stay in the ZIP only.
PUBLISH_CONTEXT_FILES = (
    "README.md",
    "SHA256SUMS.txt",
    "CORRECTION-01-ARCHIVE-IDENTITY.json",
    "CORRECTION-01-VERIFICATION-SUMMARY.json",
)
REVIEW_DIRS = ("02-scripts", "03-logs", "04-external-identity", "05-reports", "06-repro-tests")


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def jwrite(p, obj):
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write("\n")


def get_token():
    out = subprocess.check_output(["git", "credential", "fill"],
                                  input=b"protocol=https\nhost=github.com\n\n")
    vals = dict(l.split("=", 1) for l in out.decode("utf-8").splitlines() if "=" in l)
    assert vals.get("username") == OWNER, vals.get("username")
    assert vals.get("password")
    return vals["password"]


def api(method, path, token, payload=None):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request("https://api.github.com" + path, data=data, method=method,
                                 headers={"Authorization": "token " + token,
                                          "Accept": "application/vnd.github+json",
                                          "User-Agent": "correction-03-deploy"})
    try:
        with urllib.request.urlopen(req, timeout=45) as r:
            b = r.read()
            return r.status, json.loads(b) if b else {}
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8", "replace") or "{}")


def index_html():
    return ("<!DOCTYPE html><html lang=\"zh-CN\"><head><meta charset=\"utf-8\">"
            "<title>DLOS-GLM FINAL-CLOSURE-02 CORRECTION-03 (GPT 审查入口)</title>"
            "<style>body{font-family:system-ui,sans-serif;max-width:1100px;margin:24px auto;padding:0 18px;line-height:1.6}"
            "code{word-break:break-all;background:#f4f6f8;padding:2px 4px}</style></head><body>"
            "<h1>DLOS-GLM Phase2 Stability Evidence FINAL-CLOSURE-02 CORRECTION-03</h1>"
            "<p>本轮仅修复验证工具路径可移植性；Correction-02 历史证据与 ZIP 身份不变。</p><ul>"
            "<li><a href=\"05-reports/CORRECTION-03-EXECUTIVE-SUMMARY.md\">执行摘要</a></li>"
            "<li><a href=\"05-reports/CORRECTION-03-REPRODUCIBILITY-REPORT.md\">可复现性报告（修订版）</a></li>"
            "<li><a href=\"05-reports/CORRECTION-03-VERIFICATION-SUMMARY.json\">总体判定 JSON</a></li>"
            "<li><a href=\"06-repro-tests/REPRO-TEST-SUMMARY.json\">独立副本测试结果</a></li>"
            "<li><a href=\"06-repro-tests/OLD-NEW-COMPARISON.json\">新旧结果比较</a></li>"
            "<li><a href=\"06-repro-tests/SCRIPT-INVENTORY.md\">脚本 SHA-256 清单</a></li>"
            "<li><a href=\"FINAL-ARCHIVE.zip.sha256\">Correction-03 归档外部 sidecar</a></li>"
            "<li><a href=\"02-scripts/run_all_verifications.py\">可移植验证入口脚本</a></li>"
            "</ul></body></html>\n")


def main():
    token = get_token()
    s, _ = api("GET", "/repos/%s/%s" % (OWNER, REPO), token)
    created = False
    if s == 404:
        s, b = api("POST", "/user/repos", token, {
            "name": REPO, "private": False,
            "description": "DLOS-GLM Phase2 stability evidence FINAL-CLOSURE-02 CORRECTION-03 (GPT-readable)",
            "auto_init": False})
        created = s in (200, 201)
        assert created, b
    tmp = Path(tempfile.mkdtemp(prefix="c3-deploy-"))
    try:
        # Stage the exact deterministic set that will be committed and verified.
        for name in REVIEW_DIRS:
            src = ROOT / name
            if not src.is_dir():
                continue
            for dp, _dn, fn in os.walk(src):
                for f in fn:
                    sp = Path(dp) / f
                    rel = sp.relative_to(ROOT).as_posix()
                    if rel in EXCLUDED_SELF_OUTPUTS:
                        continue
                    d = tmp / rel
                    d.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(sp, d)
        for name in ("README.md", "FINAL-ARCHIVE.zip.sha256"):
            if (ROOT / name).is_file():
                shutil.copyfile(ROOT / name, tmp / name)
        for rel in PUBLISH_CONTEXT_FILES:
            src = ROOT / "01-publish" / rel
            if src.is_file():
                d = tmp / "01-publish" / rel
                d.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, d)
        (tmp / ".nojekyll").write_text("", encoding="ascii")
        (tmp / "index.html").write_text(index_html(), encoding="utf-8", newline="\n")
        # Verification set == committed set == staged set (computed before git init).
        staged = {}
        for dp, _dn, fn in os.walk(tmp):
            for f in fn:
                sp = Path(dp) / f
                rel = sp.relative_to(tmp).as_posix()
                staged[rel] = (sp.stat().st_size, sha(sp))
        assert len(staged) > 0 and not (set(EXCLUDED_SELF_OUTPUTS) & set(staged))
        env = os.environ.copy()
        env["GIT_TERMINAL_PROMPT"] = "0"
        gitlog = open(OUT / "DEPLOYMENT-GIT-LOG.txt", "w", encoding="utf-8")
        def run(*args):
            subprocess.check_call(["git"] + list(args), cwd=str(tmp), env=env,
                                  stdout=gitlog, stderr=subprocess.STDOUT)
        run("init", "-q", "-b", "main")
        run("config", "user.name", OWNER)
        run("config", "user.email", OWNER + "@users.noreply.github.com")
        run("config", "core.autocrlf", "false")
        run("remote", "add", "origin", "https://%s:%s@github.com/%s/%s.git" % (OWNER, token, OWNER, REPO))
        subprocess.call(["git", "fetch", "-q", "origin", "main"], cwd=str(tmp), env=env,
                        stdout=gitlog, stderr=subprocess.STDOUT)
        if (tmp / ".git" / "refs" / "remotes" / "origin" / "main").is_file():
            run("reset", "-q", "--soft", "origin/main")
        run("add", "-A")
        rc = subprocess.call(["git", "commit", "-q", "-m", "Correction-03 portable verification toolchain delivery"],
                             cwd=str(tmp), env=env, stdout=gitlog, stderr=subprocess.STDOUT)
        assert rc in (0, 1), "unexpected git commit exit code %d" % rc
        run("push", "--progress", "origin", "main")
        run("remote", "set-url", "origin", "https://github.com/%s/%s.git" % (OWNER, REPO))
        gitlog.close()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    ps, _ = api("GET", "/repos/%s/%s/pages" % (OWNER, REPO), token)
    if ps == 404:
        ps, b = api("POST", "/repos/%s/%s/pages" % (OWNER, REPO), token,
                    {"source": {"branch": "main", "path": "/"}})
        assert ps in (200, 201), b
    ready = False
    for _ in range(20):
        try:
            req = urllib.request.Request(PAGES, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=20) as r:
                if r.status == 200:
                    ready = True
                    break
        except Exception:
            pass
        time.sleep(3)
    assert ready, "GitHub Pages not ready"

    checks = dict(staged)

    def http_one(item):
        rel, ref = item
        url = PAGES + rel
        last = None
        for _ in range(4):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0",
                                                           "Cache-Control": "no-cache"})
                with urllib.request.urlopen(req, timeout=45) as r:
                    b = r.read()
                    h = hashlib.sha256(b).hexdigest()
                    return {"path": rel, "http_status": r.status, "bytes": len(b), "sha256": h,
                            "matches": r.status == 200 and len(b) == ref[0] and h == ref[1]}
            except Exception as e:
                last = str(e)[:120]
        return {"path": rel, "http_status": "ERR", "error": last, "matches": False}

    # GitHub Pages build propagation: poll mismatches until the deployed commit is live.
    propagation_rounds = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        results = list(ex.map(http_one, sorted(checks.items())))
    bad = [x for x in results if not x["matches"]]
    while bad and propagation_rounds < 12:
        propagation_rounds += 1
        time.sleep(4)
        pending = {x["path"]: checks[x["path"]] for x in bad}
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
            fixed = list(ex.map(http_one, sorted(pending.items())))
        by_path = {x["path"]: x for x in fixed}
        results = [by_path.get(x["path"], x) for x in results]
        bad = [x for x in results if not x["matches"]]
    out = {
        "generated_at_utc": now(), "script_version": VERSION,
        "pages_propagation_rounds": propagation_rounds,
        "repo": "https://github.com/%s/%s" % (OWNER, REPO), "pages_url": PAGES,
        "repo_created": created, "checked_files": len(results), "matched_files": len(results) - len(bad),
        "staged_total_bytes": sum(v[0] for v in staged.values()),
        "scope": {
            "review_dirs": list(REVIEW_DIRS),
            "root_files": ["README.md", "FINAL-ARCHIVE.zip.sha256"],
            "publish_context_files": ["01-publish/" + r for r in PUBLISH_CONTEXT_FILES],
            "generated_site_files": [".nojekyll", "index.html"],
            "excluded_self_referential_outputs": list(EXCLUDED_SELF_OUTPUTS),
            "excluded_bulk_frozen_trees": ["00-input-frozen/", "01-publish/ (except 4 context files)", "FINAL-ARCHIVE.zip"],
            "identity_rule": "staged == committed == verified; hashes computed from staging tree before git init"
        },
        "mismatches": bad,
        "DEPLOYMENT_IDENTITY_STATUS": "PASS" if not bad else "FAIL",
        "note": "Non-overwriting deployment of Correction-03 review materials; Correction-02 site untouched; SHA-256 verified per file.",
        "results": results,
    }
    jwrite(OUT / "FINAL-DEPLOYMENT-VERIFICATION-LOG.json", out)
    print(json.dumps({k: v for k, v in out.items() if k != "results"}, ensure_ascii=False, indent=1))
    return 0 if out["DEPLOYMENT_IDENTITY_STATUS"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
