#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Correction-02 p2: generate internal publish manifests in strict DAG order.

DAG (no circular hashes):
  1. CORRECTION-01-ARCHIVE-IDENTITY.md   (text summary, no per-file hashes)
  2. SHA256SUMS.txt                      (175 entries: excludes itself and identity JSON)
  3. CORRECTION-01-ARCHIVE-IDENTITY.json (177 entries: 176 exact hashes + self sha256=null)
External 04-external-identity/FINAL-PUBLISH-MANIFEST.json later covers all 177 exact hashes.
"""
import datetime as dt
import hashlib
import json
import os

from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import portable_paths as pp
ROOT = Path(__file__).resolve().parent.parent
DESK = ROOT.parent
PUBLISH = os.path.join(ROOT, "01-publish")
LOGS = os.path.join(ROOT, "03-logs")
VERSION = "p2_generate_publish_manifest.py/1.0"
SELF_IDENTITY = "CORRECTION-01-ARCHIVE-IDENTITY.json"
IDENTITY_MD = "CORRECTION-01-ARCHIVE-IDENTITY.md"
SUMS = "SHA256SUMS.txt"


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
    total_bytes = sum(v[0] for v in rows.values())

    # --- Step 1: identity markdown (no per-file hashes) ---
    md = (
        "# CORRECTION-02 权威发布目录归档身份（内部摘要）\n\n"
        "- 唯一权威发布目录：`01-publish/`（177 文件，%d bytes）\n"
        "- 最终 ZIP 成员路径：`01-publish/` 内相对路径，无额外前缀；成员数 177，ZIP 目录项 0\n"
        "- 压缩：`ZIP_DEFLATED` (level 6)，按相对路径字典序写入，UTF-8 文件名标志置位\n"
        "- 内部清单：`SHA256SUMS.txt`（175 条，排除自身与 `%s`）\n"
        "- 内部身份：`%s`（177 条成员行，仅自身 `sha256=null` 显式自引用排除）\n"
        "- 完整 177 文件逐件 SHA-256：ZIP 外部 `04-external-identity/FINAL-PUBLISH-MANIFEST.json`\n"
        "- 最终 ZIP 整体大小与 SHA-256：ZIP 外部 `04-external-identity/FINAL-ARCHIVE-IDENTITY.json` "
        "及 `FINAL-ARCHIVE-SHA256.txt`；ZIP 内部不记录自身整包 SHA-256，避免循环哈希\n"
        "- E3/E4 状态分离：`E3_TEST_STATUS=NOT_EXECUTED`、`E4_TEST_STATUS=NOT_EXECUTED`、"
        "`E3_E4_STATUS_REVIEW=PASS`（仅审查状态记录，非测试 PASS）；人工视觉验收 `INCOMPLETE`\n"
        "\n> 本摘要不含自身旧哈希；历史三个 ZIP 身份仅作为输入核对记录保存在 `03-logs/INPUT-ZIP-RECONCILIATION.json`。\n"
    ) % (total_bytes, SELF_IDENTITY, SELF_IDENTITY)
    with open(os.path.join(PUBLISH, IDENTITY_MD), "w", encoding="utf-8", newline="\n") as f:
        f.write(md)

    # --- Step 2: SHA256SUMS.txt (175 rows, excludes itself and identity JSON) ---
    rows = walk(PUBLISH)
    excluded = {SUMS, SELF_IDENTITY}
    lines = ["%s  %d  %s" % (p, rows[p][0], rows[p][1]) for p in sorted(rows) if p not in excluded]
    with open(os.path.join(PUBLISH, SUMS), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    sums_bytes, sums_sha = walk(PUBLISH)[SUMS]
    assert len(lines) == 175, len(lines)

    # --- Step 3: identity JSON with fixed-point total_bytes ---
    rows = walk(PUBLISH)
    assert len(rows) == 177
    obj = {
        "schema": "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-02/archive-identity/v2",
        "task": "DLOS-GLM-VISUAL-LIFE-ENGINE-ROUND03-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-02",
        "generated_at_utc": now(),
        "script_version": VERSION,
        "archive_filename": "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-02.zip",
        "archive_size_bytes": None,
        "archive_sha256": None,
        "archive_sha256_source": "04-external-identity/FINAL-ARCHIVE-IDENTITY.json and FINAL-ARCHIVE-SHA256.txt (outside ZIP; avoids circular self-hash)",
        "publish_file_count": 177,
        "publish_total_bytes": 0,
        "archive_member_count": 177,
        "archive_directory_entry_count": 0,
        "archive_uncompressed_total_bytes": 0,
        "publish_manifest_sha256": sums_sha,
        "publish_manifest_bytes": sums_bytes,
        "publish_manifest_entry_count": 175,
        "manifest_exclusion_policy": {
            "SHA256SUMS.txt": "excluded from itself (self-reference) and from identity JSON generation order (DAG); final SHA-256 recorded in CORRECTION-01-ARCHIVE-IDENTITY.json and external FINAL-PUBLISH-MANIFEST.json",
            "CORRECTION-01-ARCHIVE-IDENTITY.json": "excluded from SHA256SUMS.txt (generated later in DAG); own sha256 field is null with self_reference=true; final SHA-256 recorded in external FINAL-PUBLISH-MANIFEST.json",
            "external_complete_coverage": "04-external-identity/FINAL-PUBLISH-MANIFEST.json covers all 177 publish files with exact SHA-256, including both internal manifests",
        },
        "self_reference_policy": "No file inside the ZIP stores the whole-file SHA-256 of the ZIP or the final SHA-256 of itself. ZIP overall SHA-256 is provided only by external sidecar.",
        "compression": "ZIP_DEFLATED (level 6), deterministic lexicographic member order, UTF-8 filename flag",
        "member_path_rule": "ZIP member relative path equals 01-publish relative path, no extra prefix",
        "historical_zip_identities": "03-logs/INPUT-ZIP-RECONCILIATION.json (3 declarations; superseded records segregated)",
        "E3_TEST_STATUS": "NOT_EXECUTED",
        "E4_TEST_STATUS": "NOT_EXECUTED",
        "E3_E4_STATUS_REVIEW": "PASS",
        "visual_life_acceptance": "INCOMPLETE",
        "scope_statement": "内部归档身份仅描述 01-publish 文件集合与打包约定；整包最终身份由 ZIP 外部记录提供；不代表 Phase 2 整体 PASS。",
        "members": [],
    }
    for p, (sz, h) in rows.items():
        if p == SELF_IDENTITY:
            obj["members"].append({"path": p, "bytes": sz, "sha256": None,
                                   "self_reference": True,
                                   "covered_by": "04-external-identity/FINAL-PUBLISH-MANIFEST.json"})
        else:
            obj["members"].append({"path": p, "bytes": sz, "sha256": h})

    ident_path = os.path.join(PUBLISH, SELF_IDENTITY)
    jwrite(ident_path, obj)
    for _ in range(8):
        cur = walk(PUBLISH)
        new_total = sum(v[0] for v in cur.values())
        self_sz = cur[SELF_IDENTITY][0]
        stable = (obj["publish_total_bytes"] == new_total
                  and next(m["bytes"] for m in obj["members"] if m["path"] == SELF_IDENTITY) == self_sz)
        obj["publish_total_bytes"] = new_total
        obj["archive_uncompressed_total_bytes"] = new_total
        for m in obj["members"]:
            if m["path"] == SELF_IDENTITY:
                m["bytes"] = self_sz
        if stable:
            break
        jwrite(ident_path, obj)
    final = walk(PUBLISH)
    assert obj["publish_total_bytes"] == sum(v[0] for v in final.values()), "fixed-point total_bytes failed"
    assert obj["publish_manifest_sha256"] == final[SUMS][1]
    for m in obj["members"]:
        if m["sha256"] is not None:
            assert final[m["path"]] == (m["bytes"], m["sha256"]), m["path"]
        else:
            assert m["self_reference"] is True and final[m["path"]][0] == m["bytes"]

    log = {
        "generated_at_utc": now(),
        "script_version": VERSION,
        "DAG_order": [IDENTITY_MD, SUMS, SELF_IDENTITY],
        "publish_file_count": len(final),
        "publish_total_bytes": obj["publish_total_bytes"],
        "sha256sums_entries": len(lines),
        "sha256sums_bytes": sums_bytes,
        "sha256sums_sha256": sums_sha,
        "identity_self_hash_policy": "null + self_reference=true + external coverage",
        "PUBLISH_MANIFEST_STATUS": "PASS",
    }
    jwrite(os.path.join(LOGS, "FINAL-PUBLISH-MANIFEST-LOG.json"), log)
    print(json.dumps(log, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
