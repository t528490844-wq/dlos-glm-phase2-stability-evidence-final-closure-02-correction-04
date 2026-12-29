# -*- coding: utf-8 -*-
"""Correction-01 Step E: rebuild Claim-to-Evidence Matrix with measured raw hashes.

Every authoritative ZIP whole-file SHA-256 is measured from the actual file on
disk. No claim is proven solely by citing another self-declared PASS report.
"""
import datetime
import hashlib
import json
import os
import sys

DESK = r"C:/Users/SHAONVDEMENG/Desktop"
ROOT = os.path.join(DESK, "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01")
PUBLISH = os.path.join(ROOT, "01-publish")
V0 = os.path.join(DESK, "DLOS-GLM-Round03-Phase2-STABILITY-EVIDENCE-FREEZE-01")
V0_ZIP = os.path.join(DESK, "DLOS-GLM-Round03-Phase2-STABILITY-EVIDENCE-FREEZE-01.zip")
CL_ZIP = os.path.join(DESK, "DLOS-GLM-Phase2-STABILITY-EVIDENCE-INDEPENDENT-AUDIT", "_input_archive_main.zip")
FC02_ZIP = os.path.join(DESK, "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02.zip")
FC02_DIR = os.path.join(DESK, "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02")
OWNER_ADDENDUM = os.path.join(DESK, "DLOS-GLM-Round03-Phase2-Correction-01-Final-Closure", "OWNER-DECISION-ADDENDUM.md")


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def ev(path, location, measured=True, note=None):
    assert os.path.isfile(path), path
    e = {"file": path.replace("\\", "/"), "location": location,
         "sha256": sha_file(path) if measured else None,
         "sha256_source": "measured_from_actual_file" if measured else "not_measured_generated_artifact",
         "bytes": os.path.getsize(path)}
    if note:
        e["note"] = note
    return e


def jload(fn):
    return json.load(open(os.path.join(PUBLISH, fn), encoding="utf-8"))


def main():
    acc = jload("FINAL-ARCHIVE-BYTE-ACCOUNTING.json")
    rev = jload("FINAL-RUN04-VIDEO-REVIEW.json")
    bnd = jload("FINAL-VIDEO-BOUNDARY-MATRIX.json")
    integ = jload("FINAL-VIDEO-FILE-INTEGRITY.json")
    gc = jload("FINAL-GLOBAL-CONSISTENCY-MATRIX.json")
    hist = jload("FINAL-HISTORICAL-MATRIX-REVIEW.json")
    me = jload("FINAL-MISSING-EVIDENCE-REVIEW.json")
    e34 = jload("FINAL-E3-E4-STATUS-REVIEW.json")
    inp = json.load(open(os.path.join(ROOT, "INPUT-IDENTITY.json"), encoding="utf-8"))

    assert sha_file(V0_ZIP) == acc["counterpart_archives"]["dev_authoritative_frozen_zip"]["sha256"]
    assert sha_file(CL_ZIP) == acc["counterpart_archives"]["codeload_repo_archive"]["sha256"]
    assert sha_file(FC02_ZIP) == inp["input_zip"]["sha256"]

    cp1 = os.path.join(V0, "input", "08-stability", "run-2026-12-27T05-37-18", "checkpoints.jsonl")
    cp2 = os.path.join(V0, "input", "08-stability", "run-2026-12-27T06-16-36", "checkpoints.jsonl")
    cp3 = os.path.join(V0, "input", "08-stability", "run-2026-12-27T09-20-16", "checkpoints.jsonl")
    cp4 = os.path.join(V0, "input", "08-stability", "run-2026-12-27T14-46-57", "checkpoints.jsonl")
    res4 = os.path.join(V0, "input", "08-stability", "run-2026-12-27T14-46-57", "desktop-recording", "resources.jsonl")
    comp = os.path.join(V0, "input", "08-stability", "run-2026-12-27T14-46-57", "COMPLETION-NOTE.json")
    mat = os.path.join(V0, "input", "11-tests", "acceptance-matrix.md")
    seg0 = os.path.join(V0, "input", "08-stability", "run-2026-12-27T14-46-57", "desktop-recording", "seg-000-144726Z.webm")
    seg12 = os.path.join(V0, "input", "08-stability", "run-2026-12-27T14-46-57", "desktop-recording", "seg-012-174809Z.webm")
    png12 = os.path.join(PUBLISH, "FRAME-EVIDENCE", "seg-012-174809Z-last.png")

    claims = [
        {"claim_id": "TC-01", "claim": "权威冻结 ZIP 身份 3cd36ba0…/287,604,175B/59 成员",
         "evidence": [ev(V0_ZIP, "whole file", note="whole-file SHA-256 measured directly from V0 authoritative ZIP"),
                      ev(os.path.join(V0, "SHA256SUMS.txt"), "58 lines")],
         "method": "whole-file SHA-256 + raw ZIP member walk (s1_archive_byte_accounting.py)",
         "result": "verified", "verdict_matrix_key": "ARCHIVE_MEMBER_STATUS", "limitations": []},
        {"claim_id": "TC-02", "claim": "16,882B 差异=两个容器的互斥结构差（59 内容成员零差异）",
         "evidence": [ev(V0_ZIP, "whole file + 59 members"),
                      ev(CL_ZIP, "whole file + 80 raw entries"),
                      ev(os.path.join(PUBLISH, "FINAL-ARCHIVE-BYTE-ACCOUNTING.json"), "raw_size_delta / decomposition / sum_check / unexplained_residual")],
         "method": "raw EOCD / Central Directory / Local File Header disjoint region accounting",
         "result": "verified", "verdict_matrix_key": "ARCHIVE_BYTE_ACCOUNTING_STATUS", "limitations": []},
        {"claim_id": "TC-03", "claim": "三分片拼接还原 35ffb501…",
         "evidence": [ev(CL_ZIP, "whole file"),
                      ev(os.path.join(DESK, "DLOS-GLM-Phase2-STABILITY-EVIDENCE-AUDIT-CORRECTION-01", "_shards", "p1"), "whole file"),
                      ev(os.path.join(DESK, "DLOS-GLM-Phase2-STABILITY-EVIDENCE-AUDIT-CORRECTION-01", "_shards", "p2"), "whole file"),
                      ev(os.path.join(DESK, "DLOS-GLM-Phase2-STABILITY-EVIDENCE-AUDIT-CORRECTION-01", "_shards", "p3"), "whole file")],
         "method": "sequential concat + whole-file SHA-256 (s1_archive_byte_accounting.py)",
         "result": "verified", "verdict_matrix_key": "SHARD_RECONSTRUCTION_STATUS", "limitations": []},
        {"claim_id": "TC-04", "claim": "R1=v0.2.5（误载）",
         "evidence": [ev(cp1, "4 diag.version=v0.2.5"),
                      ev(os.path.join(V0, "input", "08-stability", "run-2026-12-27T05-37-18", "SUPERSEDED-NOTE.json"), "whole file")],
         "method": "in-run diag.version read", "result": "verified",
         "verdict_matrix_key": "HISTORICAL_MATRIX_STATUS", "limitations": []},
        {"claim_id": "TC-05", "claim": "R2/R3/R4=v0.2.6",
         "evidence": [ev(cp2, "4 diag.version=v0.2.6"), ev(cp3, "21 valid diag.version=v0.2.6"), ev(cp4, "20 diag.version=v0.2.6")],
         "method": "in-run diag.version read", "result": "verified",
         "verdict_matrix_key": "HISTORICAL_MATRIX_STATUS", "limitations": []},
        {"claim_id": "TC-06", "claim": "无任何单轮达 8h；E3_TEST_STATUS=NOT_EXECUTED",
         "evidence": [ev(cp3, "first→last valid 3.2316h"), ev(cp4, "first→last 3.1667h"),
                      ev(os.path.join(PUBLISH, "FINAL-E3-E4-STATUS-REVIEW.json"), "E3_TEST_STATUS")],
         "method": "checkpoint span recomputation", "result": "verified",
         "verdict_matrix_key": "E3_E4_STATUS_REVIEW", "limitations": ["不累计不同运行实例"]},
        {"claim_id": "TC-07", "claim": "R4 录像 13 段逐段帧数 901/899×10/898/672，合计 11,461，帧链连续（0→11460）",
         "evidence": [ev(seg0, "901 frames decoded"), ev(seg12, "672 frames decoded (truncated)"),
                      ev(os.path.join(PUBLISH, "FINAL-RUN04-VIDEO-REVIEW.json"), "totals / segments")],
         "method": "full frame-by-frame decode with OpenCV 5.1.0 (s2_video_frame_verification.py)",
         "result": "verified", "verdict_matrix_key": "VIDEO_EVIDENCE_STATUS",
         "limitations": ["seg-012 截断（file_integrity_complete=PARTIAL）"]},
        {"claim_id": "TC-08", "claim": "12 个段边界：11 严格递增 + 1 同秒（17:18:02Z，帧号连续）",
         "evidence": [ev(os.path.join(PUBLISH, "FINAL-VIDEO-BOUNDARY-MATRIX.json"), "summary / boundaries[9]"),
                      ev(os.path.join(PUBLISH, "FINAL-RUN04-VIDEO-REVIEW.json"), "boundaries")],
         "method": "burned-stamp boundary table from V1/V2/V3 visual read + decoded frame id delta (s2)",
         "result": "verified", "verdict_matrix_key": "VIDEO_EVIDENCE_STATUS",
         "limitations": ["烙印文字为 V1/V2/V3 目验读取的固定基线，本轮未重新 OCR"]},
        {"claim_id": "TC-09", "claim": "R4 指标（FPS 56.99-59.76 中位 57.12; p95 末窗 18.2/跨窗最大 18.3; 堆 0.7-1.5MB; 控制台错误 0）",
         "evidence": [ev(cp4, "20 rows"), ev(res4, "12 rows")],
         "method": "statistics from raw fields", "result": "verified",
         "verdict_matrix_key": "EVIDENCE_TRACEABILITY_STATUS", "limitations": ["窗口内观察，不外推"]},
        {"claim_id": "TC-10", "claim": "37 条矩阵 29/4/0/0/4 且逐 ID 核验",
         "evidence": [ev(mat, "37 records")],
         "method": "row-level parse (FINAL-HISTORICAL-MATRIX-REVIEW.json)", "result": "verified",
         "verdict_matrix_key": "HISTORICAL_MATRIX_STATUS", "limitations": ["文件内一条过期 prose 总结行（LOW，未改原始文件）"]},
        {"claim_id": "TC-11", "claim": "ME-01..13 缺口全部披露且确认",
         "evidence": [ev(os.path.join(V0, "MISSING-EVIDENCE-REGISTER.json"), "13 items"),
                      ev(os.path.join(PUBLISH, "FINAL-MISSING-EVIDENCE-REVIEW.json"), "items")],
         "method": "逐项对照原始证据", "result": "verified",
         "verdict_matrix_key": "EVIDENCE_TRACEABILITY_STATUS", "limitations": []},
        {"claim_id": "TC-12", "claim": "设备离线 18:00:06Z 根因未知",
         "evidence": [ev(comp, "termination 节")],
         "method": "no OS event log available (ME-11)", "result": "NOT_VERIFIABLE",
         "verdict_matrix_key": "REPRODUCIBILITY_STATUS", "limitations": ["需要 OS 级事件日志才能判定"]},
        {"claim_id": "TC-13", "claim": "seg-012 末帧非黑屏（last_frame_dark=false）",
         "evidence": [ev(png12, "FRAME-EVIDENCE/seg-012-174809Z-last.png"),
                      ev(seg12, "last decoded frame (672nd, global #11460)"),
                      ev(os.path.join(PUBLISH, "FINAL-RUN04-VIDEO-REVIEW.json"), "seg012.last_frame_analysis")],
         "method": "PNG 与解码末帧逐像素相等；固定阈值 mean_bgr<40 & median_gray<40 & dark_frac(gray<20)>0.5；mean 105.37 / median 130 / dark_frac 1.94%",
         "result": "verified", "verdict_matrix_key": "VIDEO_EVIDENCE_STATUS", "limitations": []},
        {"claim_id": "TC-14", "claim": "全局一致性矩阵字段类型修复且 all_consistent_after_notation 由检查项计算",
         "evidence": [ev(os.path.join(PUBLISH, "FINAL-GLOBAL-CONSISTENCY-MATRIX.json"), "field_types / final_package_consistency / all_consistent_after_notation"),
                      ev(os.path.join(ROOT, "02-scripts", "s4_global_consistency.py"), "strict-typed check generator"),
                      ev(os.path.join(ROOT, "03-logs", "s4_global_consistency.json"), "actual execution result")],
         "method": "s4_global_consistency.py strict-typed checks; s3_inventory_and_identity.py derives verdicts",
         "result": "verified", "verdict_matrix_key": "GLOBAL_CONSISTENCY_STATUS", "limitations": []},
        {"claim_id": "TC-15", "claim": "Final Closure-02 输入 ZIP 身份 ba3db79b… / 16,224,061B / 66 成员，只读冻结",
         "evidence": [ev(FC02_ZIP, "whole file"), ev(os.path.join(ROOT, "INPUT-IDENTITY.json"), "input_zip / input_dir")],
         "method": "whole-file SHA-256 + zip member walk + read-only frozen copy (s0_freeze_input.py)",
         "result": "verified", "verdict_matrix_key": "INPUT_IDENTITY_STATUS", "limitations": []},
        {"claim_id": "TC-16", "claim": "AC-03 Owner 方案 A 裁定（2026-12-28）保持有效，不主张 v0.2.5 与 v0.2.6 等价",
         "evidence": [ev(OWNER_ADDENDUM, "whole file")],
         "method": "Owner decision addendum preserved verbatim outside modified scope",
         "result": "verified", "verdict_matrix_key": "HISTORICAL_MATRIX_STATUS", "limitations": ["AC-03 不可证明结项不等于 PASS"]},
    ]

    out = {
        "schema": "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01/claim-to-evidence-matrix/v2",
        "task": "DLOS-GLM-VISUAL-LIFE-ENGINE-ROUND03-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01",
        "generated_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "policy": "Every evidence SHA-256 is measured from the actual file; authoritative ZIP whole-file SHA-256 is explicit (TC-01/TC-02/TC-15); no self-declared PASS report is used as sole proof.",
        "measured_authoritative_zip_sha256": sha_file(V0_ZIP),
        "claims": claims,
        "claim_count": len(claims),
        "verified_count": sum(1 for c in claims if c["result"] == "verified"),
        "not_verifiable_count": sum(1 for c in claims if c["result"] == "NOT_VERIFIABLE"),
        "verdict_mapping": sorted({c["verdict_matrix_key"] for c in claims}),
    }
    with open(os.path.join(PUBLISH, "FINAL-CLAIM-TO-EVIDENCE-MATRIX.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(json.dumps({"claims": out["claim_count"], "verified": out["verified_count"],
                      "not_verifiable": out["not_verifiable_count"],
                      "authoritative_zip_sha256": out["measured_authoritative_zip_sha256"]}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
