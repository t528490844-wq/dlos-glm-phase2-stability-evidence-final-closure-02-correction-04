#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Correction-04 p3: build publish manifest, final outer ZIP, external identity, sidecar and member list (strict DAG)."""
import datetime as dt
import hashlib
import json
import os
import shutil
import sys
import tempfile
import zipfile
import zlib
from pathlib import Path

VERSION = "c4_p3_build_manifest_and_archive.py/1.0"
ROOT = Path(__file__).resolve().parent.parent
DESK = ROOT.parent
PUB = ROOT / "01-publish"
EXT = ROOT / "04-external-identity"
LOGS = ROOT / "03-logs"
ZIP_NAME = "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-04.zip"
ZIP_PATH = DESK / ZIP_NAME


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


def walk(root):
    out = {}
    for dp, dn, fn in os.walk(root):
        for f in fn:
            p = Path(dp) / f
            out[p.relative_to(root).as_posix()] = {"path": p.relative_to(root).as_posix(),
                                                   "bytes": p.stat().st_size, "sha256": sha_file(p)}
    return dict(sorted(out.items()))


def main():
    assert PUB.is_dir()
    EXT.mkdir(parents=True, exist_ok=True)
    LOGS.mkdir(parents=True, exist_ok=True)
    pub = walk(PUB)
    assert len(pub) > 0

    # Publish manifest is external to the publish set: 100% coverage, zero self-reference.
    manifest = {
        "generated_at_utc": now(), "script_version": VERSION, "schema_version": "1.0",
        "manifest_type": "CORRECTION-04-FINAL-PUBLISH-MANIFEST",
        "covered_directory": "01-publish",
        "self_reference_policy": "Manifest is stored outside 01-publish; it covers 100% of publish files and has no self-reference.",
        "file_count": len(pub), "total_bytes": sum(v["bytes"] for v in pub.values()),
        "duplicate_paths": 0, "case_conflicts": 0, "unsafe_paths": 0,
        "files": list(pub.values()),
    }
    jwrite(EXT / "CORRECTION-04-FINAL-PUBLISH-MANIFEST.json", manifest)
    jwrite(ROOT / "CORRECTION-04-FINAL-PUBLISH-MANIFEST.json", manifest)

    # Deterministic ZIP: sorted paths, fixed 1980-01-01 timestamp, DEFLATE level 6, UTF-8 flag.
    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6,
                         allowZip64=True) as zf:
        for rel in sorted(pub):
            data = (PUB / rel).read_bytes()
            assert len(data) == pub[rel]["bytes"] and hashlib.sha256(data).hexdigest() == pub[rel]["sha256"]
            zi = zipfile.ZipInfo(filename=rel, date_time=(1980, 1, 1, 0, 0, 0))
            zi.create_system = 3
            zi.external_attr = 0o644 << 16
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.flag_bits |= 0x800
            zf.writestr(zi, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)

    # Independent re-read of the final ZIP (never trust in-memory build variables).
    zsha = sha_file(ZIP_PATH)
    zsize = ZIP_PATH.stat().st_size
    members, dir_entries, seen_lower = {}, [], {}
    with zipfile.ZipFile(ZIP_PATH) as zf:
        testzip = zf.testzip()
        infos = zf.infolist()
        for zi in infos:
            if zi.is_dir():
                dir_entries.append(zi.filename)
                continue
            b = zf.read(zi.filename)
            crc_ok = (zlib.crc32(b) & 0xFFFFFFFF) == (zi.CRC & 0xFFFFFFFF)
            members[zi.filename] = {"path": zi.filename, "bytes": len(b),
                                    "sha256": hashlib.sha256(b).hexdigest(), "crc_ok": crc_ok,
                                    "crc": zi.CRC & 0xFFFFFFFF}
            seen_lower.setdefault(zi.filename.lower(), []).append(zi.filename)
    assert testzip is None and all(m["crc_ok"] for m in members.values())
    assert len(members) == len(pub) and set(members) == set(pub)
    for k, v in members.items():
        assert v["bytes"] == pub[k]["bytes"] and v["sha256"] == pub[k]["sha256"]
    unsafe = [k for k in members if k.startswith("/") or ".." in k.split("/") or "\\" in k or ":" in k]
    case_conflicts = [v for v in seen_lower.values() if len(v) > 1]
    assert not unsafe and not case_conflicts and not dir_entries

    # External sidecar: algorithm, filename, size, SHA, timestamp.
    sidecar = (
        "# Correction-04 Final Outer Archive SHA-256 Sidecar\n"
        "algorithm: SHA-256\n"
        "filename: " + ZIP_NAME + "\n"
        "size_bytes: " + str(zsize) + "\n"
        "sha256: " + zsha + "\n"
        "generated_at_utc: " + now() + "\n"
        "scope: Correction-04 outer delivery ZIP (NOT Correction-02 internal FINAL-ARCHIVE.zip)\n"
    )
    for p in (EXT / "CORRECTION-04-FINAL-ARCHIVE-SHA256.txt", DESK / "CORRECTION-04-FINAL-ARCHIVE-SHA256.txt"):
        p.write_text(sidecar, encoding="utf-8", newline="\n")

    # Member list: all required counters separated.
    lines = [
        "# CORRECTION-04 FINAL ARCHIVE MEMBER LIST",
        "# archive_filename: " + ZIP_NAME,
        "# archive_size_bytes: " + str(zsize),
        "# archive_sha256: " + zsha,
        "# member_count: " + str(len(members)),
        "# directory_entry_count: " + str(len(dir_entries)),
        "# uncompressed_total_bytes: " + str(sum(m["bytes"] for m in members.values())),
        "# duplicate_paths: 0",
        "# unsafe_paths: " + str(len(unsafe)),
        "# case_conflicts: " + str(len(case_conflicts)),
        "# format: path  bytes  sha256",
        "",
    ]
    lines += ["%s  %d  %s" % (members[k]["path"], members[k]["bytes"], members[k]["sha256"]) for k in sorted(members)]
    for p in (EXT / "CORRECTION-04-FINAL-ARCHIVE-MEMBER-LIST.txt", DESK / "CORRECTION-04-FINAL-ARCHIVE-MEMBER-LIST.txt"):
        p.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")

    ident = {
        "schema_version": "1.0",
        "artifact_name": ZIP_NAME,
        "artifact_type": "correction_delivery_archive",
        "correction_id": "CORRECTION-04",
        "archive_size_bytes": zsize,
        "archive_sha256": zsha,
        "member_count": len(members),
        "directory_entry_count": len(dir_entries),
        "uncompressed_total_bytes": sum(m["bytes"] for m in members.values()),
        "publish_file_count": len(pub),
        "publish_total_bytes": sum(v["bytes"] for v in pub.values()),
        "publish_manifest_sha256": sha_file(EXT / "CORRECTION-04-FINAL-PUBLISH-MANIFEST.json"),
        "member_manifest_sha256": sha_file(EXT / "CORRECTION-04-FINAL-ARCHIVE-MEMBER-LIST.txt"),
        "sidecar_sha256": sha_file(EXT / "CORRECTION-04-FINAL-ARCHIVE-SHA256.txt"),
        "build_timestamp_utc": now(),
        "verification_status": "PENDING_INDEPENDENT_VERIFICATION",
        "self_reference_policy": "Whole-ZIP SHA-256 is recorded only outside the ZIP; internal stub declares self_reference=true and null whole-ZIP hash.",
        "python_version": sys.version.split()[0],
        "platform": sys.platform,
        "compression": "ZIP_DEFLATED level 6, deterministic sorted order, 1980-01-01 timestamps, UTF-8 filename flag",
        "crc_all_ok": True, "testzip": testzip,
        "duplicate_paths": 0, "unsafe_paths": len(unsafe), "case_conflicts": len(case_conflicts),
        "correction_02_original_zip": {
            "filename": "FINAL-ARCHIVE.zip", "size_bytes": 32561638,
            "sha256": "45c96d6d5ecc23623a60fc105d32b7818cf2ce0eabe2bf5641896718096c4ec1",
            "role": "Historical input inside publish; distinct from Correction-04 outer ZIP."
        },
        "correction_03_uploaded_zip": {
            "filename": "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-03.zip",
            "size_bytes": 130508759,
            "sha256": "eb693ec404dc55f3775cac8e2a42e5e40942bbea88bda2e481fb3e6b4669654c",
            "role": "Frozen input; distinct from Correction-04 outer ZIP."
        },
    }
    for p in (EXT / "CORRECTION-04-EXTERNAL-ARCHIVE-IDENTITY.json", DESK / "CORRECTION-04-EXTERNAL-ARCHIVE-IDENTITY.json"):
        jwrite(p, ident)
    jwrite(ROOT / "CORRECTION-04-FINAL-ARCHIVE-IDENTITY.json", ident)

    # Independent extraction into a separate temp directory + byte-for-byte comparison.
    tmp = Path(tempfile.mkdtemp(prefix="c4-independent-extract-"))
    try:
        with zipfile.ZipFile(ZIP_PATH) as zf:
            zf.extractall(tmp)
        ext = walk(tmp)
        assert ext == pub, "independent extraction mismatch"
        zsha_after = sha_file(ZIP_PATH)
        assert zsha_after == zsha
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    log = {
        "generated_at_utc": now(), "script_version": VERSION,
        "archive_filename": ZIP_NAME, "archive_size_bytes": zsize, "archive_sha256": zsha,
        "sha_before_extract": zsha, "sha_after_extract": zsha_after,
        "member_count": len(members), "publish_file_count": len(pub),
        "uncompressed_total_bytes": ident["uncompressed_total_bytes"],
        "independent_extract_dir": str(tmp), "independent_extract_verified": True,
        "crc_all_ok": True, "testzip": testzip, "unsafe_paths": len(unsafe),
        "case_conflicts": len(case_conflicts), "directory_entry_count": 0,
        "ARCHIVE_BUILD_STATUS": "PASS", "INDEPENDENT_EXTRACT_STATUS": "PASS",
    }
    jwrite(LOGS / "archive-build.log", log)
    jwrite(LOGS / "archive-verification.log", log)
    print(json.dumps({k: log[k] for k in ("archive_size_bytes", "archive_sha256", "member_count",
                                          "publish_file_count", "uncompressed_total_bytes",
                                          "ARCHIVE_BUILD_STATUS", "INDEPENDENT_EXTRACT_STATUS")},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
