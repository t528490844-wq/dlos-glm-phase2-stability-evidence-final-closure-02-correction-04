#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Correction-02 p4: independent extraction and file-by-file verification.

Extraction directory is outside the build directory (system temp by default or
--extract-dir). Every status is computed from actual ZIP and extracted bytes.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import shutil
import sys
import tempfile
import zipfile

from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import portable_paths as pp

VERSION = "p4_verify_archive.py/2.0-portable"


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def walk(root):
    out = {}
    dirs = set()
    for dp, dn, fn in os.walk(root):
        for d in dn:
            dirs.add(os.path.relpath(os.path.join(dp, d), root).replace(os.sep, "/"))
        for f in fn:
            p = os.path.join(dp, f)
            out[os.path.relpath(p, root).replace(os.sep, "/")] = (os.path.getsize(p), sha256(p))
    return dict(sorted(out.items())), dirs


def jwrite(p, obj):
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write("\n")


def verify_sums(path, base_dir, expected_map, exclude=()):
    lines = [l for l in open(path, encoding="utf-8").read().splitlines() if l.strip()]
    rows = {}
    bad = []
    for l in lines:
        parts = l.split("  ", 2)
        if len(parts) == 3:
            rel, sz, h = parts[0], int(parts[1]), parts[2]
        elif len(parts) == 2:
            h, rel = parts[0], parts[1]
            sz = expected_map[rel][0] if rel in expected_map else None
        else:
            bad.append({"line": l, "reason": "unparsable"})
            continue
        rows[rel] = (sz, h)
        if expected_map.get(rel) != (sz, h):
            bad.append({"path": rel, "expected": expected_map.get(rel), "listed": (sz, h)})
    missing = sorted(set(expected_map) - set(rows) - set(exclude))
    extra = sorted(set(rows) - set(expected_map))
    return {"entries": len(rows), "mismatches": bad, "missing": missing, "extra": extra,
            "status": "PASS" if not bad and not missing and not extra else "FAIL"}


def main():
    ap = argparse.ArgumentParser(description="Portable independent ZIP extraction and file-by-file verification.")
    pp.add_common_args(ap)
    ap.add_argument("--extract-dir", default=None,
                    help="Extraction directory (default: system temp outside project root); relative resolves against --root.")
    args = ap.parse_args()
    try:
        ctx = pp.resolve_context(args)
    except pp.PathError as e:
        pp.fail(str(e))
    ROOT, PUBLISH, ZIP_PATH, LOGS = ctx["root"], ctx["publish"], ctx["archive"], ctx["output"]
    pub, pub_dirs = walk(PUBLISH)
    zsha = sha256(ZIP_PATH)
    zsize = os.path.getsize(ZIP_PATH)
    started = now()

    tmp = pp._resolve(args.extract_dir, ROOT) if args.extract_dir else Path(tempfile.mkdtemp(prefix="c3-verify-extract-"))
    own_tmp = args.extract_dir is None
    os.makedirs(tmp, exist_ok=True)
    try:
        with zipfile.ZipFile(ZIP_PATH) as zf:
            infos = zf.infolist()
            names = zf.namelist()
            testzip = zf.testzip()
            # CRC check per member by reading actual decompressed bytes
            crc_fail = []
            for zi in infos:
                if zi.is_dir():
                    continue
                data = zf.read(zi.filename)
                import zlib
                if len(data) != zi.file_size or (zlib.crc32(data) & 0xFFFFFFFF) != zi.CRC:
                    crc_fail.append(zi.filename)
            zf.extractall(tmp)
        dir_entries = [n for n in names if n.endswith("/")]
        duplicates = sorted({n for n in names if names.count(n) > 1})
        unsafe = sorted(n for n in names if n.startswith("/") or "\\" in n or ".." in n.split("/"))
        lower = [n.lower() for n in names]
        case_conflicts = sorted({n for n in names if lower.count(n.lower()) > 1})
        ext, ext_dirs = walk(tmp)
        size_mism = sorted(p for p in pub if p in ext and pub[p][0] != ext[p][0])
        sha_mism = sorted(p for p in pub if p in ext and pub[p][1] != ext[p][1])
        missing = sorted(set(pub) - set(ext))
        extra = sorted(set(ext) - set(pub))
        member_map_ok = (names == sorted(pub) and len(infos) == len(pub) and not dir_entries)
        dir_struct_ok = (pub_dirs == ext_dirs)
        sums = verify_sums(os.path.join(PUBLISH, "SHA256SUMS.txt"), PUBLISH, pub,
                           exclude=("SHA256SUMS.txt", "CORRECTION-01-ARCHIVE-IDENTITY.json"))
        ident = json.load(open(os.path.join(PUBLISH, "CORRECTION-01-ARCHIVE-IDENTITY.json"), encoding="utf-8"))
        ident_rows = {m["path"]: (m["bytes"], m["sha256"]) for m in ident["members"]}
        ident_bad = [p for p, v in ident_rows.items()
                     if v[1] is not None and pub.get(p) != v]
        ident_self = [m for m in ident["members"] if m.get("self_reference") is True]
        ident_self_ok = (len(ident_self) == 1
                         and ident_self[0]["path"] == "CORRECTION-01-ARCHIVE-IDENTITY.json"
                         and ident_self[0]["sha256"] is None
                         and ident_self[0]["bytes"] == pub["CORRECTION-01-ARCHIVE-IDENTITY.json"][0])
        verdict = {
            "ARCHIVE_CRC_STATUS": "PASS" if not crc_fail and testzip is None else "FAIL",
            "ARCHIVE_TESTZIP_STATUS": "PASS" if testzip is None else "FAIL",
            "DUPLICATE_PATH_STATUS": "PASS" if not duplicates else "FAIL",
            "PATH_SAFETY_STATUS": "PASS" if not unsafe and not case_conflicts and not dir_entries else "FAIL",
            "EXTRACTION_STATUS": "PASS" if not missing and not extra else "FAIL",
            "FILE_BY_FILE_SIZE_STATUS": "PASS" if not size_mism else "FAIL",
            "FILE_BY_FILE_SHA256_STATUS": "PASS" if not sha_mism else "FAIL",
            "ARCHIVE_MEMBER_MAPPING_STATUS": "PASS" if member_map_ok and dir_struct_ok else "FAIL",
            "SELF_REFERENCE_POLICY_STATUS": "PASS" if ident_self_ok and sums["status"] == "PASS" else "FAIL",
        }
        out = {
            "generated_at_utc": now(),
            "verification_started_at_utc": started,
            "script_version": VERSION,
            "verification_dir": str(tmp).replace("\\", "/"),
            "path_context": {"root": str(ROOT).replace("\\", "/"),
                             "publish": str(PUBLISH).replace("\\", "/"),
                             "archive": str(ZIP_PATH).replace("\\", "/"),
                             "output": str(LOGS).replace("\\", "/")},
            "verification_dir_outside_build_dir": os.path.commonpath([os.path.abspath(tmp), os.path.abspath(ROOT)]) != os.path.abspath(ROOT),
            "archive_filename": os.path.basename(ZIP_PATH),
            "archive_size_bytes": zsize,
            "archive_sha256": zsha,
            "archive_member_count": len(infos),
            "archive_directory_entry_count": len(dir_entries),
            "archive_uncompressed_total_bytes": sum(i.file_size for i in infos),
            "publish_file_count": len(pub),
            "publish_total_bytes": sum(v[0] for v in pub.values()),
            "extracted_file_count": len(ext),
            "extracted_total_bytes": sum(v[0] for v in ext.values()),
            "testzip": testzip,
            "crc_failures": crc_fail,
            "duplicate_members": duplicates,
            "unsafe_paths": unsafe,
            "case_conflict_paths": case_conflicts,
            "size_mismatches": size_mism,
            "sha256_mismatches": sha_mism,
            "missing_extracted_files": missing,
            "extra_extracted_files": extra,
            "directory_structure_match": dir_struct_ok,
            "sha256sums_check": sums,
            "identity_member_check": {"entries": len(ident_rows), "mismatches": ident_bad,
                                      "self_reference_entry": ident_self[0] if ident_self else None,
                                      "self_reference_ok": ident_self_ok,
                                      "root_total_bytes": ident["publish_total_bytes"]},
            "statuses": verdict,
            "all_verification_checks_passed": all(v == "PASS" for v in verdict.values()),
        }
        jwrite(os.path.join(LOGS, "FINAL-ARCHIVE-VERIFICATION-LOG.json"), out)
        jwrite(os.path.join(LOGS, "FINAL-HASH-VERIFICATION-LOG.json"), {
            "generated_at_utc": out["generated_at_utc"],
            "script_version": VERSION,
            "archive_sha256": zsha,
            "publish_files": len(pub),
            "extracted_files": len(ext),
            "file_by_file_sha256_status": verdict["FILE_BY_FILE_SHA256_STATUS"],
            "sha256sums_status": sums["status"],
            "identity_member_status": "PASS" if not ident_bad and ident_self_ok else "FAIL",
            "mismatches": sha_mism + ident_bad + sums["mismatches"],
        })
        print(json.dumps(verdict, ensure_ascii=False, indent=1))
        return 0 if out["all_verification_checks_passed"] else 1
    finally:
        if own_tmp:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
