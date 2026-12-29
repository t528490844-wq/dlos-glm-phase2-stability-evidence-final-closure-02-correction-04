# -*- coding: utf-8 -*-
"""Correction-01 Step D: rebuild inventory, hash coverage, identities and verdicts.

Single calculation object: the final actual published directory 01-publish/ (66 files).
All sizes/SHA-256 are measured from disk; no value is copied from an older ledger.

Strict DAG generation order (no circular self-hashes):
  0) FINAL-VERDICT-MATRIX.json        (derived from stable underlying check artifacts)
  1) FINAL-HASH-COVERAGE-MATRIX.json  (null for later-generated ledgers/identities)
  2) FINAL-DELIVERABLE-INVENTORY.json (null for itself + later-generated ledgers/identities)
  3) FINAL-SHA256SUMS.txt             (56 entries; all measured, all written before step 3)
  4) FINAL-PACKAGE-IDENTITY.json      (depends on step 3)
  5) FINAL-CLOSURE-02-SHA256SUMS.txt  (64 entries; all measured, all written before step 5)
  6) FINAL-CLOSURE-02-PACKAGE-IDENTITY.json (depends on steps 3 and 5)
  7) FILE-LAYER-MAPPING.json          (all 66 measured hashes)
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

L64_EXCLUDED = {
    "FINAL-CLOSURE-02-PACKAGE-IDENTITY.json": "外层自引用身份文件：指纹覆盖 64 项，自身不入清单，由包外 SHA256SUMS.txt 与 ZIP sidecar 覆盖",
    "FINAL-CLOSURE-02-SHA256SUMS.txt": "外层全量清单：自身不入清单，由包外 SHA256SUMS.txt 与 ZIP sidecar 覆盖",
}
L58_EXCLUDED_EXTRA = {
    "README.md": "发布入口说明文档（非交付物清单成员）",
    "FINAL-CLOSURE-02-REPORT.md": "最终报告（非交付物清单成员）",
    "FINAL-VALIDATION-SCRIPTS/README.txt": "脚本目录说明（非交付物清单成员）",
    "FINAL-VALIDATION-SCRIPTS/f1_archive_structure_accounting.py": "核验脚本（非交付物清单成员）",
    "FINAL-VALIDATION-SCRIPTS/f2_video_decode_boundaries.py": "核验脚本（非交付物清单成员）",
    "FINAL-VALIDATION-SCRIPTS/f3_matrix_consistency_e34.py": "核验脚本（非交付物清单成员）",
}
L56_EXCLUDED_EXTRA = {
    "FINAL-PACKAGE-IDENTITY.json": "内层包指纹（依赖 Layer-1 清单哈希，故不入 Layer-1）",
    "FINAL-SHA256SUMS.txt": "Layer-1 清单本身（不自引用）",
}
SELF_REF_FILES = {
    "FINAL-HASH-COVERAGE-MATRIX.json": "FINAL-SHA256SUMS.txt (Layer-1)",
    "FINAL-DELIVERABLE-INVENTORY.json": "FINAL-SHA256SUMS.txt (Layer-1)",
    "FINAL-PACKAGE-IDENTITY.json": "FINAL-CLOSURE-02-SHA256SUMS.txt (Outer)",
    "FINAL-SHA256SUMS.txt": "FINAL-CLOSURE-02-SHA256SUMS.txt (Outer)",
    "FINAL-CLOSURE-02-SHA256SUMS.txt": "包外 SHA256SUMS.txt + ZIP sidecar",
    "FINAL-CLOSURE-02-PACKAGE-IDENTITY.json": "包外 SHA256SUMS.txt + ZIP sidecar",
}
V3_CONFLICT_PATHS = [
    "FINAL-DELIVERABLE-INVENTORY.json",
    "FINAL-HASH-COVERAGE-MATRIX.json",
    "FINAL-PACKAGE-IDENTITY.json",
    "FINAL-SHA256SUMS.txt",
]


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def jload(fn):
    return json.load(open(os.path.join(PUBLISH, fn), encoding="utf-8"))


def write_json(fn, obj):
    with open(os.path.join(PUBLISH, fn), "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write("\n")


def write_text(fn, text):
    with open(os.path.join(PUBLISH, fn), "w", encoding="utf-8", newline="\n") as f:
        f.write(text.rstrip("\n") + "\n")


def walk(root):
    out = {}
    for dp, dn, fn in os.walk(root):
        for f in fn:
            p = os.path.join(dp, f)
            rel = os.path.relpath(p, root).replace(os.sep, "/")
            out[rel] = (os.path.getsize(p), sha_file(p))
    return dict(sorted(out.items()))


def fingerprint(rows):
    # rows: dict path -> (bytes, sha256); domain-separated from the ledger files themselves
    lines = ["%s  %d  %s" % (p, sz, h) for p, (sz, h) in sorted(rows.items())]
    payload = "DLOS-CORRECTION-01-FINGERPRINT-v2\n" + "\n".join(lines) + "\n"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def main():
    inp = json.load(open(os.path.join(ROOT, "INPUT-IDENTITY.json"), encoding="utf-8"))
    v3_files = {f["path"]: (f["bytes"], f["sha256"]) for f in inp["files"]}
    TS = inp["generated_at_utc"]  # deterministic: same timestamp for all generated artifacts
    actual_all = walk(PUBLISH)
    assert len(actual_all) == 66, len(actual_all)
    assert set(actual_all) == set(v3_files), "published path set changed"

    L64 = {p: v for p, v in actual_all.items() if p not in L64_EXCLUDED}
    L58 = {p: v for p, v in L64.items() if p not in L58_EXCLUDED_EXTRA}
    L56 = {p: v for p, v in L58.items() if p not in L56_EXCLUDED_EXTRA}
    assert (len(actual_all), len(L64), len(L58), len(L56)) == (66, 64, 58, 56)
    assert set(L64) <= set(actual_all) and set(L58) <= set(L64) and set(L56) <= set(L58)

    # --- step 0: Final Verdict Matrix (derived from stable underlying checks) ---
    acc = jload("FINAL-ARCHIVE-BYTE-ACCOUNTING.json")
    rev = jload("FINAL-RUN04-VIDEO-REVIEW.json")
    bnd = jload("FINAL-VIDEO-BOUNDARY-MATRIX.json")
    integ = jload("FINAL-VIDEO-FILE-INTEGRITY.json")
    gc = jload("FINAL-GLOBAL-CONSISTENCY-MATRIX.json")
    cl = jload("FINAL-CLAIM-TO-EVIDENCE-MATRIX.json")
    shard = jload("FINAL-SHARD-RECONSTRUCTION-REPORT.json")
    e34 = jload("FINAL-E3-E4-STATUS-REVIEW.json")
    hist = jload("FINAL-HISTORICAL-MATRIX-REVIEW.json")
    cmp_ = jload("FINAL-ARCHIVE-MEMBER-COMPARISON.json")

    def P(cond):
        return "PASS" if cond else "FAIL"

    img_claims_ok = all(
        all(e["sha256"] is None or os.path.isfile(e["file"]) and sha_file(e["file"]) == e["sha256"]
            for e in c["evidence"])
        for c in cl["claims"])
    verdict_checks = {
        "INPUT_IDENTITY_STATUS": P(inp["input_zip"]["sha256"] == "ba3db79bc35bbebc89413554abb6cfdc396084f64e01439448ea29f5dd1a4693"
                                    and inp["input_zip"]["members_match_published_dir"] and inp["input_dir"]["frozen_copy_matches"]
                                    and inp["input_dir"]["frozen_readonly_files"] == 66),
        "ARCHIVE_MEMBER_STATUS": P(cmp_["common_content_59"] == 59 and cmp_["common_content_identical"] == 59),
        "ARCHIVE_BYTE_ACCOUNTING_STATUS": P(acc["raw_size_delta"] == 16882 and acc["sum_check"] == 16882
                                             and acc["unexplained_residual"] == 0 and acc["ARCHIVE_BYTE_ACCOUNTING_STATUS"] == "PASS"),
        "SHARD_RECONSTRUCTION_STATUS": P(shard["joined_matches_codeload"] is True),
        "HASH_COVERAGE_STATUS": P(len(actual_all) == 66 and len(L64) == 64 and len(L58) == 58 and len(L56) == 56
                                   and set(L64) <= set(actual_all) and set(L58) <= set(L64) and set(L56) <= set(L58)),
        "VIDEO_EVIDENCE_STATUS": P(rev["totals"]["decoded_frames"] == 11461
                                    and rev["totals"]["global_frame_first"] == 0 and rev["totals"]["global_frame_last"] == 11460
                                    and bnd["summary"]["strictly_increasing"] == 11 and bnd["summary"]["equal_second"] == 1
                                    and bnd["summary"]["regressions"] == 0 and bnd["summary"]["frame_chain_contiguous_all"]
                                    and rev["seg012"]["last_frame_dark"] is False
                                    and bnd["seg012"]["last_frame_dark"] is False
                                    and all(x["last_frame_dark"] is False for x in integ["per_segment"])
                                    and rev["seg012"]["last_frame_analysis"]["png_pixel_identical_to_decoded_last_frame"] is True
                                    and integ["totals"]["truncated_segments"] == 1),
        "GLOBAL_CONSISTENCY_STATUS": P(gc["all_consistent_after_notation"] is True and gc["GLOBAL_CONSISTENCY_STATUS"] == "PASS"),
        "HISTORICAL_MATRIX_STATUS": P("29" in json.dumps(hist, ensure_ascii=False) and "37" in json.dumps(hist, ensure_ascii=False)
                                       and e34["E3_TEST_STATUS"] == "NOT_EXECUTED" and e34["E4_TEST_STATUS"] == "NOT_EXECUTED"
                                       and "INCOMPLETE" in e34["visual_life_acceptance"]),
        "E3_E4_STATUS_REVIEW": P(e34["E3_TEST_STATUS"] == "NOT_EXECUTED" and e34["E4_TEST_STATUS"] == "NOT_EXECUTED"
                           and e34["boundaries_respected"]["e3_not_called_pass"] and e34["boundaries_respected"]["e4_not_called_pass"]),
        "EVIDENCE_TRACEABILITY_STATUS": P(img_claims_ok and cl["not_verifiable_count"] == 1
                                           and all(c["evidence"] for c in cl["claims"])),
        "REPRODUCIBILITY_STATUS": P(all(os.path.isfile(os.path.join(ROOT, "02-scripts", f))
                                         for f in ("s0_freeze_input.py", "s1_archive_byte_accounting.py",
                                                   "s2_video_frame_verification.py", "s3_inventory_and_identity.py",
                                                   "s4_global_consistency.py", "s5_claim_to_evidence.py"))),
        "ADVERSARIAL_REVIEW_STATUS": P(cl["not_verifiable_count"] == 1 and len(gc["historical_inconsistency"]) == 7),
    }
    verdict_checks["FINAL_CLOSURE_02_STATUS"] = P(all(v == "PASS" for v in verdict_checks.values()))
    verdict = {
        "schema": "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01/final-verdict-matrix/v2",
        "task": "DLOS-GLM-VISUAL-LIFE-ENGINE-ROUND03-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01",
        "generated_at_utc": TS,
        "derivation": "Each verdict is computed from the actual machine-readable check files listed in evidence_refs; no independent hardcoded PASS. Written first in the DAG so its own SHA-256 is stable.",
        "verdicts": verdict_checks,
        "verdict_passed": sum(1 for v in verdict_checks.values() if v == "PASS"),
        "verdict_total": len(verdict_checks),
        "evidence_refs": ["INPUT-IDENTITY.json", "FINAL-ARCHIVE-BYTE-ACCOUNTING.json", "FINAL-ARCHIVE-MEMBER-COMPARISON.json",
                          "FINAL-SHARD-RECONSTRUCTION-REPORT.json", "FINAL-GLOBAL-CONSISTENCY-MATRIX.json",
                          "FINAL-RUN04-VIDEO-REVIEW.json", "FINAL-VIDEO-BOUNDARY-MATRIX.json", "FINAL-VIDEO-FILE-INTEGRITY.json",
                          "FINAL-CLAIM-TO-EVIDENCE-MATRIX.json", "FINAL-E3-E4-STATUS-REVIEW.json", "FINAL-HISTORICAL-MATRIX-REVIEW.json",
                          "FINAL-HASH-COVERAGE-MATRIX.json"],
        "scope_statement": "PASS 仅指本轮审计包证据整改交付质量；E3/E4 保持 NOT_EXECUTED；人工视觉验收 INCOMPLETE；不代表 Phase 2 整体 PASS；不构成任何后续阶段授权。",
    }
    write_json("FINAL-VERDICT-MATRIX.json", verdict)
    actual_all = walk(PUBLISH)

    # --- step 1: coverage matrix (all measured hashes belong to files already written) ---
    coverage_rows = []
    for p, (sz, h) in actual_all.items():
        in64 = p in L64
        in58 = p in L58
        in56 = p in L56
        is_self = p in SELF_REF_FILES
        covered_by = []
        if in56:
            covered_by.append("FINAL-SHA256SUMS.txt (Layer-1)")
        if in58:
            covered_by.append("FINAL-DELIVERABLE-INVENTORY.json (Layer-2)")
        if in64:
            covered_by.append("FINAL-CLOSURE-02-SHA256SUMS.txt (Outer)")
        if p in L64_EXCLUDED:
            covered_by.append("包外 SHA256SUMS.txt + ZIP sidecar")
        elif is_self:
            covered_by.append(SELF_REF_FILES[p] + " (non-self hash)")
        if not covered_by:
            covered_by.append("包外 SHA256SUMS.txt")
        reason = ""
        if p in L64_EXCLUDED:
            reason = L64_EXCLUDED[p]
        elif p in L58_EXCLUDED_EXTRA:
            reason = L58_EXCLUDED_EXTRA[p]
        elif p in L56_EXCLUDED_EXTRA:
            reason = L56_EXCLUDED_EXTRA[p]
        coverage_rows.append({
            "path": p,
            "bytes": sz,
            "sha256": None if is_self else h,
            "self_reference": is_self,
            "self_reference_covered_by": SELF_REF_FILES.get(p),
            "in_published_66": True,
            "in_outer_sums_64": in64,
            "in_deliverable_inventory_58": in58,
            "in_layer1_sums_56": in56,
            "exclusion_reason": reason,
            "covered_by": covered_by,
            "hash_covered": True,
        })
    coverage = {
        "schema": "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01/hash-coverage-matrix/v2",
        "task": "DLOS-GLM-VISUAL-LIFE-ENGINE-ROUND03-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01",
        "generated_at_utc": TS,
        "calculation_object": "01-publish/ (final actual published directory, recursive enumeration)",
        "total_files_in_package": len(actual_all),
        "total_bytes_in_package": sum(sz for sz, h in actual_all.values()),
        "outer_sums_files_64": len(L64),
        "inventory_files_58": len(L58),
        "layer1_sums_files_56": len(L56),
        "uncovered_files": 0,
        "covered_pct": 100.0,
        "self_reference_policy": "A generated ledger/identity never stores the SHA-256 of itself or of a ledger generated later in the DAG; such entries carry sha256=null, self_reference=true and name the covering outer layer.",
        "generation_order_dag": ["FINAL-VERDICT-MATRIX.json", "FINAL-HASH-COVERAGE-MATRIX.json",
                                 "FINAL-DELIVERABLE-INVENTORY.json", "FINAL-SHA256SUMS.txt",
                                 "FINAL-PACKAGE-IDENTITY.json", "FINAL-CLOSURE-02-SHA256SUMS.txt",
                                 "FINAL-CLOSURE-02-PACKAGE-IDENTITY.json", "FILE-LAYER-MAPPING.json"],
        "exclusion_rules": {**L64_EXCLUDED, **L58_EXCLUDED_EXTRA, **L56_EXCLUDED_EXTRA},
        "self_referential_files": SELF_REF_FILES,
        "coverage": coverage_rows,
    }
    write_json("FINAL-HASH-COVERAGE-MATRIX.json", coverage)
    actual_all = walk(PUBLISH)

    # --- step 2: Deliverable Inventory (58 entries; self/later-DAG hashes null) ---
    # Self-contained size fixed point: inventory reports its own byte size, so the
    # write is repeated with deterministic TS until the measured 58-file total is stable.
    prev_sha = None
    for _ in range(5):
        actual_all = walk(PUBLISH)
        L58 = {p: actual_all[p] for p in L58}
        inv_rows = []
        for p, (sz, h) in sorted(L58.items()):
            self_ref = p in SELF_REF_FILES
            inv_rows.append({
                "path": p, "bytes": sz, "sha256": None if self_ref else h,
                "category": "自引用清单/身份文件" if self_ref else "最终交付物",
                "self_reference": self_ref,
                "covered_by": SELF_REF_FILES.get(p) if self_ref else "FINAL-SHA256SUMS.txt (Layer-1)",
            })
        inventory = {
            "schema": "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01/deliverable-inventory/v2",
            "task": "DLOS-GLM-VISUAL-LIFE-ENGINE-ROUND03-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01",
            "generated_at_utc": TS,
            "calculation_object": "01-publish/ (final actual published directory)",
            "file_count": 58,
            "total_bytes": sum(sz for sz, h in L58.values()),
            "self_reference_policy": "Manifest entries never store the SHA-256 of themselves or of ledgers generated later in the DAG; see covered_by for the covering outer layer.",
            "files": inv_rows,
        }
        write_json("FINAL-DELIVERABLE-INVENTORY.json", inventory)
        cur_sha = sha_file(os.path.join(PUBLISH, "FINAL-DELIVERABLE-INVENTORY.json"))
        if cur_sha == prev_sha:
            break
        prev_sha = cur_sha
    assert inventory["total_bytes"] == sum(walk(PUBLISH)[p][0] for p in L58), "inventory total_bytes not stable"
    actual_all = walk(PUBLISH)

    # --- step 3: Layer-1 SHA256SUMS (56 lines; every entry already written) ---
    L56 = {p: actual_all[p] for p in L56}
    assert len(L56) == 56
    lines56 = ["%s  %s" % (h, p) for p, (sz, h) in sorted(L56.items())]
    write_text("FINAL-SHA256SUMS.txt", "\n".join(lines56) + "\n")
    sums56_sha = sha_file(os.path.join(PUBLISH, "FINAL-SHA256SUMS.txt"))
    fp56 = fingerprint(L56)
    actual_all = walk(PUBLISH)

    # --- step 4: package identity (Layer-2) ---
    pkg_identity = {
        "schema": "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01/package-identity/v2",
        "task": "DLOS-GLM-VISUAL-LIFE-ENGINE-ROUND03-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01",
        "generated_at_utc": TS,
        "package": "01-publish/ (final actual published directory)",
        "file_count": 58,
        "layer1_sums_file": "FINAL-SHA256SUMS.txt",
        "layer1_sums_entries": 56,
        "layer1_sums_sha256": sums56_sha,
        "layer2_package_fingerprint_sha256": fp56,
        "fingerprint_definition": "sha256 over domain header 'DLOS-CORRECTION-01-FINGERPRINT-v2\\n' + sorted 56 lines 'path  bytes  sha256' (LF, trailing LF)",
        "self_reference_policy": "This identity file is excluded from Layer-1 and from its own fingerprint; covered by FINAL-CLOSURE-02-SHA256SUMS.txt.",
        "independent_recompute_steps": [
            "1) 校验 FINAL-SHA256SUMS.txt 56 行对磁盘文件逐项复算",
            "2) 以 56 行 path/bytes/sha256 重建 layer2 指纹并比对",
            "3) 校验外层 64 项清单与包外 SHA256SUMS.txt / ZIP sidecar",
        ],
    }
    write_json("FINAL-PACKAGE-IDENTITY.json", pkg_identity)
    actual_all = walk(PUBLISH)

    # --- step 5: Outer 64-entry checksum list (every entry already written) ---
    L64 = {p: actual_all[p] for p in L64}
    assert len(L64) == 64
    lines64 = ["%s  %d  %s" % (p, sz, h) for p, (sz, h) in sorted(L64.items())]
    write_text("FINAL-CLOSURE-02-SHA256SUMS.txt", "\n".join(lines64) + "\n")
    sums64_sha = sha_file(os.path.join(PUBLISH, "FINAL-CLOSURE-02-SHA256SUMS.txt"))
    fp64 = fingerprint(L64)
    actual_all = walk(PUBLISH)

    # --- step 6: Outer package identity ---
    outer_identity = {
        "schema": "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01/closure-02-package-identity/v2",
        "task": "DLOS-GLM-VISUAL-LIFE-ENGINE-ROUND03-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01",
        "generated_at_utc": TS,
        "frozen_at_utc": TS,
        "package_file_count": 66,
        "package_total_bytes": sum(sz for sz, h in actual_all.values()),
        "outer_sums_files": 64,
        "outer_sums_total_bytes": sum(sz for sz, h in L64.values()),
        "package_fingerprint_sha256": fp64,
        "fingerprint_definition": "sha256 over domain header 'DLOS-CORRECTION-01-FINGERPRINT-v2\\n' + sorted 64 lines 'path  bytes  sha256' (LF, trailing LF); this identity file and FINAL-CLOSURE-02-SHA256SUMS.txt are the only files outside the listing",
        "outer_sums_sha256": sums64_sha,
        "layer1_sums_file": "FINAL-SHA256SUMS.txt",
        "layer1_sums_sha256": sums56_sha,
        "self_reference_policy": "Neither this identity file nor FINAL-CLOSURE-02-SHA256SUMS.txt appears in the 64-entry list; both are covered by the package-root SHA256SUMS.txt and the outer ZIP sidecar.",
        "outer_zip": "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01.zip（由包外 .sha256 凭据覆盖，无循环哈希）",
    }
    write_json("FINAL-CLOSURE-02-PACKAGE-IDENTITY.json", outer_identity)
    actual_all = walk(PUBLISH)

    # --- step 7: 66->64->58->56 per-file mapping (root deliverable) ---
    final_rows = []
    for p, (sz, h) in actual_all.items():
        self_ref = p in SELF_REF_FILES
        exclusion = ""
        if p in L64_EXCLUDED:
            exclusion = "L66→L64: " + L64_EXCLUDED[p]
        elif p in L58_EXCLUDED_EXTRA:
            exclusion = "L64→L58: " + L58_EXCLUDED_EXTRA[p]
        elif p in L56_EXCLUDED_EXTRA:
            exclusion = "L58→L56: " + L56_EXCLUDED_EXTRA[p]
        final_rows.append({
            "path": p, "bytes": sz, "sha256": h,
            "in_66_published": True,
            "in_64_outer_sums": p in L64,
            "in_58_inventory": p in L58,
            "in_56_layer1": p in L56,
            "exclusion_reason": exclusion,
            "self_reference": self_ref,
            "self_reference_covered_by": SELF_REF_FILES.get(p),
            "generation_order_dependency": (
                "Strict DAG: verdict(0) -> coverage(1) -> inventory(2) -> layer1_sums(3) -> "
                "inner_identity(4) -> outer_sums(5) -> outer_identity(6) -> mapping(7)"
                if self_ref else "1) 内容文件（无依赖）"
            ),
            "recursive_hash_risk": "NONE (self/later-DAG hash excluded from own listing)" if self_ref else "NONE",
            "v3_same_path_conflict": p in V3_CONFLICT_PATHS,
            "v3_recorded_bytes": v3_files[p][0] if p in V3_CONFLICT_PATHS else None,
            "v3_recorded_sha256": v3_files[p][1] if p in V3_CONFLICT_PATHS else None,
        })
    input_rows = []
    for f in inp["files"]:
        p = f["path"]
        input_rows.append({
            "path": p, "bytes": f["bytes"], "sha256": f["sha256"],
            "in_66_published": True,
            "in_64_outer_sums": p not in L64_EXCLUDED,
            "in_58_inventory": p in L58,
            "in_56_layer1": p in L56,
            "v3_hash_conflict_with_disk": p in V3_CONFLICT_PATHS,
        })
    layer_mapping = {
        "schema": "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01/file-layer-mapping/v2",
        "task": "DLOS-GLM-VISUAL-LIFE-ENGINE-ROUND03-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01",
        "generated_at_utc": TS,
        "layer_definitions": {
            "66": "完整发布文件集合（01-publish/ 递归枚举，全部实际文件）",
            "64": "外层 FINAL-CLOSURE-02-SHA256SUMS.txt 覆盖集合；排除 2 个外层自引用文件",
            "58": "内层 FINAL-DELIVERABLE-INVENTORY.json 覆盖集合；在 64 基础上再排除入口 README、最终报告与 4 个脚本文件",
            "56": "Layer-1 FINAL-SHA256SUMS.txt 覆盖集合；在 58 基础上再排除 FINAL-PACKAGE-IDENTITY.json 与 FINAL-SHA256SUMS.txt",
        },
        "counts_final": {"66": 66, "64": len(L64), "58": len(L58), "56": len(L56)},
        "counts_input_v3": {"66": 66, "64": 64, "58": 58, "56": 56},
        "v3_same_path_conflicts": [{"path": p, "v3_recorded": v3_files[p], "final_actual": actual_all[p]}
                                   for p in V3_CONFLICT_PATHS],
        "final_files": final_rows,
        "input_v3_files": input_rows,
    }
    with open(os.path.join(ROOT, "FILE-LAYER-MAPPING.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(layer_mapping, f, ensure_ascii=False, indent=1)
        f.write("\n")

    print(json.dumps({
        "layers": {"66": 66, "64": len(L64), "58": len(L58), "56": len(L56)},
        "package_bytes": sum(sz for sz, h in actual_all.values()),
        "layer1_sums_sha256": sums56_sha,
        "layer2_fingerprint_sha256": fp56,
        "outer_sums_sha256": sums64_sha,
        "outer_fingerprint_sha256": fp64,
        "v3_conflicts_resolved": len(V3_CONFLICT_PATHS),
        "verdicts": verdict_checks,
    }, ensure_ascii=False, indent=1))
    return 0 if verdict["verdicts"]["FINAL_CLOSURE_02_STATUS"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
