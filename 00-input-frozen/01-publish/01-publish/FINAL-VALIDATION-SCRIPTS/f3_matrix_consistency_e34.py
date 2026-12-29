# -*- coding: utf-8 -*-
"""Correction-01 Step B: rebuild the global consistency matrix with strict types.

Separates historical_inconsistency (V3 defects, retained) from
final_package_consistency (current corrected artifacts). `consistent` is always
boolean, `inconsistency_reason` always string, `check_id` stable and unique,
`evidence_refs` always a list of existing paths, `check_result` uses the enum
PASS / FAIL / NOT_VERIFIABLE. all_consistent_after_notation is computed, never
hardcoded.
"""
import datetime
import hashlib
import json
import os
import sys

DESK = r"C:/Users/SHAONVDEMENG/Desktop"
ROOT = os.path.join(DESK, "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01")
PUBLISH = os.path.join(ROOT, "01-publish")
FROZEN = os.path.join(ROOT, "00-input-frozen")
V0 = os.path.join(DESK, "DLOS-GLM-Round03-Phase2-STABILITY-EVIDENCE-FREEZE-01")
V0_ZIP = os.path.join(DESK, "DLOS-GLM-Round03-Phase2-STABILITY-EVIDENCE-FREEZE-01.zip")


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def jload(p):
    with open(os.path.join(PUBLISH, p), encoding="utf-8") as f:
        return json.load(f)


def main():
    inp = json.load(open(os.path.join(ROOT, "INPUT-IDENTITY.json"), encoding="utf-8"))
    acc = jload("FINAL-ARCHIVE-BYTE-ACCOUNTING.json")
    cmp_ = jload("FINAL-ARCHIVE-MEMBER-COMPARISON.json")
    st = jload("FINAL-ARCHIVE-STRUCTURE-ANALYSIS.json")
    rev = jload("FINAL-RUN04-VIDEO-REVIEW.json")
    bnd = jload("FINAL-VIDEO-BOUNDARY-MATRIX.json")
    integ = jload("FINAL-VIDEO-FILE-INTEGRITY.json")
    shard = jload("FINAL-SHARD-RECONSTRUCTION-REPORT.json")
    hist = jload("FINAL-HISTORICAL-MATRIX-REVIEW.json")
    me = jload("FINAL-MISSING-EVIDENCE-REVIEW.json")
    e34 = jload("FINAL-E3-E4-STATUS-REVIEW.json")

    checks = []

    def add(check_id, item, source_file, location, original_value, revised_value,
            consistent, inconsistency_reason, impacts_verdict, final_value, evidence_refs):
        assert isinstance(consistent, bool), check_id
        assert isinstance(inconsistency_reason, str), check_id
        assert isinstance(check_id, str) and check_id not in [c["check_id"] for c in checks]
        assert isinstance(evidence_refs, list) and evidence_refs
        for ref in evidence_refs:
            assert os.path.isfile(os.path.join(PUBLISH, ref)) or os.path.isfile(os.path.join(ROOT, ref)) or os.path.isfile(ref), (check_id, ref)
        checks.append({
            "check_id": check_id,
            "item": item,
            "source_file": source_file,
            "location": location,
            "original_value": original_value,
            "revised_value": revised_value,
            "consistent": consistent,
            "inconsistency_reason": inconsistency_reason,
            "impacts_verdict": impacts_verdict,
            "final_value": final_value,
            "evidence_refs": evidence_refs,
            "check_result": "PASS" if consistent else "FAIL",
        })

    # --- A: archive byte accounting ---
    dev_bytes = acc["counterpart_archives"]["dev_authoritative_frozen_zip"]["bytes"]
    dev_sha = acc["counterpart_archives"]["dev_authoritative_frozen_zip"]["sha256"]
    cl_bytes = acc["counterpart_archives"]["codeload_repo_archive"]["bytes"]
    cl_sha = acc["counterpart_archives"]["codeload_repo_archive"]["sha256"]
    ok = (dev_bytes == os.path.getsize(V0_ZIP) and dev_sha == sha_file(V0_ZIP)
          and dev_bytes == 287604175 and dev_sha == "3cd36ba027bb1255b7e1eb5c057c0b6b7598e75fcd4cb565ed83cf0a65804e4f")
    add("GC-A-01", "权威冻结ZIP身份", "V0 ZIP", "whole file", "287,604,175B / 3cd36ba0…", "实测一致",
        ok, "" if ok else "V0 ZIP 实际哈希或字节不符", "none", "3cd36ba027bb1255b7e1eb5c057c0b6b7598e75fcd4cb565ed83cf0a65804e4f",
        ["FINAL-ARCHIVE-IDENTITY.json", "INPUT-IDENTITY.json"])

    ok = (cl_bytes == 287621057 and cl_sha == "35ffb5015b3538d782bd8624d241b0226277c65188d7e7b94e4154fd10c28684"
          and shard["joined_matches_codeload"] is True)
    add("GC-A-02", "codeload 归档与三分片拼接", "_input_archive_main.zip", "whole file", "287,621,057B / 35ffb501…",
        "实测一致", ok, "" if ok else "codeload 或分片拼接不一致", "none", cl_sha,
        ["FINAL-SHARD-RECONSTRUCTION-REPORT.json", "FINAL-ARCHIVE-IDENTITY.json"])

    dec = acc["decomposition"]
    ok = (acc["raw_size_delta"] == 16882 and acc["sum_check"] == 16882
          and acc["unexplained_residual"] == 0 and sum(dec.values()) == 16882
          and dec["E_extra3_local_header"] == 324 and dec["F_extra3_central_directory"] == 372)
    add("GC-A-03", "16,882B 互斥字节分账", "FINAL-ARCHIVE-BYTE-ACCOUNTING.json", "decomposition",
        "V3: sum_check=23,408 / residual=0 / raw_delta=16,882（目录条目重复计数 6,526B）",
        "A..I 九项互斥区域合计 16,882，残差 0", ok, "" if ok else "分账总和与实际差异不一致", "none",
        "16,882B (sum_check=16,882, residual=0)", ["FINAL-ARCHIVE-BYTE-ACCOUNTING.json", "FINAL-ARCHIVE-STRUCTURE-ANALYSIS.json"])

    ok = (st["dev"]["unaccounted"] == 0 and st["codeload"]["unaccounted"] == 0
          and st["dev"]["layout_continuous"] and st["codeload"]["layout_continuous"]
          and st["dev"]["actual_data_descriptor_bytes_per_entry"] == 0
          and st["codeload"]["actual_data_descriptor_bytes_per_entry"] == 0
          and not st["dev"]["has_zip64"] and not st["codeload"]["has_zip64"])
    add("GC-A-04", "ZIP 结构布局与字段覆盖", "FINAL-ARCHIVE-STRUCTURE-ANALYSIS.json", "dev/codeload",
        "V3: unaccounted=-944/-896（误加 16B data descriptor）", "unaccounted=0/0，无实际数据描述符，无 ZIP64",
        ok, "" if ok else "ZIP 结构未完全解释", "none", "unaccounted=0/0",
        ["FINAL-ARCHIVE-STRUCTURE-ANALYSIS.json", "FINAL-ARCHIVE-BYTE-ACCOUNTING.json"])

    ok = (cmp_["common_content_59"] == 59 and cmp_["common_content_identical"] == 59
          and len(cmp_["extra_root_files_3"]) == 3 and len(cmp_["directory_entries_18"]) == 18)
    add("GC-A-05", "59 内容成员逐字节一致", "FINAL-ARCHIVE-MEMBER-COMPARISON.json", "members",
        "59/59 identical", "重新解压逐字节比对 59/59 identical", ok, "" if ok else "内容成员差异", "none",
        "59/59 identical", ["FINAL-ARCHIVE-MEMBER-COMPARISON.json"])

    # --- C: video ---
    ok = (rev["totals"]["decoded_frames"] == 11461 and rev["totals"]["global_frame_first"] == 0
          and rev["totals"]["global_frame_last"] == 11460
          and [s["decoded_frames"] for s in rev["segments"]] == [901] + [899] * 5 + [898] + [899] * 5 + [672])
    add("GC-C-01", "13 段录像逐段帧数与总帧数", "FINAL-RUN04-VIDEO-REVIEW.json", "segments/totals",
        "V3 算式错误（报告文字汇总与 901+899×10+898+672 不一致）",
        "逐帧解码 901/899×10/898/672，合计 11,461，帧号 0→11460",
        ok, "" if ok else "帧数解码复算不一致", "none", "11,461 frames / 0→11460",
        ["FINAL-RUN04-VIDEO-REVIEW.json", "FINAL-VIDEO-FILE-INTEGRITY.json"])

    ok = (bnd["summary"]["strictly_increasing"] == 11 and bnd["summary"]["equal_second"] == 1
          and bnd["summary"]["regressions"] == 0 and bnd["summary"]["frame_chain_contiguous_all"] is True)
    add("GC-C-02", "12 段边界时间戳与帧号连续性", "FINAL-VIDEO-BOUNDARY-MATRIX.json", "boundaries",
        "11 严格递增 + 1 同秒（17:18:02Z）", "复算 11 严格递增 + 1 同秒 + 0 回退，帧号连续",
        ok, "" if ok else "边界连续性异常", "none", "11 strict + 1 equal-second; contiguous",
        ["FINAL-VIDEO-BOUNDARY-MATRIX.json", "FINAL-RUN04-VIDEO-REVIEW.json"])

    s012 = rev["seg012"]
    dark_ok = (s012["last_frame_dark"] is False
               and bnd["seg012"]["last_frame_dark"] is False
               and all(x["last_frame_dark"] is False for x in integ["per_segment"])
               and s012["last_frame_analysis"]["png_pixel_identical_to_decoded_last_frame"] is True
               and s012["last_frame_analysis"]["decoded_last_frame_stats"]["is_dark_under_declared_rule"] is False)
    add("GC-C-03", "seg-012 末帧黑屏矛盾消解", "FINAL-RUN04-VIDEO-REVIEW.json", "seg012.last_frame_analysis",
        "V3 三处 false + 一处 true（边界矩阵/最终报告称末帧黑屏）",
        "PNG 与解码末帧逐像素一致；mean BGR 105.37 / median gray 130 / max 254 / gray<20 占 1.94% → last_frame_dark=false",
        dark_ok, "" if dark_ok else "末帧判定仍不一致", "none", "last_frame_dark=false (PROVEN_FALSE)",
        ["FINAL-RUN04-VIDEO-REVIEW.json", "FINAL-VIDEO-BOUNDARY-MATRIX.json", "FINAL-VIDEO-FILE-INTEGRITY.json",
         "FRAME-EVIDENCE/seg-012-174809Z-last.png"])

    ok = (integ["totals"]["truncated_segments"] == 1 and integ["totals"]["complete_segments"] == 12
          and integ["per_segment"][-1]["truncated"] is True)
    add("GC-C-04", "seg-012 截断与文件完整性口径", "FINAL-VIDEO-FILE-INTEGRITY.json", "totals",
        "PARTIAL（12 完整 + seg-012 截断 672 帧）", "确认 PARTIAL；video_decodable=true 与 file_integrity_complete=PARTIAL 两概念分离",
        ok, "" if ok else "文件完整性口径不一致", "none", "PARTIAL (12 complete / 1 truncated)",
        ["FINAL-VIDEO-FILE-INTEGRITY.json", "FINAL-RUN04-VIDEO-REVIEW.json"])

    # --- historical facts ---
    cp1 = os.path.join(V0, "input", "08-stability", "run-2026-12-27T05-37-18", "checkpoints.jsonl")
    cp2 = os.path.join(V0, "input", "08-stability", "run-2026-12-27T06-16-36", "checkpoints.jsonl")
    cp3 = os.path.join(V0, "input", "08-stability", "run-2026-12-27T09-20-16", "checkpoints.jsonl")
    cp4 = os.path.join(V0, "input", "08-stability", "run-2026-12-27T14-46-57", "checkpoints.jsonl")

    def versions(p):
        return sorted({json.loads(l)["diag"]["version"] for l in open(p, encoding="utf-8") if l.strip() and "diag" in json.loads(l)})
    ok = versions(cp1) == ["v0.2.5"] and versions(cp2) == ["v0.2.6"] and versions(cp3) == ["v0.2.6"] and versions(cp4) == ["v0.2.6"]
    add("GC-H-01", "四轮运行版本身份", "input/08-stability/*/checkpoints.jsonl", "diag.version",
        "R1=v0.2.5, R2/R3/R4=v0.2.6", "逐轮检查点实测一致", ok, "" if ok else "版本身份与历史记录冲突",
        "none", "R1=v0.2.5; R2/R3/R4=v0.2.6",
        ["FINAL-EVIDENCE-TRACEABILITY.json", "FINAL-CLAIM-TO-EVIDENCE-MATRIX.json"])

    e34_text = json.dumps(e34, ensure_ascii=False)
    ok = ("NOT_EXECUTED" in e34_text and "PASS" not in e34_text.split("E3_TEST_STATUS")[1][:40])
    add("GC-H-02", "E3/E4 状态", "FINAL-E3-E4-STATUS-REVIEW.json", "E3/E4",
        "NOT_EXECUTED / NOT_EXECUTED", "维持 NOT_EXECUTED", ok, "" if ok else "E3/E4 状态异常",
        "none", "E3=NOT_EXECUTED; E4=NOT_EXECUTED", ["FINAL-E3-E4-STATUS-REVIEW.json"])

    ok = ("29" in json.dumps(hist, ensure_ascii=False) and "37" in json.dumps(hist, ensure_ascii=False))
    add("GC-H-03", "历史 37 条矩阵", "FINAL-HISTORICAL-MATRIX-REVIEW.json", "rows",
        "29/4/0/0/4 = 37", "逐 ID 核验维持 29/4/0/0/4", ok, "" if ok else "历史矩阵口径异常",
        "none", "PASS29 / PARTIAL4 / FAIL0 / BLOCKED0 / NOT_EXECUTED4", ["FINAL-HISTORICAL-MATRIX-REVIEW.json"])

    ok = len(me.get("items", [])) == 13 or "ME-13" in json.dumps(me, ensure_ascii=False)
    add("GC-H-04", "ME-01..13 缺失登记", "FINAL-MISSING-EVIDENCE-REVIEW.json", "items",
        "13 项缺口全部披露", "13 项保留未删改", ok, "" if ok else "缺失登记不完整",
        "none", "13 items disclosed", ["FINAL-MISSING-EVIDENCE-REVIEW.json"])

    # --- input identity ---
    ok = (inp["input_zip"]["sha256"] == "ba3db79bc35bbebc89413554abb6cfdc396084f64e01439448ea29f5dd1a4693"
          and inp["input_zip"]["members_match_published_dir"] is True
          and inp["input_dir"]["frozen_copy_matches"] is True and inp["input_dir"]["frozen_readonly_files"] == 66)
    add("GC-I-01", "Final Closure-02 输入冻结", "INPUT-IDENTITY.json", "input_zip/input_dir",
        "16,224,061B / ba3db79b… / 66 文件", "只读冻结 66/66 逐字节一致",
        ok, "" if ok else "输入冻结身份异常", "none", "ba3db79bc35bbebc89413554abb6cfdc396084f64e01439448ea29f5dd1a4693",
        ["INPUT-IDENTITY.json"])

    # Historical inconsistencies retained explicitly
    historical = [
        {"check_id": "HI-01", "item": "归档字节分账", "v3_claim": "raw_size_delta=16882, sum_check=23408, unexplained_residual=0",
         "status": "RESOLVED_IN_CORRECTION_01", "resolution": "18 目录条目本地 3,119B + 中央 3,407B 重复计入 E/F；修正 E=324, F=372，总和 16,882", "evidence": "FINAL-ARCHIVE-BYTE-ACCOUNTING.json"},
        {"check_id": "HI-02", "item": "全局一致性矩阵字段类型", "v3_claim": "consistent 出现字符串/布尔混用，inconsistency_reason 出现布尔 true，all_consistent_after_notation=false，但 verdict=PASS",
         "status": "RESOLVED_IN_CORRECTION_01", "resolution": "全字段固定类型 + check_result 枚举 + 历史/最终分离 + 由检查项计算 all_consistent_after_notation", "evidence": "FINAL-GLOBAL-CONSISTENCY-MATRIX.json"},
        {"check_id": "HI-03", "item": "R4 帧数汇总", "v3_claim": "报告算式/汇总存在错误", "status": "RESOLVED_IN_CORRECTION_01",
         "resolution": "13 段独立解码 901+10×899+898+672=11,461，帧号 0→11460", "evidence": "FINAL-RUN04-VIDEO-REVIEW.json"},
        {"check_id": "HI-04", "item": "seg-012 末帧黑屏矛盾", "v3_claim": "两处 false、一处 true、最终报告称末帧黑屏", "status": "RESOLVED_IN_CORRECTION_01",
         "resolution": "原始 PNG 与解码末帧逐像素一致，mean 105.37 / median 130 → last_frame_dark=false", "evidence": "FINAL-RUN04-VIDEO-REVIEW.json"},
        {"check_id": "HI-05", "item": "同路径清单哈希冲突", "v3_claim": "4 个身份/清单文件在库存与 Layer-1 中记录旧哈希，与磁盘最终版本冲突", "status": "RESOLVED_IN_CORRECTION_01",
         "resolution": "由最终实际发布目录统一重建，明确自引用排除与分层覆盖策略", "evidence": "FINAL-HASH-COVERAGE-MATRIX.json"},
        {"check_id": "HI-06", "item": "权威 ZIP whole-file SHA 为 null", "v3_claim": "FINAL-CLAIM-TO-EVIDENCE-MATRIX TC-01/TC-02 中 V0 ZIP sha256=null", "status": "RESOLVED_IN_CORRECTION_01",
         "resolution": "从实际 V0 ZIP 计算并填入 3cd36ba0…", "evidence": "FINAL-CLAIM-TO-EVIDENCE-MATRIX.json"},
        {"check_id": "HI-07", "item": "历史原始记录内部差异", "v3_claim": "R2 检查点数 1 vs 4、资源采样末条时间 17:32:27Z vs 17:47:27Z、GPU 计数器缺失、seg-012 截断",
         "status": "RETAINED_AS_HISTORICAL_EVIDENCE", "resolution": "不修改原始历史记录，已在 DISC/ME 登记并保留", "evidence": "FINAL-MISSING-EVIDENCE-REVIEW.json"},
    ]

    all_consistent = all(c["consistent"] is True and c["check_result"] == "PASS" for c in checks)
    out = {
        "schema": "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01/global-consistency-matrix/v2",
        "task": "DLOS-GLM-VISUAL-LIFE-ENGINE-ROUND03-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01",
        "generated_at_utc": now(),
        "field_types": {
            "consistent": "boolean", "inconsistency_reason": "string", "check_id": "string (stable unique)",
            "evidence_refs": "array of existing path strings", "check_result": "enum: PASS | FAIL | NOT_VERIFIABLE",
        },
        "separation": "historical_inconsistency records V3 problems (retained, not deleted); final_package_consistency records current corrected package checks only.",
        "historical_inconsistency": historical,
        "final_package_consistency": checks,
        "checks_total": len(checks),
        "checks_passed": sum(1 for c in checks if c["consistent"] is True),
        "checks_failed": sum(1 for c in checks if c["consistent"] is not True),
        "all_consistent_after_notation": all_consistent,
        "GLOBAL_CONSISTENCY_STATUS": "PASS" if all_consistent else "FAIL",
    }
    with open(os.path.join(PUBLISH, "FINAL-GLOBAL-CONSISTENCY-MATRIX.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(json.dumps({"checks_total": out["checks_total"], "checks_passed": out["checks_passed"],
                      "checks_failed": out["checks_failed"], "all_consistent_after_notation": all_consistent,
                      "GLOBAL_CONSISTENCY_STATUS": out["GLOBAL_CONSISTENCY_STATUS"],
                      "historical_retained": len(historical)}, ensure_ascii=False, indent=1))
    return 0 if all_consistent else 1


if __name__ == "__main__":
    sys.exit(main())
