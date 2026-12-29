#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Correction-02 p6: non-overwriting GitHub Pages deployment + HTTP/SHA-256 verification.

Uses the local cached GitHub credential via `git credential fill` (never printed).
Creates a NEW dedicated repository; never modifies the Correction-01 repository or site.
"""
import concurrent.futures
import datetime as dt
import hashlib
import html
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request

from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import portable_paths as pp
ROOT = Path(__file__).resolve().parent.parent
DESK = ROOT.parent
ZIP_PATH = pp.discover_archive(ROOT) or (ROOT / "FINAL-ARCHIVE.zip")
LOGS = os.path.join(ROOT, "03-logs")
OWNER = "t528490844-wq"
REPO = "dlos-glm-phase2-stability-evidence-final-closure-02-correction-02"
PAGES = "https://%s.github.io/%s/" % (OWNER, REPO)
VERSION = "p6_deploy_and_verify.py/1.0"


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def walk(root):
    out = {}
    for dp, _dn, fn in os.walk(root):
        for f in fn:
            p = os.path.join(dp, f)
            out[os.path.relpath(p, root).replace(os.sep, "/")] = (os.path.getsize(p), sha256(p))
    return dict(sorted(out.items()))


def jwrite(p, obj):
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write("\n")


def get_token():
    out = subprocess.check_output(["git", "credential", "fill"],
                                  input=b"protocol=https\nhost=github.com\n\n")
    vals = {}
    for l in out.decode("utf-8").splitlines():
        if "=" in l:
            k, v = l.split("=", 1)
            vals[k] = v
    assert vals.get("username") == OWNER, vals.get("username")
    assert vals.get("password"), "no cached GitHub token"
    return vals["password"]


def api(method, path, token, payload=None):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request("https://api.github.com" + path, data=data, method=method,
                                 headers={"Authorization": "token " + token,
                                          "Accept": "application/vnd.github+json",
                                          "User-Agent": "correction-02-deploy"})
    try:
        with urllib.request.urlopen(req, timeout=45) as r:
            body = r.read()
            return r.status, json.loads(body) if body else {}
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8", "replace") or "{}")


def ensure_repo(token):
    status, body = api("GET", "/repos/%s/%s" % (OWNER, REPO), token)
    created = False
    if status == 404:
        status, body = api("POST", "/user/repos", token, {
            "name": REPO, "private": False,
            "description": "DLOS-GLM Phase2 stability evidence FINAL-CLOSURE-02 CORRECTION-02 (GPT-readable)",
            "auto_init": False,
        })
        created = True
        if status not in (200, 201):
            raise RuntimeError("create repo failed: %s %s" % (status, body))
    elif status != 200:
        raise RuntimeError("repo check failed: %s %s" % (status, body))
    return {"repo_created": created, "repo_url": "https://github.com/%s/%s" % (OWNER, REPO),
            "pages_url": PAGES}


def ensure_pages(token):
    ps, pb = api("GET", "/repos/%s/%s/pages" % (OWNER, REPO), token)
    pages_action = "existing"
    if ps == 404:
        ps, pb = api("POST", "/repos/%s/%s/pages" % (OWNER, REPO), token,
                     {"source": {"branch": "main", "path": "/"}})
        pages_action = "created"
        if ps not in (200, 201):
            raise RuntimeError("enable pages failed: %s %s" % (ps, pb))
    return pages_action


def index_html():
    return (
        "<!DOCTYPE html><html lang=\"zh-CN\"><head><meta charset=\"utf-8\">"
        "<title>DLOS-GLM FINAL-CLOSURE-02 CORRECTION-02 (GPT 审查入口)</title>"
        "<style>body{font-family:system-ui,sans-serif;max-width:1100px;margin:24px auto;padding:0 18px;line-height:1.6}"
        "code{word-break:break-all;background:#f4f6f8;padding:2px 4px}</style></head><body>"
        "<h1>DLOS-GLM Phase2 Stability Evidence FINAL-CLOSURE-02 CORRECTION-02</h1>"
        "<p>唯一权威发布目录 <a href=\"01-publish/README.md\">01-publish/README.md</a>（177 文件）。</p>"
        "<ul>"
        "<li><a href=\"05-reports/CORRECTION-02-EXECUTIVE-SUMMARY.md\">执行摘要</a></li>"
        "<li><a href=\"05-reports/CORRECTION-02-FINAL-REPORT.md\">最终报告</a></li>"
        "<li><a href=\"04-external-identity/FINAL-ARCHIVE-IDENTITY.json\">外部归档身份 JSON</a></li>"
        "<li><a href=\"04-external-identity/FINAL-ARCHIVE-SHA256.txt\">ZIP SHA-256 sidecar</a></li>"
        "<li><a href=\"04-external-identity/FINAL-PUBLISH-MANIFEST.json\">177 文件逐件清单</a></li>"
        "<li><a href=\"archive/DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-02.zip\">最终 ZIP 下载</a></li>"
        "</ul></body></html>\n"
    )


def deploy_files(token, meta):
    tmp = tempfile.mkdtemp(prefix="c2-deploy-work-")
    try:
        # copy exact Correction-02 directory contents (read-only source)
        for name in os.listdir(ROOT):
            s = os.path.join(ROOT, name)
            d = os.path.join(tmp, name)
            if os.path.isdir(s):
                shutil.copytree(s, d)
            else:
                shutil.copyfile(s, d)
        for dp, dn, fn in os.walk(tmp):
            for f in fn:
                os.chmod(os.path.join(dp, f), 0o666)
        with open(os.path.join(tmp, ".nojekyll"), "w", encoding="utf-8") as f:
            f.write("")
        with open(os.path.join(tmp, "index.html"), "w", encoding="utf-8", newline="\n") as f:
            f.write(index_html())
        os.makedirs(os.path.join(tmp, "archive"), exist_ok=True)
        shutil.copyfile(ZIP_PATH, os.path.join(tmp, "archive", os.path.basename(ZIP_PATH)))
        shutil.copyfile(ZIP_PATH + ".sha256", os.path.join(tmp, "archive", os.path.basename(ZIP_PATH) + ".sha256"))
        env = os.environ.copy()
        env["GIT_TERMINAL_PROMPT"] = "0"
        cmd = ["git"]
        gitlog = open(os.path.join(LOGS, "DEPLOYMENT-GIT-LOG.txt"), "w", encoding="utf-8")
        def run(*args):
            subprocess.check_call(cmd + list(args), cwd=tmp, env=env,
                                  stdout=gitlog, stderr=subprocess.STDOUT)
        run("init", "-q", "-b", "main")
        run("config", "user.name", "t528490844-wq")
        run("config", "user.email", "t528490844-wq@users.noreply.github.com")
        run("config", "core.autocrlf", "false")
        run("remote", "add", "origin", "https://%s:%s@github.com/%s/%s.git" % (OWNER, token, OWNER, REPO))
        # idempotent reruns: anchor on remote main if it already exists
        subprocess.call(cmd + ["fetch", "-q", "origin", "main"], cwd=tmp, env=env,
                        stdout=gitlog, stderr=subprocess.STDOUT)
        if os.path.isfile(os.path.join(tmp, ".git", "refs", "remotes", "origin", "main")):
            run("reset", "-q", "--soft", "origin/main")
        run("add", "-A")
        run("commit", "-q", "-m", "Correction-02 final archive identity chain freeze")
        run("push", "--progress", "origin", "main")
        # strip token from remote config immediately
        run("remote", "set-url", "origin", "https://github.com/%s/%s.git" % (OWNER, REPO))
        gitlog.close()
        return {"deployed_at_utc": now(), "repo": meta["repo_url"], "pages": meta["pages_url"],
                "files_pushed": len(walk(tmp)), "archive_download_url": PAGES + "archive/" + os.path.basename(ZIP_PATH)}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def http_check(item):
    rel, url, ref = item
    last = None
    for _ in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=60) as r:
                b = r.read()
                h = hashlib.sha256(b).hexdigest()
                return {"path": rel, "url": url, "http_status": r.status, "bytes": len(b),
                        "sha256": h, "matches": (r.status == 200 and len(b) == ref[0] and h == ref[1])}
        except Exception as e:
            last = str(e)[:160]
    return {"path": rel, "url": url, "http_status": "ERR", "bytes": 0, "sha256": None,
            "matches": False, "error": last}


def main():
    token = get_token()
    meta = ensure_repo(token)
    deploy = deploy_files(token, meta)
    meta["pages_action"] = ensure_pages(token)
    import time
    ready = False
    for _ in range(20):
        try:
            req = urllib.request.Request(PAGES, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=20) as r:
                if r.status == 200 and b"index.html" not in r.read(200):
                    ready = True
                    break
        except Exception:
            pass
        time.sleep(3)
    if not ready:
        raise RuntimeError("GitHub Pages not ready after deployment")
    pub = walk(os.path.join(ROOT, "01-publish"))
    ext = walk(os.path.join(ROOT, "04-external-identity"))
    reps = walk(os.path.join(ROOT, "05-reports"))
    items = [(p, PAGES + "01-publish/" + p, v) for p, v in pub.items()]
    items += [("04-external-identity/" + p, PAGES + "04-external-identity/" + p, v) for p, v in ext.items()]
    items += [("05-reports/" + p, PAGES + "05-reports/" + p, v) for p, v in reps.items()]
    zref = (os.path.getsize(ZIP_PATH), sha256(ZIP_PATH))
    items.append(("archive/" + os.path.basename(ZIP_PATH),
                  deploy["archive_download_url"], zref))
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        results = list(ex.map(http_check, items))
    bad = [r for r in results if not r["matches"]]
    pub_results = [r for r in results if r["path"] in pub]
    out = {
        "generated_at_utc": now(),
        "script_version": VERSION,
        "repo": meta["repo_url"],
        "pages_url": PAGES,
        "publish_base_url": PAGES + "01-publish/",
        "archive_download_url": deploy["archive_download_url"],
        "repo_created": meta["repo_created"],
        "pages_action": meta["pages_action"],
        "deployed_at_utc": deploy["deployed_at_utc"],
        "checked_files": len(results),
        "matched_files": len(results) - len(bad),
        "publish_files_checked": len(pub_results),
        "publish_files_matched": sum(1 for r in pub_results if r["matches"]),
        "mismatches": bad,
        "DEPLOYMENT_IDENTITY_STATUS": "PASS" if not bad and len(pub_results) == 177 else "FAIL",
        "note": "All URI fetches compared exact byte length and SHA-256 against frozen local files; HTTP 200 alone is not accepted.",
        "results": results,
    }
    jwrite(os.path.join(LOGS, "FINAL-DEPLOYMENT-VERIFICATION-LOG.json"), out)
    print(json.dumps({k: v for k, v in out.items() if k != "results"}, ensure_ascii=False, indent=1))
    return 0 if out["DEPLOYMENT_IDENTITY_STATUS"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
