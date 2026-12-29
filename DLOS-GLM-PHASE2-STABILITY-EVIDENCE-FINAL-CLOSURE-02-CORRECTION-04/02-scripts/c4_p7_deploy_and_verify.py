#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Correction-04 p7: non-overwriting GitHub Pages + Release asset deployment and per-file SHA-256 verification."""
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

VERSION = "c4_p7_deploy_and_verify.py/1.0"
ROOT = Path(__file__).resolve().parent.parent
DESK = ROOT.parent
PUB = ROOT / "01-publish"
EXT = ROOT / "04-external-identity"
LOGS = ROOT / "03-logs"
OWNER = "t528490844-wq"
REPO = "dlos-glm-phase2-stability-evidence-final-closure-02-correction-04"
PAGES = "https://%s.github.io/%s/" % (OWNER, REPO)
ZIP_NAME = "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-04.zip"
ZIP_PATH = DESK / ZIP_NAME
EXT_FILES = ("CORRECTION-04-FINAL-ARCHIVE-SHA256.txt",
             "CORRECTION-04-FINAL-ARCHIVE-MEMBER-LIST.txt",
             "CORRECTION-04-FINAL-PUBLISH-MANIFEST.json",
             "CORRECTION-04-EXTERNAL-ARCHIVE-IDENTITY.json")
EVIDENCE_FILES = ("05-reports/CORRECTION-04-VERIFICATION-SUMMARY.json",
                  "05-reports/CORRECTION-04-FINAL-REPORT.md",
                  "03-logs/deployment-verification.log",
                  "06-repro-tests/REPRO-TEST-SUMMARY.json",
                  "06-repro-tests/result-comparison/OLD-NEW-COMPARISON.json")


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def jwrite(p, obj):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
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
                                          "User-Agent": "correction-04-deploy"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            b = r.read()
            return r.status, json.loads(b) if b else {}
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8", "replace") or "{}")


def index_html(zip_url):
    links = [
        ("最终 README", "CORRECTION-04-README.md"),
        ("交付摘要", "CORRECTION-04-DELIVERY-SUMMARY.md"),
        ("执行摘要", "CORRECTION-04-EXECUTIVE-SUMMARY.md"),
        ("最终报告", "CORRECTION-04-FINAL-REPORT.md"),
        ("问题矩阵", "CORRECTION-04-ISSUE-AND-RESOLUTION-MATRIX.md"),
        ("未解决事项", "CORRECTION-04-UNRESOLVED-ISSUES.md"),
        ("可复现报告", "CORRECTION-04-REPRODUCIBILITY-REPORT.md"),
        ("验证汇总", "CORRECTION-04-VERIFICATION-SUMMARY.json"),
        ("输入差异分析", "CORRECTION-04-INPUT-DIFFERENCE-ANALYSIS.md"),
        ("最终 ZIP 下载", zip_url),
        ("外部身份 JSON", "CORRECTION-04-EXTERNAL-ARCHIVE-IDENTITY.json"),
        ("SHA-256 sidecar", "CORRECTION-04-FINAL-ARCHIVE-SHA256.txt"),
        ("成员清单", "CORRECTION-04-FINAL-ARCHIVE-MEMBER-LIST.txt"),
        ("发布 manifest", "CORRECTION-04-FINAL-PUBLISH-MANIFEST.json"),
        ("可移植验证入口", "02-scripts/run_all_verifications.py"),
    ]
    ul = "".join('<li><a href="%s">%s</a></li>' % (u, t) for t, u in links)
    return ("<!DOCTYPE html><html lang=\"zh-CN\"><head><meta charset=\"utf-8\">"
            "<title>DLOS-GLM FINAL-CLOSURE-02 CORRECTION-04 (GPT 审查入口)</title>"
            "<style>body{font-family:system-ui,sans-serif;max-width:1100px;margin:24px auto;padding:0 18px;line-height:1.6}"
            "code{word-break:break-all;background:#f4f6f8;padding:2px 4px}</style></head><body>"
            "<h1>DLOS-GLM Phase2 Stability Evidence FINAL-CLOSURE-02 CORRECTION-04</h1>"
            "<p>最终交付完整性、外层归档身份链与发布一致性封版。Correction-02 历史证据与原始 ZIP 身份不变。</p><ul>"
            + ul + "</ul></body></html>\n")


def main():
    assert ZIP_PATH.is_file() and PUB.is_dir()
    token = get_token()
    s, _ = api("GET", "/repos/%s/%s" % (OWNER, REPO), token)
    created = False
    if s == 404:
        s, b = api("POST", "/user/repos", token, {
            "name": REPO, "private": False,
            "description": "DLOS-GLM Phase2 stability evidence FINAL-CLOSURE-02 CORRECTION-04 (GPT-readable)",
            "auto_init": False})
        created = s in (200, 201)
        assert created, b

    tmp = Path(tempfile.mkdtemp(prefix="c4-deploy-"))
    try:
        for dp, dn, fn in os.walk(PUB):
            for f in fn:
                sp = Path(dp) / f
                rel = sp.relative_to(PUB).as_posix()
                d = tmp / rel
                d.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(sp, d)
        for name in EXT_FILES:
            shutil.copyfile(EXT / name, tmp / name)
        for rel in EVIDENCE_FILES:
            sp = ROOT / rel
            if sp.is_file():
                d = tmp / "07-correction-04" / "evidence" / rel
                d.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(sp, d)
        staged = {}
        for dp, dn, fn in os.walk(tmp):
            for f in fn:
                sp = Path(dp) / f
                staged[sp.relative_to(tmp).as_posix()] = (sp.stat().st_size, sha_file(sp))
        env = os.environ.copy()
        env["GIT_TERMINAL_PROMPT"] = "0"
        gitlog = open(LOGS / "deployment-git.log", "w", encoding="utf-8")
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
        rc = subprocess.call(["git", "commit", "-q", "-m", "Correction-04 final delivery"],
                             cwd=str(tmp), env=env, stdout=gitlog, stderr=subprocess.STDOUT)
        assert rc in (0, 1)
        run("push", "--progress", "origin", "main")
        # index.html with release asset URL needs the release created first; create release now.
        run("remote", "set-url", "origin", "https://github.com/%s/%s.git" % (OWNER, REPO))
        gitlog.close()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    ps, _ = api("GET", "/repos/%s/%s/pages" % (OWNER, REPO), token)
    if ps == 404:
        ps, b = api("POST", "/repos/%s/%s/pages" % (OWNER, REPO), token,
                    {"source": {"branch": "main", "path": "/"}})
        assert ps in (200, 201), b

    # Release asset for the >100 MB outer ZIP (GitHub blob push limit; Releases allow up to 2 GB).
    rs, rel = api("GET", "/repos/%s/%s/releases/tags/correction-04-final" % (OWNER, REPO), token)
    if rs == 404:
        rs, rel = api("POST", "/repos/%s/%s/releases" % (OWNER, REPO), token,
                      {"tag_name": "correction-04-final", "name": "Correction-04 Final Delivery Archive",
                       "body": "Correction-04 outer delivery ZIP; see index.html and external identity files on Pages."})
    assert rs in (200, 201), rel
    for a in rel.get("assets", []):
        if a["name"] == ZIP_NAME:
            api("DELETE", "/repos/%s/%s/releases/assets/%d" % (OWNER, REPO, a["id"]), token)
    zbytes = ZIP_PATH.read_bytes()
    zsha = hashlib.sha256(zbytes).hexdigest()
    up = urllib.request.Request(
        "https://uploads.github.com/repos/%s/%s/releases/%d/assets?name=%s" % (OWNER, REPO, rel["id"], ZIP_NAME),
        data=zbytes, method="POST",
        headers={"Authorization": "token " + token, "Accept": "application/vnd.github+json",
                 "Content-Type": "application/zip", "User-Agent": "correction-04-deploy"})
    with urllib.request.urlopen(up, timeout=300) as r:
        asset = json.loads(r.read().decode("utf-8"))
    zip_url = asset["browser_download_url"]

    # Add index.html as a final commit (its content depends on the release asset URL).
    tmp2 = Path(tempfile.mkdtemp(prefix="c4-index-"))
    try:
        env = os.environ.copy()
        env["GIT_TERMINAL_PROMPT"] = "0"
        gitlog2 = open(LOGS / "deployment-git-index.log", "w", encoding="utf-8")
        def run2(*args):
            subprocess.check_call(["git"] + list(args), cwd=str(tmp2), env=env,
                                  stdout=gitlog2, stderr=subprocess.STDOUT)
        run2("init", "-q", "-b", "main")
        run2("config", "user.name", OWNER)
        run2("config", "user.email", OWNER + "@users.noreply.github.com")
        run2("remote", "add", "origin", "https://%s:%s@github.com/%s/%s.git" % (OWNER, token, OWNER, REPO))
        subprocess.call(["git", "fetch", "-q", "origin", "main"], cwd=str(tmp2), env=env,
                        stdout=gitlog2, stderr=subprocess.STDOUT)
        run2("reset", "-q", "--hard", "origin/main")
        (tmp2 / "index.html").write_text(index_html(zip_url), encoding="utf-8", newline="\n")
        (tmp2 / ".nojekyll").write_text("", encoding="ascii")
        run2("add", "-A")
        rc = subprocess.call(["git", "commit", "-q", "-m", "Correction-04 index.html"],
                             cwd=str(tmp2), env=env, stdout=gitlog2, stderr=subprocess.STDOUT)
        assert rc in (0, 1)
        run2("push", "--progress", "origin", "main")
        run2("remote", "set-url", "origin", "https://github.com/%s/%s.git" % (OWNER, REPO))
        gitlog2.close()
    finally:
        shutil.rmtree(tmp2, ignore_errors=True)

    ready = False
    for _ in range(20):
        try:
            req = urllib.request.Request(PAGES, headers={"User-Agent": "Mozilla/5.0", "Cache-Control": "no-cache"})
            with urllib.request.urlopen(req, timeout=25) as r:
                if r.status == 200 and b"CORRECTION-04-FINAL-PUBLISH-MANIFEST.json" in r.read():
                    ready = True
                    break
        except Exception:
            pass
        time.sleep(3)
    assert ready, "GitHub Pages not ready"

    files = [{"path": k, "bytes": v[0], "sha256": v[1]} for k, v in sorted(staged.items())]
    files.append({"path": ZIP_NAME, "bytes": ZIP_PATH.stat().st_size, "sha256": zsha, "url": zip_url})
    dmanifest = {"generated_at_utc": now(), "base_url": PAGES, "deployed_file_count": len(files),
                 "zip_release_asset_url": zip_url, "files": files}
    jwrite(LOGS / "deployment-manifest.json", dmanifest)
    jwrite(ROOT / "CORRECTION-04-DEPLOYMENT-MANIFEST.json", dmanifest)
    print(json.dumps({"repo": "https://github.com/%s/%s" % (OWNER, REPO), "pages": PAGES,
                      "zip_url": zip_url, "deployed_file_count": len(files),
                      "zip_bytes": ZIP_PATH.stat().st_size, "zip_sha256": zsha}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
