#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Correction-02 p1: build unique authoritative 01-publish from frozen C1 input.

Only targeted identity-chain repairs are applied; all historical evidence files
(including 00-input-frozen/ and 03-logs/ inside 01-publish/) stay byte-identical
to the frozen Correction-01 input except the explicitly listed repair targets.
"""
import datetime as dt
import hashlib
import json
import os
import shutil

from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import portable_paths as pp
ROOT = Path(__file__).resolve().parent.parent
DESK = ROOT.parent
FROZEN = os.path.join(ROOT, "00-input-frozen")
PUBLISH = os.path.join(ROOT, "01-publish")
LOGS = os.path.join(ROOT, "03-logs")
VERSION = "p1_generate_publish.py/1.0"

REPAIR_TARGETS = [
    "01-publish/FINAL-VERDICT-MATRIX.json",
    "01-publish/FINAL-CLAIM-TO-EVIDENCE-MATRIX.json",
    "02-scripts/s3_inventory_and_identity.py",
    "02-scripts/s5_claim_to_evidence.py",
    "CORRECTION-01-VERIFICATION-SUMMARY.json",
    "README.md",
    "CORRECTION-01-FINAL-REPORT.md",
    "CORRECTION-01-EXECUTIVE-SUMMARY.md",
    "CORRECTION-01-UNRESOLVED-ISSUES.md",
    "CORRECTION-01-REPRODUCIBILITY-REPORT.md",
    "CORRECTION-01-ISSUE-AND-RESOLUTION-MATRIX.md",
]
GENERATED_IN_P2 = [
    "CORRECTION-01-ARCHIVE-IDENTITY.json",
    "CORRECTION-01-ARCHIVE-IDENTITY.md",
    "SHA256SUMS.txt",
]
IDENTITY_NOTE = (
    "## Correction-02 身份链说明（只读口径）\n\n"
    "- 本文件为 Correction-02 唯一权威发布目录 `01-publish/` 的内容；历史 Correction-01 证据结论原样保留。\n"
    "- `CORRECTION-01-ARCHIVE-IDENTITY.json` 对自身哈希字段显式置 `null`（`self_reference=true`），"
    "不再记录自身旧版本哈希；`SHA256SUMS.txt` 排除自身与身份清单，逐件覆盖其余 175 文件。\n"
    "- 最终发布目录全部 177 文件的逐件 SHA-256 由 ZIP 外部 `04-external-identity/FINAL-PUBLISH-MANIFEST.json` 完整覆盖。\n"
    "- 最终 ZIP 的整体大小与 SHA-256 仅由 ZIP 外部 `04-external-identity/FINAL-ARCHIVE-IDENTITY.json` "
    "与 `FINAL-ARCHIVE-SHA256.txt` 记录，不写入 ZIP 内部，避免循环哈希。\n"
    "- `E3_E4_STATUS_REVIEW` 仅是对 `E3_TEST_STATUS=NOT_EXECUTED`、`E4_TEST_STATUS=NOT_EXECUTED` "
    "状态记录的审查判词，绝不代表 E3/E4 测试 PASS；人工视觉验收仍为 `INCOMPLETE`。\n"
)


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


def replace_e3_e4_key(obj):
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            nk = "E3_E4_STATUS_REVIEW" if k == "E3_E4_STATUS" else k
            out[nk] = replace_e3_e4_key(v)
        return out
    if isinstance(obj, list):
        return [replace_e3_e4_key(x) for x in obj]
    if isinstance(obj, str) and obj == "E3_E4_STATUS":
        return "E3_E4_STATUS_REVIEW"
    return obj


def main():
    src = walk(FROZEN)
    assert len(src) == 177, len(src)
    if os.path.isdir(PUBLISH):
        for dp, dn, fn in os.walk(PUBLISH, topdown=False):
            for f in fn:
                p = os.path.join(dp, f)
                os.chmod(p, 0o666)
                os.remove(p)
            for d in dn:
                os.rmdir(os.path.join(dp, d))
        os.rmdir(PUBLISH)
    shutil.copytree(FROZEN, PUBLISH)
    for dp, dn, fn in os.walk(PUBLISH):
        for f in fn:
            os.chmod(os.path.join(dp, f), 0o666)
    assert walk(PUBLISH) == src

    # 1) JSON / script E3_E4_STATUS -> E3_E4_STATUS_REVIEW
    for rel in REPAIR_TARGETS[:5]:
        p = os.path.join(PUBLISH, rel.replace("/", os.sep))
        if rel.endswith(".json"):
            obj = replace_e3_e4_key(json.load(open(p, encoding="utf-8")))
            jwrite(p, obj)
        else:
            t = open(p, encoding="utf-8").read()
            assert "E3_E4_STATUS" in t, rel
            t = t.replace("E3_E4_STATUS", "E3_E4_STATUS_REVIEW")
            with open(p, "w", encoding="utf-8", newline="\n") as f:
                f.write(t)

    # 2) explicit test-status separation in verdict matrix
    vp = os.path.join(PUBLISH, "01-publish", "FINAL-VERDICT-MATRIX.json")
    vm = json.load(open(vp, encoding="utf-8"))
    assert "E3_E4_STATUS_REVIEW" in vm["verdicts"] and "E3_E4_STATUS" not in vm["verdicts"]
    vm["test_status_separation"] = {
        "E3_TEST_STATUS": "NOT_EXECUTED",
        "E4_TEST_STATUS": "NOT_EXECUTED",
        "E3_E4_STATUS_REVIEW": "PASS",
        "semantics": "E3_E4_STATUS_REVIEW is an audit of the NOT_EXECUTED status records; it is NOT a test PASS.",
    }
    vm["scope_statement"] = (
        "PASS 仅指本轮审计包证据整改交付质量；E3_TEST_STATUS=NOT_EXECUTED、"
        "E4_TEST_STATUS=NOT_EXECUTED、E3_E4_STATUS_REVIEW=PASS 仅审查状态记录；"
        "人工视觉验收 INCOMPLETE；不代表 Phase 2 整体 PASS；不构成任何后续阶段授权。"
    )
    jwrite(vp, vm)

    # 3) annotate historical V-18 ZIP identity inside verification summary
    sp = os.path.join(PUBLISH, "CORRECTION-01-VERIFICATION-SUMMARY.json")
    vs = json.load(open(sp, encoding="utf-8"))
    for c in vs["checks"]:
        if c["code"] == "V-18":
            c["detail"] = dict(c["detail"])
            c["detail"]["historical_superseded"] = True
            c["detail"]["historical_record_only"] = True
            c["detail"]["reason"] = (
                "Intermediate pass1 ZIP declaration from the original Correction-01 build; "
                "no longer the authoritative input ZIP and not the Correction-02 final ZIP."
            )
            c["detail"]["final_zip_identity_source"] = (
                "04-external-identity/FINAL-ARCHIVE-IDENTITY.json (outside ZIP, avoids circular hash)"
            )
    vs["correction_02_identity_policy"] = {
        "supersedes_historical_zip_declarations": True,
        "historical_zip_identity_records": [
            {"archive_size_bytes": 32579203,
             "archive_sha256": "71bdacb62f6c7f6b96aa15bad2e31a327f454732174cb317fb5f3da2cd7135b3",
             "source": "03-logs/s9_build_final_archive.json", "status": "HISTORICAL_SUPERSEDED"},
            {"archive_size_bytes": 32580638,
             "archive_sha256": "120151de093944a0dc294f1482981ef27cd8b90d9f37a176365182d31af4b30b",
             "source": "V-18 / Desktop/CORRECTION-01-S9-PASS1-STDOUT.json", "status": "HISTORICAL_SUPERSEDED"},
            {"archive_size_bytes": 32580742,
             "archive_sha256": "520e9fe159de5c8b1e0de7ad8856c6eaab25911bb9b5631d138ffe1e3460f511",
             "source": "actual Correction-01 delivered ZIP + external sidecar",
             "status": "AUTHORITATIVE_CORRECTION_01_INPUT_ZIP"},
        ],
        "final_correction_02_zip_sha256": "EXTERNAL_ONLY: 04-external-identity/FINAL-ARCHIVE-IDENTITY.json and FINAL-ARCHIVE-SHA256.txt",
        "E3_TEST_STATUS": "NOT_EXECUTED",
        "E4_TEST_STATUS": "NOT_EXECUTED",
        "E3_E4_STATUS_REVIEW": "PASS",
    }
    jwrite(sp, vs)

    # 4) append consistent identity note to root markdown reports
    for rel in REPAIR_TARGETS[5:]:
        p = os.path.join(PUBLISH, rel.replace("/", os.sep))
        t = open(p, encoding="utf-8").read()
        marker = "## Correction-02 身份链说明（只读口径）"
        if marker in t:
            t = t[:t.index(marker)].rstrip() + "\n\n" + IDENTITY_NOTE
        else:
            t = t.rstrip() + "\n\n" + IDENTITY_NOTE
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(t)

    after = walk(PUBLISH)
    changed = sorted(k for k in after if after[k] != src[k])
    assert set(changed) <= set(REPAIR_TARGETS), set(changed) - set(REPAIR_TARGETS)
    assert len(after) == 177
    out = {
        "generated_at_utc": now(),
        "script_version": VERSION,
        "source_frozen_dir": FROZEN,
        "publish_dir": PUBLISH,
        "publish_file_count": len(after),
        "publish_total_bytes": sum(v[0] for v in after.values()),
        "repaired_files": changed,
        "generated_in_p2": GENERATED_IN_P2,
        "historical_evidence_untouched": True,
        "PUBLISH_DIRECTORY_STATUS": "REPAIRED_PENDING_P2",
    }
    jwrite(os.path.join(LOGS, "FINAL-PUBLISH-BUILD-LOG.json"), out)
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
