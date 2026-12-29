#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Correction-02 p5: generate external archive identity, sidecar, publish manifest and receipt.

All identity records are OUTSIDE 01-publish/ and OUTSIDE the final ZIP, so no
circular hash is possible. Recomputed from the actual final ZIP and frozen dir.
"""
import datetime as dt
import hashlib
import json
import os
import zipfile

from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import portable_paths as pp
ROOT = Path(__file__).resolve().parent.parent
DESK = ROOT.parent
PUBLISH = os.path.join(ROOT, "01-publish")
ZIP_PATH = pp.discover_archive(ROOT) or (ROOT / "FINAL-ARCHIVE.zip")
EXT = os.path.join(ROOT, "04-external-identity")
LOGS = os.path.join(ROOT, "03-logs")
VERSION = "p5_generate_external_identity.py/1.0"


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
    os.makedirs(EXT, exist_ok=True)
    pub = walk(PUBLISH)
    build = json.load(open(os.path.join(LOGS, "FINAL-BUILD-LOG.json"), encoding="utf-8"))
    ver = json.load(open(os.path.join(LOGS, "FINAL-ARCHIVE-VERIFICATION-LOG.json"), encoding="utf-8"))
    recon = json.load(open(os.path.join(LOGS, "INPUT-ZIP-RECONCILIATION.json"), encoding="utf-8"))
    assert ver["all_verification_checks_passed"] is True, "p4 verification must pass before external identity"
    zsha = sha256(ZIP_PATH)
    zsize = os.path.getsize(ZIP_PATH)
    assert zsha == ver["archive_sha256"] and zsize == ver["archive_size_bytes"]
    with zipfile.ZipFile(ZIP_PATH) as zf:
        names = zf.namelist()
        uncompressed = sum(i.file_size for i in zf.infolist())
    assert len(names) == 177 and names == sorted(pub) and uncompressed == sum(v[0] for v in pub.values())
    sums_bytes, sums_sha = pub["SHA256SUMS.txt"]
    ident_bytes, ident_sha = pub["CORRECTION-01-ARCHIVE-IDENTITY.json"]
    ts = now()

    publish_manifest = {
        "schema": "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-02/publish-manifest/v1",
        "task": "DLOS-GLM-VISUAL-LIFE-ENGINE-ROUND03-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-02",
        "generated_at_utc": ts,
        "script_version": VERSION,
        "authoritative_publish_dir": "01-publish/",
        "publish_file_count": len(pub),
        "publish_total_bytes": sum(v[0] for v in pub.values()),
        "coverage": "COMPLETE: all 177 files including SHA256SUMS.txt and CORRECTION-01-ARCHIVE-IDENTITY.json",
        "sha256sums_actual_size_bytes": sums_bytes,
        "sha256sums_actual_sha256": sums_sha,
        "sha256sums_entry_count": 175,
        "sha256sums_exclusion_policy": "SHA256SUMS.txt excludes itself and CORRECTION-01-ARCHIVE-IDENTITY.json (generated later in strict DAG); both are covered here and in FINAL-ARCHIVE-PUBLISH-MANIFEST external layer.",
        "internal_archive_identity_actual_size_bytes": ident_bytes,
        "internal_archive_identity_actual_sha256": ident_sha,
        "internal_archive_identity_self_hash_policy": "own sha256 field is null (self_reference=true); final SHA-256 recorded here externally",
        "files": [{"path": p, "bytes": v[0], "sha256": v[1]} for p, v in pub.items()],
    }
    jwrite(os.path.join(EXT, "FINAL-PUBLISH-MANIFEST.json"), publish_manifest)

    archive_identity = {
        "schema": "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-02/external-archive-identity/v1",
        "task": "DLOS-GLM-VISUAL-LIFE-ENGINE-ROUND03-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-02",
        "generated_at_utc": ts,
        "archive_filename": os.path.basename(ZIP_PATH),
        "archive_size_bytes": zsize,
        "archive_sha256": zsha,
        "archive_member_count": len(names),
        "publish_file_count": len(pub),
        "publish_total_bytes": publish_manifest["publish_total_bytes"],
        "archive_uncompressed_total_bytes": uncompressed,
        "archive_directory_entry_count": 0,
        "sha256sums_covered_count": 175,
        "self_reference_excluded_count": 1,
        "zip_whole_file_sha256_location": "EXTERNAL ONLY: 04-external-identity/FINAL-ARCHIVE-SHA256.txt (sidecar) and this file; never inside ZIP",
        "manifest_exclusion_policy": publish_manifest["sha256sums_exclusion_policy"],
        "self_reference_policy": "Internal CORRECTION-01-ARCHIVE-IDENTITY.json stores sha256=null with self_reference=true; this external record plus FINAL-PUBLISH-MANIFEST.json stores the exact final SHA-256 of all 177 publish files.",
        "publish_manifest_sha256": sums_sha,
        "publish_manifest_sha256_source": "01-publish/SHA256SUMS.txt",
        "publish_full_manifest_sha256": sha256(os.path.join(EXT, "FINAL-PUBLISH-MANIFEST.json")),
        "build_script_version": build["script_version"],
        "verification_script_version": ver["script_version"],
        "generation_script_version": VERSION,
        "build_timestamp": build["build_started_at_utc"],
        "archive_sha256_timestamp": build["generated_at_utc"],
        "verification_timestamp": ver["generated_at_utc"],
        "external_identity_timestamp": ts,
        "timezone": "UTC (ISO-8601, +00:00)",
        "verification_status": "PASS" if ver["all_verification_checks_passed"] else "FAIL",
        "historical_zip_identities": recon["declarations"],
        "historical_vs_final_separation": "Historical three ZIP identities (32579203/71bdacb6..., 32580638/120151de..., 32580742/520e9fe1...) are preserved solely as input reconciliation records in 03-logs/INPUT-ZIP-RECONCILIATION.json; the authoritative Correction-02 final ZIP identity is the single value in this file.",
        "E3_TEST_STATUS": "NOT_EXECUTED",
        "E4_TEST_STATUS": "NOT_EXECUTED",
        "E3_E4_STATUS_REVIEW": "PASS",
        "visual_life_acceptance": "INCOMPLETE",
        "scope_statement": "PASS 仅表示 Correction-02 归档身份链与交付冻结通过；不代表 Phase 2 整体 PASS；E3/E4 未执行；人工视觉验收 INCOMPLETE；AC-03 Owner 方案 A 裁定不变。",
    }
    jwrite(os.path.join(EXT, "FINAL-ARCHIVE-IDENTITY.json"), archive_identity)

    sidecar = "%s  %d  %s\n" % (zsha, zsize, os.path.basename(ZIP_PATH))
    with open(os.path.join(EXT, "FINAL-ARCHIVE-SHA256.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write(sidecar)
    with open(ZIP_PATH + ".sha256", "w", encoding="utf-8", newline="\n") as f:
        f.write(sidecar)

    lines = [
        "# FINAL ARCHIVE MEMBER LIST (177 members)",
        "# archive: " + os.path.basename(ZIP_PATH),
        "# archive_size_bytes: " + str(zsize),
        "# archive_sha256: " + zsha,
        "# format: path  bytes  sha256  (self-reference entry marked null)",
        "",
    ]
    ident = json.load(open(os.path.join(PUBLISH, "CORRECTION-01-ARCHIVE-IDENTITY.json"), encoding="utf-8"))
    for m in ident["members"]:
        lines.append("%s  %d  %s" % (m["path"], pub[m["path"]][0], pub[m["path"]][1]))
    with open(os.path.join(EXT, "FINAL-ARCHIVE-MEMBER-LIST.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")

    receipt = (
        "# CORRECTION-02 FINAL DELIVERY RECEIPT\n\n"
        "- 任务：`DLOS-GLM-VISUAL-LIFE-ENGINE-ROUND03-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-02`\n"
        "- 唯一权威发布目录：`01-publish/`（%d 文件 / %d bytes）\n"
        "- 最终唯一 ZIP：`%s`\n"
        "- ZIP 大小：`%d bytes`\n"
        "- ZIP SHA-256：`%s`\n"
        "- ZIP 成员数：`%d`（目录项 0，解压后 %d bytes）\n"
        "- 外部 SHA-256 sidecar：`04-external-identity/FINAL-ARCHIVE-SHA256.txt` 与同级 `.zip.sha256`\n"
        "- 发布目录逐件清单：`04-external-identity/FINAL-PUBLISH-MANIFEST.json`（177/177 精确 SHA-256）\n"
        "- 内部清单：`01-publish/SHA256SUMS.txt`（%d 条，大小 %d bytes，SHA-256 `%s`）\n"
        "- 自引用处理：`01-publish/CORRECTION-01-ARCHIVE-IDENTITY.json` 自身 `sha256=null` 且 `self_reference=true`；"
        "其最终 SHA-256 `%s` 仅由外部 `FINAL-PUBLISH-MANIFEST.json` 记录；ZIP 整体 SHA-256 仅由外部记录提供\n"
        "- 独立解压验证：`03-logs/FINAL-ARCHIVE-VERIFICATION-LOG.json`（9/9 PASS，逐件大小与 SHA-256 全一致）\n"
        "- 历史三个 ZIP 身份：仅保留在 `03-logs/INPUT-ZIP-RECONCILIATION.json`，不混入最终身份字段\n"
        "- 状态分离：`E3_TEST_STATUS=NOT_EXECUTED`、`E4_TEST_STATUS=NOT_EXECUTED`、"
        "`E3_E4_STATUS_REVIEW=PASS`（仅审查）；人工视觉验收 `INCOMPLETE`\n"
        "- 范围：本轮通过仅表示归档身份链通过，不代表 Phase 2 整体 PASS；等待 GPT 独立复核与 Owner 最终裁定。\n"
    ) % (len(pub), publish_manifest["publish_total_bytes"], os.path.basename(ZIP_PATH), zsize, zsha,
         len(names), uncompressed, 175, sums_bytes, sums_sha, ident_sha)
    with open(os.path.join(EXT, "FINAL-DELIVERY-RECEIPT.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(receipt)

    out = {
        "generated_at_utc": ts,
        "script_version": VERSION,
        "archive_filename": os.path.basename(ZIP_PATH),
        "archive_size_bytes": zsize,
        "archive_sha256": zsha,
        "sidecar_sha256": sha256(os.path.join(EXT, "FINAL-ARCHIVE-SHA256.txt")),
        "publish_manifest_sha256": sha256(os.path.join(EXT, "FINAL-PUBLISH-MANIFEST.json")),
        "external_files": sorted(os.listdir(EXT)),
        "ARCHIVE_IDENTITY_STATUS": "PASS",
        "SIDECAR_STATUS": "PASS",
    }
    jwrite(os.path.join(LOGS, "FINAL-EXTERNAL-IDENTITY-LOG.json"), out)
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
