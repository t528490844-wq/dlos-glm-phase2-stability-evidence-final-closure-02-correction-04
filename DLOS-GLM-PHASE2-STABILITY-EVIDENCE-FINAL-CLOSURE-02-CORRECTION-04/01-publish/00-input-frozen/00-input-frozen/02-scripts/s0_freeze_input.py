# -*- coding: utf-8 -*-
"""Correction-01 Step 0: read-only freeze of the Final Closure-02 input package.

Copies all published files verbatim into 00-input-frozen/, records the input ZIP
identity and a per-file SHA-256 ledger, and marks the frozen copy read-only.
Never modifies the original Final Closure-02 directory or ZIP.
"""
import datetime
import hashlib
import json
import os
import shutil
import stat
import sys
import zipfile

DESK = r"C:/Users/SHAONVDEMENG/Desktop"
ORIG_DIR = os.path.join(DESK, "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02")
ORIG_ZIP = ORIG_DIR + ".zip"
ORIG_SIDECAR = ORIG_ZIP + ".sha256"
ROOT = os.path.join(DESK, "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01")
FROZEN = os.path.join(ROOT, "00-input-frozen")
PUBLISH = os.path.join(ROOT, "01-publish")
OUT = os.path.join(ROOT, "INPUT-IDENTITY.json")

EXPECTED_ZIP_BYTES = 16224061
EXPECTED_ZIP_SHA = "ba3db79bc35bbebc89413554abb6cfdc396084f64e01439448ea29f5dd1a4693"


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def walk_files(root):
    out = {}
    for dp, dn, fn in os.walk(root):
        for f in fn:
            p = os.path.join(dp, f)
            rel = os.path.relpath(p, root).replace(os.sep, "/")
            out[rel] = (os.path.getsize(p), sha_file(p))
    return dict(sorted(out.items()))


def set_readonly_tree(root):
    changed = 0
    for dp, dn, fn in os.walk(root):
        for f in fn:
            p = os.path.join(dp, f)
            mode = os.stat(p).st_mode
            os.chmod(p, mode & ~stat.S_IWRITE)
            changed += 1
    return changed


def main():
    os.makedirs(FROZEN, exist_ok=True)
    os.makedirs(PUBLISH, exist_ok=True)
    zip_bytes = os.path.getsize(ORIG_ZIP)
    zip_sha = sha_file(ORIG_ZIP)
    assert zip_bytes == EXPECTED_ZIP_BYTES, (zip_bytes, EXPECTED_ZIP_BYTES)
    assert zip_sha == EXPECTED_ZIP_SHA, (zip_sha, EXPECTED_ZIP_SHA)

    sidecar = open(ORIG_SIDECAR, "r", encoding="utf-8").read().strip()
    sidecar_ok = sidecar.startswith(zip_sha + " ")

    with zipfile.ZipFile(ORIG_ZIP) as zf:
        names = zf.namelist()
        testzip = zf.testzip()
        zip_member_hashes = {n: hashlib.sha256(zf.read(n)).hexdigest() for n in names}
        zip_member_sizes = {n: zf.getinfo(n).file_size for n in names}

    orig_files = walk_files(ORIG_DIR)
    # Copy verbatim into frozen and publish staging (publish will be revised later)
    for rel, (sz, h) in orig_files.items():
        src = os.path.join(ORIG_DIR, rel.replace("/", os.sep))
        dst = os.path.join(FROZEN, rel.replace("/", os.sep))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(src, dst)
        assert os.path.getsize(dst) == sz and sha_file(dst) == h, rel
    # Stage exact baseline into 01-publish as well
    for rel in orig_files:
        src = os.path.join(FROZEN, rel.replace("/", os.sep))
        dst = os.path.join(PUBLISH, rel.replace("/", os.sep))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(src, dst)

    frozen_files = walk_files(FROZEN)
    assert frozen_files == orig_files, "frozen copy differs from original"

    # Verify ZIP members correspond to the published files
    prefix = "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02/"
    zip_rel = {n[len(prefix):]: (zip_member_sizes[n], zip_member_hashes[n]) for n in names if n.startswith(prefix)}
    zip_matches_dir = zip_rel == orig_files and len(zip_rel) == len(names)

    ro_count = set_readonly_tree(FROZEN)
    ledger_lines = ["%s  %d  %s" % (rel, sz, h) for rel, (sz, h) in frozen_files.items()]
    fingerprint = hashlib.sha256(("\n".join(ledger_lines) + "\n").encode("utf-8")).hexdigest()

    out = {
        "schema": "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01/input-identity/v1",
        "task": "DLOS-GLM-VISUAL-LIFE-ENGINE-ROUND03-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01",
        "generated_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "input_zip": {
            "path": ORIG_ZIP.replace("\\", "/"),
            "bytes": zip_bytes,
            "sha256": zip_sha,
            "sidecar_text": sidecar,
            "sidecar_matches": sidecar_ok,
            "member_count": len(names),
            "testzip": testzip,
            "members_match_published_dir": zip_matches_dir,
        },
        "input_dir": {
            "path": ORIG_DIR.replace("\\", "/"),
            "file_count": len(orig_files),
            "total_bytes": sum(sz for sz, h in orig_files.values()),
            "fingerprint_sha256_over_sorted_path_bytes_sha256": fingerprint,
            "frozen_copy_path": FROZEN.replace("\\", "/"),
            "frozen_copy_matches": frozen_files == orig_files,
            "frozen_readonly_files": ro_count,
        },
        "files": [{"path": rel, "bytes": sz, "sha256": h} for rel, (sz, h) in frozen_files.items()],
        "read_only_guarantee": "Original Final Closure-02 dir/ZIP untouched; 00-input-frozen marked read-only; all work performed in 01-publish and package root.",
    }
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(json.dumps({
        "zip_bytes": zip_bytes, "zip_sha256": zip_sha, "sidecar_ok": sidecar_ok,
        "members": len(names), "testzip": testzip, "zip_matches_dir": zip_matches_dir,
        "files": len(orig_files), "total_bytes": out["input_dir"]["total_bytes"],
        "frozen_ok": frozen_files == orig_files, "readonly_files": ro_count,
    }, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
