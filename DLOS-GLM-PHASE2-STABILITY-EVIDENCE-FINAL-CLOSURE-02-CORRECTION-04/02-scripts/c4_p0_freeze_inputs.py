#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Correction-04 p0: read-only input freeze and independent manifests for C3 local dir and uploaded ZIP."""
import datetime as dt
import hashlib
import json
import os
import sys
import zipfile
from pathlib import Path

VERSION = "c4_p0_freeze_inputs.py/1.0"
SCRIPT_DIR = Path(__file__).resolve().parent
ROOT = SCRIPT_DIR.parent
DESK = ROOT.parent
C3_NAME = "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-03"
ZIP_NAME = C3_NAME + ".zip"
C3_DIR = DESK / C3_NAME
C3_ZIP = DESK / ZIP_NAME
FROZEN = ROOT / "00-input-frozen"
LOGS = ROOT / "03-logs"
EXTRA_FILES = ("CORRECTION-03-DELIVERY-SUMMARY.md", "CORRECTION-03-EXTERNAL-ARCHIVE-IDENTITY.json")


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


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


def path_checks(paths):
    lower = {}
    dups, case_conflicts, unsafe = [], [], []
    for p in sorted(paths):
        parts = p.split("/")
        if p.startswith("/") or ".." in parts or "\\" in p or ":" in p:
            unsafe.append(p)
        if p in lower:
            dups.append(p)
        else:
            lower[p] = 1
    groups = {}
    for p in lower:
        groups.setdefault(p.lower(), []).append(p)
    case_conflicts = [v for v in groups.values() if len(v) > 1]
    return {"duplicate_paths": dups, "case_conflicts": case_conflicts, "unsafe_paths": unsafe}


def main():
    assert C3_DIR.is_dir() and C3_ZIP.is_file()
    FROZEN.mkdir(parents=True, exist_ok=True)
    LOGS.mkdir(parents=True, exist_ok=True)
    files = {}
    symlinks, empty_dirs = [], []
    for dp, dn, fn in os.walk(C3_DIR, followlinks=False):
        for name in list(dn):
            p = Path(dp) / name
            if p.is_symlink():
                symlinks.append(p.relative_to(C3_DIR).as_posix())
                dn.remove(name)
        for name in fn:
            p = Path(dp) / name
            rel = p.relative_to(C3_DIR).as_posix()
            if p.is_symlink():
                symlinks.append(rel)
                continue
            files[rel] = {"path": rel, "bytes": p.stat().st_size, "sha256": sha_file(p)}
        for name in list(dn):
            p = Path(dp) / name
            if not any(p.iterdir()):
                empty_dirs.append(p.relative_to(C3_DIR).as_posix())
    files = dict(sorted(files.items()))
    local_checks = path_checks(files.keys())
    local = {
        "generated_at_utc": now(), "script_version": VERSION,
        "manifest_type": "correction_03_local_directory_frozen_input",
        "source_directory": str(C3_DIR), "read_only": True,
        "file_count": len(files), "total_bytes": sum(v["bytes"] for v in files.values()),
        "symlinks": symlinks, "empty_directories": empty_dirs,
        "checks": local_checks,
        "declared_prior_count": 668, "declared_prior_bytes": 142680401,
        "files": list(files.values()),
    }
    jwrite(FROZEN / "local-input-manifest.json", local)
    jwrite(ROOT / "CORRECTION-03-LOCAL-INPUT-MANIFEST.json", local)

    zsize = C3_ZIP.stat().st_size
    zsha = sha_file(C3_ZIP)
    members = {}
    dir_entries = []
    with zipfile.ZipFile(C3_ZIP) as zf:
        testzip = zf.testzip()
        infos = zf.infolist()
        for zi in infos:
            if zi.is_dir():
                dir_entries.append(zi.filename)
                continue
            b = zf.read(zi.filename)
            members[zi.filename] = {
                "path": zi.filename, "bytes": len(b), "sha256": sha_bytes(b),
                "crc": zi.CRC & 0xFFFFFFFF, "compress_type": zi.compress_type,
                "crc_ok": (zlib_crc(b) == (zi.CRC & 0xFFFFFFFF)),
            }
    members = dict(sorted(members.items()))
    zip_checks = path_checks(members.keys())
    uploaded = {
        "generated_at_utc": now(), "script_version": VERSION,
        "manifest_type": "correction_03_uploaded_zip_frozen_input",
        "source_zip": str(C3_ZIP), "read_only": True,
        "archive_filename": ZIP_NAME, "archive_size_bytes": zsize, "archive_sha256": zsha,
        "member_count": len(members), "directory_entry_count": len(dir_entries), "directory_entries": dir_entries,
        "uncompressed_total_bytes": sum(v["bytes"] for v in members.values()),
        "testzip": testzip, "crc_all_ok": all(v["crc_ok"] for v in members.values()),
        "checks": zip_checks,
        "declared_prior_size_bytes": 130508759,
        "declared_prior_sha256": "eb693ec404dc55f3775cac8e2a42e5e40942bbea88bda2e481fb3e6b4669654c",
        "declared_prior_member_count": 664,
        "declared_prior_uncompressed_bytes": 142466266,
        "members": list(members.values()),
    }
    jwrite(FROZEN / "uploaded-zip-manifest.json", uploaded)
    jwrite(ROOT / "CORRECTION-03-UPLOADED-ZIP-MANIFEST.json", uploaded)

    extra = []
    for name in EXTRA_FILES:
        p = DESK / name
        if p.is_file():
            extra.append({"path": str(p), "bytes": p.stat().st_size, "sha256": sha_file(p)})
        else:
            extra.append({"path": str(p), "status": "MISSING"})

    # Initial normalized-path difference sets (stage 2 will classify delivery attributes).
    local_only = sorted(set(files) - set(members))
    zip_only = sorted(set(members) - set(files))
    diff_bytes = sorted(set(files) & set(members))
    changed = [p for p in diff_bytes if files[p]["sha256"] != members[p]["sha256"] or files[p]["bytes"] != members[p]["bytes"]]
    by_name_local = {}
    by_name_zip = {}
    for p in files:
        by_name_local.setdefault(p.rsplit("/", 1)[-1].lower(), []).append(p)
    for p in members:
        by_name_zip.setdefault(p.rsplit("/", 1)[-1].lower(), []).append(p)
    same_name_diff_path = sorted(n for n in set(by_name_local) & set(by_name_zip)
                                 if set(by_name_local[n]) != set(by_name_zip[n]))
    diff = {
        "generated_at_utc": now(), "script_version": VERSION,
        "local_only": [files[p] for p in local_only],
        "zip_only": [members[p] for p in zip_only],
        "same_path_different_bytes": [{"path": p, "local": files[p], "zip": members[p]} for p in changed],
        "same_name_different_path": [{"filename": n, "local_paths": by_name_local[n], "zip_paths": by_name_zip[n]}
                                     for n in same_name_diff_path],
        "local_only_count": len(local_only), "zip_only_count": len(zip_only),
        "same_path_different_bytes_count": len(changed),
        "local_only_bytes": sum(files[p]["bytes"] for p in local_only),
        "zip_only_bytes": sum(members[p]["bytes"] for p in zip_only),
        "count_delta_local_minus_zip": len(files) - len(members),
        "bytes_delta_local_minus_zip": local["total_bytes"] - uploaded["uncompressed_total_bytes"],
        "external_desktop_c3_files": extra,
    }
    jwrite(LOGS / "input-difference-analysis.log", diff)

    record = {
        "generated_at_utc": now(), "script_version": VERSION,
        "inputs": {
            "A_local_directory": {"path": str(C3_DIR), "file_count": local["file_count"],
                                  "total_bytes": local["total_bytes"],
                                  "manifest": "CORRECTION-03-LOCAL-INPUT-MANIFEST.json"},
            "B_uploaded_zip": {"path": str(C3_ZIP), "size_bytes": zsize, "sha256": zsha,
                               "member_count": len(members), "uncompressed_total_bytes": uploaded["uncompressed_total_bytes"],
                               "manifest": "CORRECTION-03-UPLOADED-ZIP-MANIFEST.json"},
            "C_desktop_external_c3_files": extra,
        },
        "input_difference_summary": {
            "count_delta_local_minus_zip": diff["count_delta_local_minus_zip"],
            "bytes_delta_local_minus_zip": diff["bytes_delta_local_minus_zip"],
            "local_only_paths": local_only,
        },
        "frozen_read_only": True,
    }
    jwrite(FROZEN / "correction-03-input-record.json", record)
    md = [
        "# Correction-03 输入冻结报告（Correction-04 前置基线）", "",
        "- 生成时间（UTC）：" + now(), "- 脚本：" + VERSION, "",
        "## 输入 A：Correction-03 原始工作目录", "",
        "- 路径：`" + str(C3_DIR) + "`",
        "- 实际文件数：" + str(local["file_count"]),
        "- 实际总字节：" + str(local["total_bytes"]),
        "- 声明值：668 文件 / 142,680,401 bytes（" + ("一致" if local["file_count"] == 668 and local["total_bytes"] == 142680401 else "不一致，以实际清点为准") + "）",
        "- 符号链接：" + str(len(symlinks)) + "；空目录：" + str(len(empty_dirs)),
        "- 路径检查：" + json.dumps(local_checks, ensure_ascii=False), "",
        "## 输入 B：GPT 实际收到的 Correction-03 上传 ZIP", "",
        "- 路径：`" + str(C3_ZIP) + "`",
        "- 实际字节：" + str(zsize) + "；SHA-256：`" + zsha + "`",
        "- 实际文件成员：" + str(len(members)) + "；目录项：" + str(len(dir_entries)),
        "- 解压总字节：" + str(uploaded["uncompressed_total_bytes"]),
        "- `testzip()`：" + str(testzip) + "；CRC 全通过：" + str(uploaded["crc_all_ok"]),
        "- 路径检查：" + json.dumps(zip_checks, ensure_ascii=False), "",
        "## 初步差异（规范化相对路径为主键）", "",
        "- 数量差：" + str(diff["count_delta_local_minus_zip"]) + "；字节差：" + str(diff["bytes_delta_local_minus_zip"]),
        "- 仅存在于本地目录：" + json.dumps(local_only, ensure_ascii=False),
        "- 仅存在于 ZIP：" + json.dumps(zip_only, ensure_ascii=False),
        "- 同路径不同字节：" + json.dumps(changed, ensure_ascii=False),
        "- 同名不同路径：" + json.dumps(same_name_diff_path, ensure_ascii=False), "",
        "## 桌面外部 C3 文件（不在目录与 ZIP 内）", "",
        json.dumps(extra, ensure_ascii=False, indent=1), "",
    ]
    (FROZEN / "input-freeze-report.md").write_text("\n".join(md), encoding="utf-8", newline="\n")
    print(json.dumps({"local_files": local["file_count"], "local_bytes": local["total_bytes"],
                      "zip_members": len(members), "zip_uncompressed_bytes": uploaded["uncompressed_total_bytes"],
                      "zip_size": zsize, "zip_sha256": zsha,
                      "local_only": local_only, "bytes_delta": diff["bytes_delta_local_minus_zip"],
                      "external_desktop_c3_files": extra}, ensure_ascii=False, indent=1))


def zlib_crc(b):
    import zlib
    return zlib.crc32(b) & 0xFFFFFFFF


if __name__ == "__main__":
    main()
