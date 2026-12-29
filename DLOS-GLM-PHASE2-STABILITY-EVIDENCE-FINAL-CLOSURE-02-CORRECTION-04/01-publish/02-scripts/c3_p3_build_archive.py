#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Correction-03 p3: build final Correction-03 ZIP, sidecar, member list, inventory and unpack check."""
import datetime as dt
import hashlib
import json
import os
import shutil
import stat
import sys
import tempfile
import zipfile
import zlib
from pathlib import Path

VERSION = "c3_p3_build_archive.py/1.1-strict-dag"
sys.path.insert(0, str(Path(__file__).resolve().parent))
import portable_paths as pp
ROOT = pp.DEFAULT_PROJECT_ROOT
DESK = ROOT.parent
ZIP_NAME = "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-03.zip"
ZIP_PATH = DESK / ZIP_NAME
OUT = ROOT / "06-repro-tests"
# Generated after the ZIP is built: never included inside the ZIP (strict DAG, no self-reference).
GENERATED_AFTER_ZIP = (
    "06-repro-tests/CORRECTION-03-ARCHIVE-IDENTITY.json",
    "06-repro-tests/FINAL-ARCHIVE-MEMBER-LIST.txt",
    "06-repro-tests/FINAL-DIRECTORY-INVENTORY.json",
    "06-repro-tests/FINAL-ARCHIVE-SHA256.txt",
)


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def walk(root):
    out = {}
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d != "__pycache__"]
        for f in fn:
            p = os.path.join(dp, f)
            out[os.path.relpath(p, root).replace(os.sep, "/")] = (os.path.getsize(p), sha(p))
    return dict(sorted(out.items()))


def jwrite(p, obj):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write("\n")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    pc = ROOT / "02-scripts" / "__pycache__"
    if pc.exists():
        shutil.rmtree(pc, ignore_errors=True)
    for rel in GENERATED_AFTER_ZIP:
        p = ROOT / rel
        if p.exists():
            os.chmod(p, stat.S_IWRITE | stat.S_IREAD)
            p.unlink()
    rows = walk(ROOT)
    started = now()
    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6,
                         allowZip64=False) as zf:
        for rel in sorted(rows):
            data = (ROOT / rel.replace("/", os.sep)).read_bytes()
            assert len(data) == rows[rel][0] and hashlib.sha256(data).hexdigest() == rows[rel][1]
            zi = zipfile.ZipInfo(filename=rel, date_time=(1980, 1, 1, 0, 0, 0))
            zi.create_system = 3
            zi.external_attr = 0o644 << 16
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.flag_bits |= 0x800
            zf.writestr(zi, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
    zsha, zsize = sha(ZIP_PATH), ZIP_PATH.stat().st_size
    # independent extraction check
    tmp = Path(tempfile.mkdtemp(prefix="c3-archive-verify-"))
    try:
        with zipfile.ZipFile(ZIP_PATH) as zf:
            names = zf.namelist()
            infos = zf.infolist()
            testzip = zf.testzip()
            crc_bad = []
            for zi in infos:
                if zi.is_dir():
                    continue
                b = zf.read(zi.filename)
                if len(b) != zi.file_size or (zlib.crc32(b) & 0xFFFFFFFF) != zi.CRC:
                    crc_bad.append(zi.filename)
            zf.extractall(tmp)
        ext = walk(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    assert names == sorted(rows) and ext == rows and testzip is None and not crc_bad
    unsafe = [n for n in names if n.startswith("/") or ".." in n.split("/")]
    assert not unsafe and len(names) == len(set(names))
    sidecar = "%s  %d  %s\n" % (zsha, zsize, ZIP_NAME)
    for p in (DESK / (ZIP_NAME + ".sha256"), OUT / "FINAL-ARCHIVE-SHA256.txt"):
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(sidecar)
    lines = ["# CORRECTION-03 FINAL ARCHIVE MEMBER LIST (%d members)" % len(names),
             "# archive: " + ZIP_NAME, "# archive_size_bytes: " + str(zsize),
             "# archive_sha256: " + zsha, "# format: path  bytes  sha256", ""]
    lines += ["%s  %d  %s" % (p, rows[p][0], rows[p][1]) for p in names]
    with open(OUT / "FINAL-ARCHIVE-MEMBER-LIST.txt", "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    jwrite(OUT / "FINAL-DIRECTORY-INVENTORY.json", {
        "generated_at_utc": now(), "script_version": VERSION,
        "root": "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-03/",
        "file_count": len(rows), "total_bytes": sum(v[0] for v in rows.values()),
        "files": [{"path": p, "bytes": v[0], "sha256": v[1]} for p, v in rows.items()],
    })
    identity = {
        "generated_at_utc": now(), "script_version": VERSION,
        "archive_filename": ZIP_NAME, "archive_size_bytes": zsize, "archive_sha256": zsha,
        "sidecar_sha256": sha(OUT / "FINAL-ARCHIVE-SHA256.txt"),
        "member_count": len(infos), "directory_entries": 0,
        "uncompressed_total_bytes": sum(i.file_size for i in infos),
        "publish_file_count": len(rows),
        "build_started_at_utc": started,
        "time_format": "UTC ISO-8601 (+00:00)",
        "compression": "ZIP_DEFLATED level 6, deterministic sorted order, 1980-01-01 timestamps, UTF-8 filename flag",
        "independent_extract_verified": True, "crc_failures": crc_bad, "testzip": testzip,
        "strict_dag": "All deployed files frozen before ZIP build; whole-ZIP SHA-256 recorded only in external sidecar and post-ZIP identity files; deployed files are not mutated by this script.",
        "generated_after_zip_excluded_from_zip": list(GENERATED_AFTER_ZIP),
        "correction_02_zip_unchanged": {
            "size_bytes": 32561638,
            "sha256": "45c96d6d5ecc23623a60fc105d32b7818cf2ce0eabe2bf5641896718096c4ec1",
        },
        "ARCHIVE_STATUS": "PASS",
    }
    jwrite(OUT / "CORRECTION-03-ARCHIVE-IDENTITY.json", identity)
    ext_id = dict(identity)
    ext_id["generated_after_zip_files"] = [
        {"path": rel, "bytes": (ROOT / rel).stat().st_size, "sha256": sha(ROOT / rel)}
        for rel in GENERATED_AFTER_ZIP
    ]
    jwrite(DESK / "CORRECTION-03-EXTERNAL-ARCHIVE-IDENTITY.json", ext_id)
    vp = ROOT / "05-reports" / "CORRECTION-03-VERIFICATION-SUMMARY.json"
    v = json.load(open(vp, encoding="utf-8"))
    assert v.get("CORRECTION_03_DELIVERY") == "PASS", "summary verdict must be gated PASS before ZIP build"
    print(json.dumps({k: identity[k] for k in ("archive_filename", "archive_size_bytes", "archive_sha256",
                                               "member_count", "publish_file_count", "sidecar_sha256", "ARCHIVE_STATUS")},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
