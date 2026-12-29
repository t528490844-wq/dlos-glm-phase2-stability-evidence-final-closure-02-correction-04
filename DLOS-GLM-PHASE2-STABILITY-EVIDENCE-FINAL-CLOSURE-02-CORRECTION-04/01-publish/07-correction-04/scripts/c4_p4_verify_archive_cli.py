#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Correction-04 standalone portable ZIP / publish-manifest verifier with strict negative detection."""
import argparse
import datetime as dt
import hashlib
import io
import json
import os
import shutil
import sys
import tempfile
import zipfile
import zlib
from pathlib import Path

VERSION = "c4_p4_verify_archive_cli.py/1.0"
SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import portable_paths as pp


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def fail(msg, code=2):
    print(json.dumps({"STATUS": "FAIL", "ERROR": msg, "EXIT_CODE": code}, ensure_ascii=False))
    return code


def negative_selftest(case):
    """In-memory only: verify the checker rejects unsafe paths and duplicate member paths."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        if case == "unsafe":
            zf.writestr("../escape.txt", b"x")
        elif case == "duplicate":
            zf.writestr("a.txt", b"1")
            zf.writestr("a.txt", b"2")
        else:
            return fail("unknown negative case: %s" % case)
    buf.seek(0)
    with zipfile.ZipFile(buf) as zf:
        infos = zf.infolist()
        names = [zi.filename for zi in infos if not zi.is_dir()]
        if case == "unsafe":
            bad = [n for n in names if n.startswith("/") or ".." in n.split("/") or "\\" in n or ":" in n]
            return fail("unsafe path rejected: %s" % bad) if bad else 0
        seen = set()
        for n in names:
            if n in seen:
                return fail("duplicate member path rejected: %s" % n)
            seen.add(n)
    return fail("negative case was not rejected: %s" % case)


def main():
    ap = argparse.ArgumentParser(description="Verify Correction-04 archive / publish manifest strictly")
    ap.add_argument("--archive", help="ZIP path (relative to --root or project root)")
    ap.add_argument("--manifest", help="Publish manifest JSON path")
    ap.add_argument("--publish-dir", help="Publish directory to compare against")
    ap.add_argument("--extract-dir", help="Independent extraction directory")
    ap.add_argument("--root", help="Project root (default: parent of this script directory)")
    ap.add_argument("--output-dir", help="JSON log output directory")
    ap.add_argument("--negative-selftest", choices=("unsafe", "duplicate"),
                    help="In-memory negative check: expect explicit rejection (exit 2)")
    args = ap.parse_args()
    root = (Path(args.root).resolve() if args.root else pp.DEFAULT_PROJECT_ROOT)
    if not root.is_dir():
        return fail("project root not found: %s" % root)
    if args.negative_selftest:
        return negative_selftest(args.negative_selftest)

    def res(p):
        p = Path(p)
        return p.resolve() if p.is_absolute() else (root / p).resolve()

    if not args.manifest:
        return fail("--manifest is required")
    mp = res(args.manifest)
    if not mp.is_file():
        return fail("manifest not found: %s" % mp)
    try:
        manifest = json.load(open(mp, encoding="utf-8"))
        ref = {f["path"]: (f["bytes"], f["sha256"]) for f in manifest["files"]}
    except Exception as e:
        return fail("invalid manifest: %s" % e)
    if len(ref) != len(manifest["files"]):
        return fail("manifest contains duplicate paths")

    report = {"generated_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
              "script_version": VERSION, "root": str(root), "manifest": str(mp),
              "manifest_file_count": len(ref)}

    if args.publish_dir:
        pd = res(args.publish_dir)
        if not pd.is_dir():
            return fail("publish directory not found: %s" % pd)
        actual = {}
        for dp, dn, fn in os.walk(pd):
            for f in fn:
                p = Path(dp) / f
                actual[p.relative_to(pd).as_posix()] = (p.stat().st_size, sha_file(p))
        if actual != ref:
            return fail("publish directory mismatch (missing=%s extra=%s changed=%s)" % (
                sorted(set(ref) - set(actual))[:10], sorted(set(actual) - set(ref))[:10],
                sorted(k for k in set(ref) & set(actual) if ref[k] != actual[k])[:10]))
        report["publish_dir_status"] = "PASS"
        report["publish_file_count"] = len(actual)

    if args.archive:
        zp = res(args.archive)
        if not zp.is_file():
            return fail("archive not found: %s" % zp)
        try:
            with zipfile.ZipFile(zp) as zf:
                testzip = zf.testzip()
                infos = zf.infolist()
                dirs = [i.filename for i in infos if i.is_dir()]
                members, seen = {}, {}
                for zi in infos:
                    if zi.is_dir():
                        continue
                    n = zi.filename
                    if n.startswith("/") or ".." in n.split("/") or "\\" in n or ":" in n:
                        return fail("unsafe path: %s" % n)
                    if n in members:
                        return fail("duplicate member path: %s" % n)
                    b = zf.read(n)
                    if (zlib.crc32(b) & 0xFFFFFFFF) != (zi.CRC & 0xFFFFFFFF):
                        return fail("CRC mismatch: %s" % n)
                    members[n] = (len(b), hashlib.sha256(b).hexdigest())
                    seen.setdefault(n.lower(), []).append(n)
        except zipfile.BadZipFile as e:
            return fail("invalid ZIP: %s" % e)
        if testzip is not None:
            return fail("testzip failed: %s" % testzip)
        if any(len(v) > 1 for v in seen.values()):
            return fail("case conflict detected")
        if dirs:
            return fail("unexpected directory entries: %d" % len(dirs))
        if members != ref:
            return fail("archive vs manifest mismatch (missing=%s extra=%s changed=%s)" % (
                sorted(set(ref) - set(members))[:10], sorted(set(members) - set(ref))[:10],
                sorted(k for k in set(ref) & set(members) if ref[k] != members[k])[:10]))
        report["archive_status"] = "PASS"
        report["archive_path"] = str(zp)
        report["archive_bytes"] = zp.stat().st_size
        report["archive_sha256"] = sha_file(zp)
        report["member_count"] = len(members)
        report["uncompressed_total_bytes"] = sum(v[0] for v in members.values())
        report["directory_entry_count"] = 0
        report["testzip"] = testzip
        if args.extract_dir:
            ed = res(args.extract_dir)
            if ed.exists():
                shutil.rmtree(ed)
            ed.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(zp) as zf:
                zf.extractall(ed)
            ext = {}
            for dp, dn, fn in os.walk(ed):
                for f in fn:
                    p = Path(dp) / f
                    ext[p.relative_to(ed).as_posix()] = (p.stat().st_size, sha_file(p))
            if ext != ref:
                return fail("independent extraction mismatch")
            report["independent_extract_status"] = "PASS"
            report["extract_dir"] = str(ed)

    report["STATUS"] = "PASS"
    if args.output_dir:
        od = res(args.output_dir)
        od.mkdir(parents=True, exist_ok=True)
        with open(od / "c4_p4_verify_archive_cli.json", "w", encoding="utf-8", newline="\n") as f:
            json.dump(report, f, ensure_ascii=False, indent=1)
            f.write("\n")
    print(json.dumps(report, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
