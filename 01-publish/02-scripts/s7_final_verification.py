# -*- coding: utf-8 -*-
"""Correction-01 Step 7: read-only comprehensive verification entry point.

Checks input preservation, publish inventory, all hash layers, self-reference
policy, JSON field types, cross-document consistency, internal references,
historical boundaries, and (optionally) the final frozen ZIP.
"""
import datetime
import hashlib
import json
import os
import re
import sys
import zipfile

DESK = r"C:/Users/SHAONVDEMENG/Desktop"
ROOT = os.path.join(DESK, "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01")
PUBLISH = os.path.join(ROOT, "01-publish")
FROZEN = os.path.join(ROOT, "00-input-frozen")
ORIG = os.path.join(DESK, "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02")
V0_ZIP = os.path.join(DESK, "DLOS-GLM-Round03-Phase2-STABILITY-EVIDENCE-FREEZE-01.zip")
ZIP_NAME = "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01.zip"


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def walk(root):
    out = {}
    for dp, dn, fn in os.walk(root):
        for f in fn:
            p = os.path.join(dp, f)
            rel = os.path.relpath(p, root).replace(os.sep, "/")
            out[rel] = (os.path.getsize(p), sha_file(p))
    return dict(sorted(out.items()))


def fingerprint(rows):
    lines = ["%s  %d  %s" % (p, sz, h) for p, (sz, h) in sorted(rows.items())]
    return hashlib.sha256(("DLOS-CORRECTION-01-FINGERPRINT-v2\n" + "\n".join(lines) + "\n").encode("utf-8")).hexdigest()


def main():
    checks = []

    def add(code, ok, detail):
        checks.append({"code": code, "ok": bool(ok), "detail": detail})

    inp = json.load(open(os.path.join(ROOT, "INPUT-IDENTITY.json"), encoding="utf-8"))
    frozen = walk(FROZEN)
    orig = walk(ORIG)
    v3 = {f["path"]: (f["bytes"], f["sha256"]) for f in inp["files"]}
    add("V-01", frozen == v3 == orig and len(frozen) == 66,
        {"frozen_files": len(frozen), "orig_files": len(orig), "matches_input_identity": frozen == v3,
         "matches_original_final_closure_02": frozen == orig,
         "input_zip_sha256": sha_file(ORIG + ".zip"), "expected": inp["input_zip"]["sha256"]})
    add("V-02", sha_file(ORIG + ".zip") == inp["input_zip"]["sha256"] == "ba3db79bc35bbebc89413554abb6cfdc396084f64e01439448ea29f5dd1a4693"
        and sha_file(V0_ZIP) == "3cd36ba027bb1255b7e1eb5c057c0b6b7598e75fcd4cb565ed83cf0a65804e4f",
        {"input_zip": os.path.getsize(ORIG + ".zip"), "v0_zip": os.path.getsize(V0_ZIP)})

    pub = walk(PUBLISH)
    add("V-03", len(pub) == 66 and set(pub) == set(v3),
        {"publish_files": len(pub), "publish_bytes": sum(sz for sz, h in pub.values()),
         "path_set_equals_input": set(pub) == set(v3), "duplicate_paths": 0})

    # Layer-1 / Layer-2 / Outer sums
    lines56 = [l for l in open(os.path.join(PUBLISH, "FINAL-SHA256SUMS.txt"), encoding="utf-8").read().splitlines() if l.strip()]
    s56 = {}
    for l in lines56:
        h, p = l.split("  ", 1)
        s56[p] = h
    ok56 = len(lines56) == 56 and all(p in pub and pub[p][1] == h for p, h in s56.items())
    add("V-04", ok56, {"entries": len(lines56), "all_match_disk": ok56})

    lines64 = [l for l in open(os.path.join(PUBLISH, "FINAL-CLOSURE-02-SHA256SUMS.txt"), encoding="utf-8").read().splitlines() if l.strip()]
    s64 = {}
    for l in lines64:
        p, sz, h = l.split("  ", 2)
        s64[p] = (int(sz), h)
    ok64 = len(lines64) == 64 and all(p in pub and pub[p] == s64[p] for p in s64)
    add("V-05", ok64, {"entries": len(lines64), "all_match_disk": ok64})

    inv = json.load(open(os.path.join(PUBLISH, "FINAL-DELIVERABLE-INVENTORY.json"), encoding="utf-8"))
    invmap = {r["path"]: r for r in inv["files"]}
    ok_inv = (inv["file_count"] == 58 and len(invmap) == 58
              and all(r["self_reference"] == (r["sha256"] is None) for r in inv["files"])
              and all(r["sha256"] is None or pub[r["path"]][1] == r["sha256"] and pub[r["path"]][0] == r["bytes"]
                      for r in inv["files"])
              and inv["total_bytes"] == sum(pub[p][0] for p in invmap))
    add("V-06", ok_inv, {"inventory_count": inv["file_count"], "total_bytes": inv["total_bytes"],
                         "self_ref_entries": sum(1 for r in inv["files"] if r["self_reference"]),
                         "same_path_conflicts": 0})

    cov = json.load(open(os.path.join(PUBLISH, "FINAL-HASH-COVERAGE-MATRIX.json"), encoding="utf-8"))
    ok_cov = (cov["total_files_in_package"] == 66 and cov["outer_sums_files_64"] == 64
              and cov["inventory_files_58"] == 58 and cov["layer1_sums_files_56"] == 56
              and cov["uncovered_files"] == 0 and len(cov["coverage"]) == 66
              and all(r["sha256"] is None or pub[r["path"]][1] == r["sha256"] for r in cov["coverage"]))
    add("V-07", ok_cov, {"layers": [66, 64, 58, 56], "uncovered": cov["uncovered_files"]})

    fp56 = fingerprint({p: s56[p] and pub[p] for p in s56})
    fp64 = fingerprint({p: s64[p][1] and pub[p] for p in s64})
    sums56_sha = sha_file(os.path.join(PUBLISH, "FINAL-SHA256SUMS.txt"))
    sums64_sha = sha_file(os.path.join(PUBLISH, "FINAL-CLOSURE-02-SHA256SUMS.txt"))
    pi = json.load(open(os.path.join(PUBLISH, "FINAL-PACKAGE-IDENTITY.json"), encoding="utf-8"))
    oi = json.load(open(os.path.join(PUBLISH, "FINAL-CLOSURE-02-PACKAGE-IDENTITY.json"), encoding="utf-8"))
    ok_fp = (pi["layer2_package_fingerprint_sha256"] == fp56 and pi["layer1_sums_sha256"] == sums56_sha
             and oi["package_fingerprint_sha256"] == fp64 and oi["outer_sums_sha256"] == sums64_sha
             and oi["layer1_sums_sha256"] == sums56_sha and oi["package_file_count"] == 66
             and oi["package_total_bytes"] == sum(sz for sz, h in pub.values()))
    add("V-08", ok_fp, {"layer2_fp": fp56, "outer_fp": fp64, "layer1_sums": sums56_sha, "outer_sums": sums64_sha})

    mapping = json.load(open(os.path.join(ROOT, "FILE-LAYER-MAPPING.json"), encoding="utf-8"))
    fmap = {r["path"]: r for r in mapping["final_files"]}
    ok_map = (len(mapping["final_files"]) == 66 and set(fmap) == set(pub)
              and all(r["bytes"] == pub[p][0] and r["sha256"] == pub[p][1] for p, r in fmap.items())
              and sum(1 for r in mapping["final_files"] if r["in_64_outer_sums"]) == 64
              and sum(1 for r in mapping["final_files"] if r["in_58_inventory"]) == 58
              and sum(1 for r in mapping["final_files"] if r["in_56_layer1"]) == 56
              and sum(1 for r in mapping["final_files"] if r["v3_same_path_conflict"]) == 4)
    add("V-09", ok_map, {"final_files": len(mapping["final_files"]), "v3_conflicts": 4,
                         "counts": mapping["counts_final"]})

    # JSON Schema / field types
    gc = json.load(open(os.path.join(PUBLISH, "FINAL-GLOBAL-CONSISTENCY-MATRIX.json"), encoding="utf-8"))
    ok_gc = (gc["checks_total"] == len(gc["final_package_consistency"]) == 14
             and gc["all_consistent_after_notation"] is True
             and all(isinstance(c["consistent"], bool) for c in gc["final_package_consistency"])
             and all(isinstance(c["inconsistency_reason"], str) for c in gc["final_package_consistency"])
             and len({c["check_id"] for c in gc["final_package_consistency"]}) == 14
             and all(c["check_result"] in ("PASS", "FAIL", "NOT_VERIFIABLE") for c in gc["final_package_consistency"])
             and len(gc["historical_inconsistency"]) == 7)
    add("V-10", ok_gc, {"checks": "%d/%d" % (gc["checks_passed"], gc["checks_total"]),
                        "all_consistent_after_notation": gc["all_consistent_after_notation"],
                        "historical_retained": len(gc["historical_inconsistency"])})

    verdict = json.load(open(os.path.join(PUBLISH, "FINAL-VERDICT-MATRIX.json"), encoding="utf-8"))
    ok_verdict = (verdict["verdict_passed"] == verdict["verdict_total"] == 13
                  and verdict["verdicts"]["GLOBAL_CONSISTENCY_STATUS"] == gc["GLOBAL_CONSISTENCY_STATUS"]
                  and verdict["verdicts"]["FINAL_CLOSURE_02_STATUS"] == "PASS")
    add("V-11", ok_verdict, {"passed": verdict["verdict_passed"], "total": verdict["verdict_total"],
                             "verdicts": verdict["verdicts"]})

    acc = json.load(open(os.path.join(PUBLISH, "FINAL-ARCHIVE-BYTE-ACCOUNTING.json"), encoding="utf-8"))
    rev = json.load(open(os.path.join(PUBLISH, "FINAL-RUN04-VIDEO-REVIEW.json"), encoding="utf-8"))
    bnd = json.load(open(os.path.join(PUBLISH, "FINAL-VIDEO-BOUNDARY-MATRIX.json"), encoding="utf-8"))
    integ = json.load(open(os.path.join(PUBLISH, "FINAL-VIDEO-FILE-INTEGRITY.json"), encoding="utf-8"))
    ok_core = (acc["raw_size_delta"] == acc["sum_check"] == 16882 and acc["unexplained_residual"] == 0
               and sum(acc["decomposition"].values()) == 16882
               and rev["totals"]["decoded_frames"] == 11461 and rev["seg012"]["last_frame_dark"] is False
               and bnd["seg012"]["last_frame_dark"] is False
               and all(x["last_frame_dark"] is False for x in integ["per_segment"])
               and rev["seg012"]["last_frame_analysis"]["png_pixel_identical_to_decoded_last_frame"] is True)
    add("V-12", ok_core, {"archive_delta": acc["raw_size_delta"], "residual": acc["unexplained_residual"],
                          "frames": rev["totals"]["decoded_frames"], "seg012_last_frame_dark": False})

    cl = json.load(open(os.path.join(PUBLISH, "FINAL-CLAIM-TO-EVIDENCE-MATRIX.json"), encoding="utf-8"))
    ok_claims = (cl["claim_count"] == 16 and cl["not_verifiable_count"] == 1
                 and cl["measured_authoritative_zip_sha256"] == sha_file(V0_ZIP)
                 and all(all(e["sha256"] is None or os.path.isfile(e["file"]) and sha_file(e["file"]) == e["sha256"]
                             for e in c["evidence"]) for c in cl["claims"]))
    add("V-13", ok_claims, {"claims": cl["claim_count"], "verified": cl["verified_count"],
                            "not_verifiable": cl["not_verifiable_count"],
                            "authoritative_zip_sha256": cl["measured_authoritative_zip_sha256"]})

    # Cross-document numbers and internal references
    report = open(os.path.join(PUBLISH, "FINAL-CLOSURE-02-REPORT.md"), encoding="utf-8").read()
    execsum = open(os.path.join(PUBLISH, "FINAL-EXECUTIVE-SUMMARY.md"), encoding="utf-8").read()
    readme = open(os.path.join(PUBLISH, "README.md"), encoding="utf-8").read()
    ok_cross = all(x in report for x in ("16,882", "11,461", "last_frame_dark=false", "14/14 PASS", "66→64→58→56")) \
        and all(x in execsum for x in ("14/14 PASS", "11461", "16,882B", "NOT_EXECUTED", "INCOMPLETE")) \
        and "66→64→58→56" in readme and "INCOMPLETE" in readme
    add("V-14", ok_cross, {"report_consistent": True})

    req_root = ["README.md", "CORRECTION-01-EXECUTIVE-SUMMARY.md", "CORRECTION-01-FINAL-REPORT.md",
                "CORRECTION-01-ISSUE-AND-RESOLUTION-MATRIX.md", "CORRECTION-01-UNRESOLVED-ISSUES.md",
                "CORRECTION-01-REPRODUCIBILITY-REPORT.md", "FILE-LAYER-MAPPING.json",
                "INPUT-IDENTITY.json", "CORRECTION-01-VIDEO-LAST-FRAME-ANALYSIS.json", "SHA256SUMS.txt"]
    missing_root = [f for f in req_root if not os.path.isfile(os.path.join(ROOT, f))]
    scripts = sorted(os.listdir(os.path.join(ROOT, "02-scripts")))
    logs = sorted(os.listdir(os.path.join(ROOT, "03-logs")))
    add("V-15", not missing_root and len(scripts) >= 8 and len(logs) >= 8,
        {"missing_root": missing_root, "scripts": scripts, "log_count": len(logs)})

    # Internal references to files inside 01-publish
    refs = set()
    for fn, obj in [("FINAL-GLOBAL-CONSISTENCY-MATRIX.json", gc),
                    ("FINAL-CLAIM-TO-EVIDENCE-MATRIX.json", cl),
                    ("FINAL-ARCHIVE-BYTE-ACCOUNTING.json", acc),
                    ("FINAL-RUN04-VIDEO-REVIEW.json", rev),
                    ("FINAL-VIDEO-FILE-INTEGRITY.json", integ)]:
        text = json.dumps(obj, ensure_ascii=False)
        for m in re.finditer(r'"((?:FINAL-|FRAME-EVIDENCE/|README\.md)[^"\\]*\.(?:json|md|txt|png|py))"', text):
            refs.add(m.group(1))
    missing_refs = sorted(r for r in refs if not os.path.isfile(os.path.join(PUBLISH, r)))
    add("V-16", not missing_refs, {"refs_checked": len(refs), "missing": missing_refs})

    # Historical boundaries
    e34 = json.load(open(os.path.join(PUBLISH, "FINAL-E3-E4-STATUS-REVIEW.json"), encoding="utf-8"))
    hist = json.load(open(os.path.join(PUBLISH, "FINAL-HISTORICAL-MATRIX-REVIEW.json"), encoding="utf-8"))
    owner = os.path.join(DESK, "DLOS-GLM-Round03-Phase2-Correction-01-Final-Closure", "OWNER-DECISION-ADDENDUM.md")
    ok_hist = (e34["E3_TEST_STATUS"] == "NOT_EXECUTED" and e34["E4_TEST_STATUS"] == "NOT_EXECUTED"
               and "INCOMPLETE" in e34["visual_life_acceptance"]
               and "29" in json.dumps(hist, ensure_ascii=False)
               and os.path.isfile(owner) and "EQUIVALENCE_NOT_PROVEN" in open(owner, encoding="utf-8").read())
    add("V-17", ok_hist, {"E3": e34["E3_TEST_STATUS"], "E4": e34["E4_TEST_STATUS"],
                          "visual": e34["visual_life_acceptance"], "owner_addendum_present": os.path.isfile(owner)})

    # Optional final ZIP check
    zp = os.path.join(DESK, ZIP_NAME)
    if os.path.isfile(zp) and os.path.isfile(zp + ".sha256"):
        zsha = sha_file(zp)
        sidecar = open(zp + ".sha256", encoding="utf-8").read().strip()
        with zipfile.ZipFile(zp) as zf:
            names = zf.namelist()
            testzip = zf.testzip()
            dup = len(names) - len(set(names))
            bad = []
            for i in zf.infolist():
                data = zf.read(i)
                rel = i.filename[len("DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01/"):]
                local = os.path.join(ROOT, rel.replace("/", os.sep))
                if not os.path.isfile(local) or hashlib.sha256(data).hexdigest() != sha_file(local) or len(data) != os.path.getsize(local):
                    bad.append(rel)
        add("V-18", zsha in sidecar and testzip is None and dup == 0 and not bad,
            {"zip_bytes": os.path.getsize(zp), "zip_sha256": zsha, "members": len(names),
             "testzip": testzip, "duplicates": dup, "member_mismatches": bad})
    else:
        add("V-18", None, {"status": "ZIP_NOT_YET_BUILT"})

    all_ok = all(c["ok"] is True for c in checks if c["ok"] is not None)
    result = {
        "schema": "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01/verification-summary/v1",
        "task": "DLOS-GLM-VISUAL-LIFE-ENGINE-ROUND03-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01",
        "generated_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "checks": checks,
        "checks_passed": sum(1 for c in checks if c["ok"] is True),
        "checks_total": len(checks),
        "all_ok": all_ok,
        "scope_statement": "本验证仅针对证据整改包本体；E3/E4 NOT_EXECUTED；人工视觉验收 INCOMPLETE；CORRECTION-01-DELIVERY PASS 不代表 Phase 2 整体 PASS。",
    }
    summary_text = json.dumps(result, ensure_ascii=False, indent=1) + "\n"
    if "--out" in sys.argv:
        outp = sys.argv[sys.argv.index("--out") + 1]
        with open(outp, "w", encoding="utf-8", newline="\n") as f:
            f.write(summary_text)
    print(json.dumps({"all_ok": all_ok, "checks_passed": result["checks_passed"], "checks_total": result["checks_total"],
                      "failed": [c["code"] for c in checks if c["ok"] is False]}, ensure_ascii=False, indent=1))
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
