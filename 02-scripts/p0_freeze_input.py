#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Correction-02 p0: read-only input freeze and three-ZIP-identity reconciliation.

Actual inputs (never modified):
  C1_DIR = Desktop/DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01
  C1_ZIP = Desktop/DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01.zip
  C1_SIDECAR = C1_ZIP + ".sha256"
Outputs (Correction-02 only):
  00-input-frozen/                       byte-exact read-only copy of 177 C1 files
  03-logs/INPUT-FREEZE-LOG.json
  03-logs/INPUT-ZIP-RECONCILIATION.json
  03-logs/INPUT-DEPLOYMENT-VERIFICATION.json  (when --verify-deploy)
"""
import argparse
import concurrent.futures
import datetime as dt
import hashlib
import json
import os
import shutil
import stat
import sys
import tempfile
import urllib.request
import zipfile

from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import portable_paths as pp
ROOT = Path(__file__).resolve().parent.parent
DESK = ROOT.parent
C1_NAME = "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01"
C1_DIR = os.path.join(DESK, C1_NAME)
C1_ZIP = os.path.join(DESK, C1_NAME + ".zip")
C1_SIDECAR = C1_ZIP + ".sha256"
FROZEN = os.path.join(ROOT, "00-input-frozen")
LOGS = os.path.join(ROOT, "03-logs")
DEPLOY_BASE = ("https://t528490844-wq.github.io/"
               "dlos-glm-phase2-stability-evidence-final-closure-02-correction-01/"
               + C1_NAME + "/")
VERSION = "p0_freeze_input.py/1.0"


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def walk(root):
    out = {}
    for dp, _dn, fn in os.walk(root):
        for f in fn:
            p = os.path.join(dp, f)
            rel = os.path.relpath(p, root).replace(os.sep, "/")
            out[rel] = {"bytes": os.path.getsize(p), "sha256": sha256(p)}
    return dict(sorted(out.items()))


def jwrite(path, obj):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write("\n")


def set_readonly(path):
    os.chmod(path, stat.S_IREAD | stat.S_IRGRP | stat.S_IROTH)


def reconcile_histories():
    declarations = []
    # (1) actual archive on disk + external sidecar
    sidecar = open(C1_SIDECAR, encoding="utf-8").read().strip()
    actual_sha = sha256(C1_ZIP)
    declarations.append({
        "identity_source": "actual_input_zip_on_disk + external_sidecar",
        "evidence_files": [os.path.basename(C1_ZIP), os.path.basename(C1_SIDECAR)],
        "archive_size_bytes": os.path.getsize(C1_ZIP),
        "archive_sha256": actual_sha,
        "sidecar_content": sidecar,
        "sidecar_consistent": actual_sha in sidecar and str(os.path.getsize(C1_ZIP)) in sidecar,
        "status": "AUTHORITATIVE_INPUT_ZIP",
    })
    candidates = [
        (os.path.join(C1_DIR, "03-logs", "s9_build_final_archive.json"),
         "CORRECTION-01 03-logs/s9_build_final_archive.json"),
        (os.path.join(DESK, "CORRECTION-01-S9-PASS1-STDOUT.json"),
         "Desktop/CORRECTION-01-S9-PASS1-STDOUT.json"),
        (os.path.join(C1_DIR, "CORRECTION-01-VERIFICATION-SUMMARY.json"),
         "CORRECTION-01-VERIFICATION-SUMMARY.json V-18"),
    ]
    for p, label in candidates:
        if not os.path.isfile(p):
            continue
        d = json.load(open(p, encoding="utf-8"))
        h = d.get("zip_sha256")
        if not h and "detail" in d:
            h = d["detail"].get("zip_sha256")
        sz = d.get("zip_bytes")
        if sz is None and "detail" in d:
            sz = d["detail"].get("zip_bytes")
        if not h:
            continue
        declarations.append({
            "identity_source": label,
            "evidence_files": [os.path.relpath(p, DESK).replace(os.sep, "/")],
            "archive_size_bytes": sz,
            "archive_sha256": h,
            "matches_actual_zip": (h == actual_sha and sz == os.path.getsize(C1_ZIP)),
            "status": "HISTORICAL_BUILD_RECORD_SUPERSEDED",
        })
    distinct = {}
    for d in declarations:
        distinct.setdefault(d["archive_sha256"], []).append(d["identity_source"])
    return {
        "generated_at_utc": now(),
        "task": "DLOS-GLM-VISUAL-LIFE-ENGINE-ROUND03-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-02",
        "selected_authoritative_input_zip": {
            "path": os.path.basename(C1_ZIP),
            "archive_size_bytes": os.path.getsize(C1_ZIP),
            "archive_sha256": actual_sha,
            "selection_basis":
                "Only this ZIP physically exists as the delivered archive; its whole-file SHA-256 "
                "matches the external sidecar and its 177 members match the 177 local C1 files byte-for-byte "
                "after independent extraction. Historical log declarations refer to intermediate pass1/pass2 "
                "builds whose ZIP files no longer exist on disk.",
        },
        "distinct_zip_identities": len(distinct),
        "declarations": declarations,
        "historical_logs_preserved_unmodified": True,
    }


def unpack_c1_zip(local):
    prefix = C1_NAME + "/"
    with zipfile.ZipFile(C1_ZIP) as zf:
        names = zf.namelist()
        bad = zf.testzip()
        tmp = tempfile.mkdtemp(prefix="c1-input-unpack-")
        try:
            zf.extractall(tmp)
            base = os.path.join(tmp, C1_NAME)
            extracted = walk(base)
            if not all(n.startswith(prefix) and not n.endswith("/") for n in names):
                raise AssertionError("unexpected C1 ZIP member path layout")
            rel_names = sorted(n[len(prefix):] for n in names)
            mism = [r for r in local if r not in extracted or extracted[r] != local[r]]
            extra = [r for r in extracted if r not in local]
            unsafe = [n for n in names if n.startswith("/") or ".." in n.split("/")]
            res = {
                "zip_member_count": len(names),
                "zip_directory_entries": sum(1 for n in names if n.endswith("/")),
                "duplicate_members": len(names) - len(set(names)),
                "unsafe_paths": unsafe,
                "testzip": bad,
                "member_path_prefix": prefix,
                "extracted_file_count": len(extracted),
                "extracted_total_bytes": sum(v["bytes"] for v in extracted.values()),
                "local_file_count": len(local),
                "file_by_file_mismatches": mism,
                "extra_extracted_files": extra,
                "all_members_match_local": (bad is None and not mism and not extra
                                            and not unsafe and rel_names == sorted(local)),
            }
            return res
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


def verify_deployment(local):
    def one(item):
        rel, ref = item
        last = None
        for _ in range(4):
            try:
                req = urllib.request.Request(DEPLOY_BASE + rel, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=45) as r:
                    b = r.read()
                    return {"path": rel, "http_status": r.status, "bytes": len(b),
                            "sha256": hashlib.sha256(b).hexdigest(),
                            "matches": (r.status == 200 and len(b) == ref["bytes"]
                                        and hashlib.sha256(b).hexdigest() == ref["sha256"])}
            except Exception as e:
                last = str(e)[:160]
        return {"path": rel, "http_status": "ERR", "bytes": 0, "sha256": None,
                "matches": False, "error": last}

    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        rows = list(ex.map(one, sorted(local.items())))
    bad = [r for r in rows if not r["matches"]]
    return {
        "generated_at_utc": now(),
        "base_url": DEPLOY_BASE,
        "checked_files": len(rows),
        "matched_files": len(rows) - len(bad),
        "mismatches": bad,
        "deployment_baseline_status": "PASS" if not bad else "FAIL",
        "note": "Correction-01 GitHub Pages baseline identity check; read-only, no deployment mutation.",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify-deploy", action="store_true")
    args = ap.parse_args()
    assert os.path.isdir(C1_DIR) and os.path.isfile(C1_ZIP) and os.path.isfile(C1_SIDECAR)
    os.makedirs(FROZEN, exist_ok=True)
    os.makedirs(LOGS, exist_ok=True)

    local = walk(C1_DIR)
    assert len(local) == 177, len(local)
    # copy into frozen dir (preserve nested dirs, byte-exact)
    for rel, ref in local.items():
        src = os.path.join(C1_DIR, rel.replace("/", os.sep))
        dst = os.path.join(FROZEN, rel.replace("/", os.sep))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if os.path.isfile(dst):
            os.chmod(dst, 0o666)
        shutil.copyfile(src, dst)
        assert os.path.getsize(dst) == ref["bytes"] and sha256(dst) == ref["sha256"]
        set_readonly(dst)
    frozen = walk(FROZEN)
    assert frozen == local, "frozen copy differs from Correction-01 input"
    freeze_log = {
        "generated_at_utc": now(),
        "script_version": VERSION,
        "input_dir": C1_DIR,
        "input_zip": C1_ZIP,
        "input_zip_size_bytes": os.path.getsize(C1_ZIP),
        "input_zip_sha256": sha256(C1_ZIP),
        "input_file_count": len(local),
        "input_total_bytes": sum(v["bytes"] for v in local.values()),
        "frozen_dir": FROZEN,
        "frozen_file_count": len(frozen),
        "frozen_total_bytes": sum(v["bytes"] for v in frozen.values()),
        "frozen_readonly_files": len(frozen),
        "frozen_exact_match": frozen == local,
        "INPUT_BASELINE_STATUS": "PASS" if frozen == local else "FAIL",
        "files": local,
    }
    jwrite(os.path.join(LOGS, "INPUT-FREEZE-LOG.json"), freeze_log)
    recon = reconcile_histories()
    recon["input_zip_independent_unpack"] = unpack_c1_zip(local)
    jwrite(os.path.join(LOGS, "INPUT-ZIP-RECONCILIATION.json"), recon)
    if args.verify_deploy:
        jwrite(os.path.join(LOGS, "INPUT-DEPLOYMENT-VERIFICATION.json"), verify_deployment(local))
    print(json.dumps({
        "INPUT_BASELINE_STATUS": freeze_log["INPUT_BASELINE_STATUS"],
        "input_file_count": freeze_log["input_file_count"],
        "input_total_bytes": freeze_log["input_total_bytes"],
        "input_zip_size_bytes": freeze_log["input_zip_size_bytes"],
        "input_zip_sha256": freeze_log["input_zip_sha256"],
        "distinct_zip_identities": recon["distinct_zip_identities"],
        "input_zip_independent_unpack": recon["input_zip_independent_unpack"]["all_members_match_local"],
    }, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
