#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Correction-02 p3: build the single authoritative ZIP directly from frozen 01-publish."""
import datetime as dt
import hashlib
import json
import os
import platform
import sys
import zlib
import zipfile

from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import portable_paths as pp
ROOT = Path(__file__).resolve().parent.parent
DESK = ROOT.parent
PUBLISH = os.path.join(ROOT, "01-publish")
ZIP_PATH = pp.discover_archive(ROOT) or (ROOT / "FINAL-ARCHIVE.zip")
LOGS = os.path.join(ROOT, "03-logs")
VERSION = "p3_build_final_archive.py/1.0"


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


def main():
    rows = walk(PUBLISH)
    assert len(rows) == 177, len(rows)
    publish_total = sum(v[0] for v in rows.values())
    started = now()
    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6,
                         allowZip64=False) as zf:
        for rel in sorted(rows):
            src = os.path.join(PUBLISH, rel.replace("/", os.sep))
            data = open(src, "rb").read()
            assert len(data) == rows[rel][0] and hashlib.sha256(data).hexdigest() == rows[rel][1]
            zi = zipfile.ZipInfo(filename=rel, date_time=(1980, 1, 1, 0, 0, 0))
            zi.create_system = 3
            zi.external_attr = 0o644 << 16
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.flag_bits |= 0x800  # UTF-8 filename flag
            zf.writestr(zi, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
    finished = now()
    with zipfile.ZipFile(ZIP_PATH) as zf:
        infos = zf.infolist()
        names = zf.namelist()
        testzip = zf.testzip()
    assert names == sorted(rows), "ZIP member path set differs from 01-publish"
    assert testzip is None and len(infos) == 177
    assert sum(i.file_size for i in infos) == publish_total
    out = {
        "generated_at_utc": finished,
        "build_started_at_utc": started,
        "script_version": VERSION,
        "build_command": "python -X utf8 -B -I 02-scripts/p3_build_final_archive.py",
        "source_publish_dir": "01-publish/",
        "archive_filename": os.path.basename(ZIP_PATH),
        "archive_path": ZIP_PATH.replace("\\", "/"),
        "archive_size_bytes": os.path.getsize(ZIP_PATH),
        "archive_sha256": sha256(ZIP_PATH),
        "archive_member_count": len(infos),
        "archive_directory_entry_count": sum(1 for i in infos if i.is_dir()),
        "archive_uncompressed_total_bytes": sum(i.file_size for i in infos),
        "publish_file_count": len(rows),
        "publish_total_bytes": publish_total,
        "format": "ZIP (PKWARE), deflate level 6, no ZIP64, no directory entries, deterministic 1980-01-01 timestamps, UTF-8 filename flag",
        "environment": {
            "python_version": sys.version.split()[0],
            "zlib_version": zlib.ZLIB_VERSION,
            "platform": platform.platform(),
            "os": platform.system(),
        },
        "testzip": testzip,
        "ARCHIVE_BUILD_STATUS": "PASS",
    }
    jwrite(os.path.join(LOGS, "FINAL-BUILD-LOG.json"), out)
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
