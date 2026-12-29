#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Correction-03 p0: freeze Correction-02 input (self-locating root, no hardcoded absolute paths).

Layout (shallow to avoid Windows MAX_PATH):
  00-input-frozen/  exact copy of Correction-02 directory (404 files, read-only)
  FINAL-ARCHIVE.zip exact copy of Correction-02 final ZIP (read-only)
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import stat
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import portable_paths as pp

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_ROOT = pp.DEFAULT_PROJECT_ROOT
C2_NAME = "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-02"
ZIP_NAME = C2_NAME + ".zip"
VERSION = "c3_p0_freeze_input.py/1.0"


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
            out[os.path.relpath(p, root).replace(os.sep, "/")] = {"bytes": os.path.getsize(p), "sha256": sha256(p)}
    return dict(sorted(out.items()))


def jwrite(p, obj):
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write("\n")


def main():
    ap = argparse.ArgumentParser(description="Freeze Correction-02 input into Correction-03.")
    ap.add_argument("--root", default=str(DEFAULT_ROOT), help="Correction-03 root (default: parent of 02-scripts)")
    ap.add_argument("--c2-dir", default=None, help="Correction-02 source directory (default: sibling of --root)")
    ap.add_argument("--c2-zip", default=None, help="Correction-02 final ZIP (default: sibling of --c2-dir)")
    args = ap.parse_args()
    root = Path(args.root).resolve()
    c2_dir = Path(args.c2_dir).resolve() if args.c2_dir else (root.parent / C2_NAME).resolve()
    c2_zip = Path(args.c2_zip).resolve() if args.c2_zip else (c2_dir.parent / ZIP_NAME).resolve()
    if not c2_dir.is_dir() or not c2_zip.is_file():
        raise SystemExit("ERROR: Correction-02 input not found: dir=%s zip=%s" % (c2_dir, c2_zip))
    frozen = root / "00-input-frozen"
    frozen.mkdir(parents=True, exist_ok=True)
    src = walk(c2_dir)
    # exact file-by-file copy (no extra nested directory level)
    for rel, ref in src.items():
        s = c2_dir / rel.replace("/", os.sep)
        d = frozen / rel.replace("/", os.sep)
        d.parent.mkdir(parents=True, exist_ok=True)
        with open(d, "wb") as out, open(s, "rb") as inp:
            out.write(inp.read())
        assert d.stat().st_size == ref["bytes"] and sha256(d) == ref["sha256"], rel
        os.chmod(d, stat.S_IREAD | stat.S_IRGRP | stat.S_IROTH)
    cp = walk(frozen)
    assert src == cp, "frozen directory differs from Correction-02 input"
    dst_zip = root / "FINAL-ARCHIVE.zip"
    with open(dst_zip, "wb") as out, open(c2_zip, "rb") as inp:
        out.write(inp.read())
    os.chmod(dst_zip, stat.S_IREAD | stat.S_IRGRP | stat.S_IROTH)
    zsha, zsize = sha256(dst_zip), dst_zip.stat().st_size
    assert sha256(c2_zip) == zsha and c2_zip.stat().st_size == zsize
    assert zsha == "45c96d6d5ecc23623a60fc105d32b7818cf2ce0eabe2bf5641896718096c4ec1"
    assert zsize == 32561638
    # seed authoritative publish / external identity / logs from frozen input (byte-exact)
    for sub in ("01-publish", "04-external-identity", "03-logs"):
        target = root / sub
        target.mkdir(parents=True, exist_ok=True)
        for rel, ref in src.items():
            if not rel.startswith(sub + "/"):
                continue
            local_rel = rel[len(sub) + 1:]
            d = target / local_rel.replace("/", os.sep)
            d.parent.mkdir(parents=True, exist_ok=True)
            with open(c2_dir / rel.replace("/", os.sep), "rb") as inp, open(d, "wb") as out:
                out.write(inp.read())
            assert d.stat().st_size == ref["bytes"] and sha256(d) == ref["sha256"]
    out = {
        "generated_at_utc": now(), "script_version": VERSION,
        "input_c2_dir": str(c2_dir).replace("\\", "/"),
        "input_c2_zip": str(c2_zip).replace("\\", "/"),
        "frozen_dir": str(frozen).replace("\\", "/"),
        "frozen_zip": str(dst_zip).replace("\\", "/"),
        "input_file_count": len(src), "input_total_bytes": sum(v["bytes"] for v in src.values()),
        "frozen_exact_match": src == cp, "frozen_readonly_files": len(cp) + 1,
        "zip_size_bytes": zsize, "zip_sha256": zsha,
        "INPUT_BASELINE_STATUS": "PASS", "files": src,
    }
    jwrite(root / "03-logs" / "C3-INPUT-FREEZE-LOG.json", out)
    print(json.dumps({k: v for k, v in out.items() if k != "files"}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
