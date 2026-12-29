#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Correction-04 standalone portable deployment verifier: HTTP 200 + byte/SHA-256 per file."""
import argparse
import concurrent.futures
import datetime as dt
import hashlib
import json
import sys
import time
import urllib.request
from pathlib import Path

VERSION = "c4_p5_verify_deployment.py/1.0"
SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import portable_paths as pp


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser(description="Verify deployed files byte-for-byte against local manifest")
    ap.add_argument("--manifest", required=True, help="JSON with base_url and files[{path,bytes,sha256,url?}]")
    ap.add_argument("--root", help="Project root")
    args = ap.parse_args()
    root = Path(args.root).resolve() if args.root else pp.DEFAULT_PROJECT_ROOT
    mp = Path(args.manifest)
    if not mp.is_absolute():
        mp = root / mp
    data = json.load(open(mp, encoding="utf-8"))
    base = data["base_url"].rstrip("/") + "/"
    files = data["files"]

    def one(item):
        rel, ref = item["path"], (item["bytes"], item["sha256"])
        url = item.get("url") or base + rel
        last = None
        for _ in range(4):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Cache-Control": "no-cache"})
                with urllib.request.urlopen(req, timeout=60) as r:
                    b = r.read()
                    h = hashlib.sha256(b).hexdigest()
                    return {"path": rel, "url": url, "http_status": r.status, "bytes": len(b),
                            "sha256": h, "matches": r.status == 200 and len(b) == ref[0] and h == ref[1]}
            except Exception as e:
                last = str(e)[:160]
                time.sleep(1)
        return {"path": rel, "url": url, "http_status": "ERR", "error": last, "matches": False}

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        results = list(ex.map(one, files))
    bad = [r for r in results if not r["matches"]]
    out = {
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "script_version": VERSION, "base_url": data["base_url"],
        "checked_files": len(results), "matched_files": len(results) - len(bad),
        "mismatches": bad, "results": results,
        "DEPLOYMENT_IDENTITY_STATUS": "PASS" if not bad else "FAIL",
    }
    outp = root / "03-logs" / "deployment-verification.log"
    outp.parent.mkdir(parents=True, exist_ok=True)
    with open(outp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(json.dumps({k: v for k, v in out.items() if k != "results"}, ensure_ascii=False, indent=1))
    return 0 if out["DEPLOYMENT_IDENTITY_STATUS"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
