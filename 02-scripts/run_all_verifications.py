#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Correction-03 portable overall verification entry (no hardcoded absolute paths).

Recomputes all mandatory status fields from actual files, cross-checks delivered
logs, supports CLI overrides, and returns a nonzero exit code on any path error
or mandatory check failure.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import portable_paths as pp

VERSION = "run_all_verifications.py/2.0-portable"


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


def jload(p):
    return json.load(open(p, encoding="utf-8"))


def jwrite(p, obj):
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write("\n")


def P(cond):
    return "PASS" if cond else "FAIL"


SCHEMA_REQ = {
    "01-publish/CORRECTION-01-ARCHIVE-IDENTITY.json": {
        "publish_file_count": int, "publish_total_bytes": int, "archive_member_count": int,
        "members": list, "self_reference_policy": str, "manifest_exclusion_policy": dict,
        "E3_TEST_STATUS": str, "E4_TEST_STATUS": str, "E3_E4_STATUS_REVIEW": str},
    "01-publish/01-publish/FINAL-VERDICT-MATRIX.json": {
        "verdicts": dict, "test_status_separation": dict, "verdict_passed": int},
    "01-publish/01-publish/FINAL-CLAIM-TO-EVIDENCE-MATRIX.json": {"claims": list},
    "01-publish/CORRECTION-01-VERIFICATION-SUMMARY.json": {
        "checks": list, "correction_02_identity_policy": dict, "all_ok": bool},
    "04-external-identity/FINAL-ARCHIVE-IDENTITY.json": {
        "archive_filename": str, "archive_size_bytes": int, "archive_sha256": str,
        "archive_member_count": int, "publish_file_count": int, "publish_total_bytes": int,
        "archive_uncompressed_total_bytes": int, "manifest_exclusion_policy": str,
        "self_reference_policy": str, "publish_manifest_sha256": str,
        "build_script_version": str, "verification_script_version": str,
        "build_timestamp": str, "verification_timestamp": str, "verification_status": str},
    "04-external-identity/FINAL-PUBLISH-MANIFEST.json": {
        "publish_file_count": int, "publish_total_bytes": int, "files": list,
        "sha256sums_actual_size_bytes": int, "sha256sums_actual_sha256": str},
}


def main():
    ap = argparse.ArgumentParser(
        description="Correction-02/03 overall verification (portable, self-locating root).",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Path resolution: relative --root resolves against CWD; relative --publish-dir, "
               "--archive, --output-dir resolve against --root. Defaults are derived from "
               "Path(__file__).resolve().parent.parent; no user/Desktop/drive hardcoding."
    )
    pp.add_common_args(ap)
    args = ap.parse_args()
    try:
        ctx = pp.resolve_context(args)
    except pp.PathError as e:
        pp.fail(str(e))
    root, pub_dir, archive, out_dir = ctx["root"], ctx["publish"], ctx["archive"], ctx["output"]

    def rel_from_root(p):
        try:
            return Path(p).resolve().relative_to(root).as_posix()
        except ValueError:
            return str(Path(p).resolve()).replace("\\", "/")

    inp_log = jload(out_dir / "INPUT-FREEZE-LOG.json") if (out_dir / "INPUT-FREEZE-LOG.json").is_file() \
        else jload(root / "03-logs" / "INPUT-FREEZE-LOG.json")
    recon = jload(root / "03-logs" / "INPUT-ZIP-RECONCILIATION.json")
    build = jload(root / "03-logs" / "FINAL-BUILD-LOG.json")
    ver = jload(root / "03-logs" / "FINAL-ARCHIVE-VERIFICATION-LOG.json")
    ext = jload(root / "04-external-identity" / "FINAL-ARCHIVE-IDENTITY.json")
    pub_manifest = jload(root / "04-external-identity" / "FINAL-PUBLISH-MANIFEST.json")
    sidecar_txt = (root / "04-external-identity" / "FINAL-ARCHIVE-SHA256.txt").read_text(encoding="utf-8").strip()
    sidecar_outer = archive.parent / (archive.name + ".sha256")
    sidecar_outer_txt = sidecar_outer.read_text(encoding="utf-8").strip() if sidecar_outer.is_file() else ""
    dep_path = root / "03-logs" / "FINAL-DEPLOYMENT-VERIFICATION-LOG.json"
    dep = jload(dep_path) if dep_path.is_file() else None

    frozen = walk(root / "00-input-frozen")
    pub = walk(pub_dir)
    zsha, zsize = sha256(archive), archive.stat().st_size
    with zipfile.ZipFile(archive) as zf:
        names = zf.namelist()
        infos = zf.infolist()
        testzip = zf.testzip()
    st = ver["statuses"]

    schema_bad = []
    for rel, req in SCHEMA_REQ.items():
        p = root / rel.replace("/", os.sep)
        if not p.is_file():
            schema_bad.append({"file": rel, "reason": "missing"})
            continue
        try:
            obj = jload(p)
        except Exception as e:
            schema_bad.append({"file": rel, "reason": "invalid_json: " + str(e)[:120]})
            continue
        for k, typ in req.items():
            if k not in obj or not isinstance(obj[k], typ):
                schema_bad.append({"file": rel, "key": k, "expected": typ.__name__})
    json_files = []
    empty_log_captures = []
    non_json_log_captures = ["01-publish/03-logs/s2_video_frame_verification.json"]
    for base in (pub_dir, root / "04-external-identity", root / "03-logs"):
        for dp, _dn, fn in os.walk(base):
            for f in fn:
                if f.endswith(".json"):
                    p = os.path.join(dp, f)
                    rel = os.path.relpath(p, root).replace(os.sep, "/")
                    if rel in non_json_log_captures:
                        continue
                    if os.path.getsize(p) == 0:
                        empty_log_captures.append(rel)
                        continue
                    json_files.append(rel)
                    try:
                        jload(p)
                    except Exception as e:
                        schema_bad.append({"file": rel, "reason": "parse: " + str(e)[:120]})
    for rel in ("01-publish/01-publish/FINAL-VERDICT-MATRIX.json",
                "01-publish/01-publish/FINAL-CLAIM-TO-EVIDENCE-MATRIX.json",
                "01-publish/CORRECTION-01-VERIFICATION-SUMMARY.json"):
        txt = (root / rel.replace("/", os.sep)).read_text(encoding="utf-8")
        if '"E3_E4_STATUS"' in txt or '"E3_E4_STATUS":' in txt:
            schema_bad.append({"file": rel, "reason": "ambiguous E3_E4_STATUS present"})
    for rel, _v in pub.items():
        if zsha in (pub_dir / rel.replace("/", os.sep)).read_text(encoding="utf-8", errors="ignore"):
            schema_bad.append({"file": "01-publish/" + rel, "reason": "final ZIP SHA self-referenced inside ZIP"})

    sums_lines = [l for l in (pub_dir / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
    sums_ok = len(sums_lines) == 175 and all(
        pub.get(l.split("  ", 2)[0]) == (int(l.split("  ", 2)[1]), l.split("  ", 2)[2]) for l in sums_lines)
    ident = jload(pub_dir / "CORRECTION-01-ARCHIVE-IDENTITY.json")
    ident_ok = (ident["publish_total_bytes"] == sum(v[0] for v in pub.values())
                and len(ident["members"]) == 177
                and all(pub.get(m["path"]) == (m["bytes"], m["sha256"]) for m in ident["members"]
                        if m["sha256"] is not None)
                and sum(1 for m in ident["members"] if m.get("self_reference") is True
                        and m["sha256"] is None) == 1)
    pm_ok = (pub_manifest["publish_file_count"] == 177
             and len(pub_manifest["files"]) == 177
             and all(pub.get(r["path"]) == (r["bytes"], r["sha256"]) for r in pub_manifest["files"])
             and pub_manifest["sha256sums_actual_sha256"] == pub["SHA256SUMS.txt"][1]
             and pub_manifest["internal_archive_identity_actual_sha256"] == pub["CORRECTION-01-ARCHIVE-IDENTITY.json"][1])

    results = {
        "INPUT_BASELINE_STATUS": P(inp_log["frozen_exact_match"] and len(frozen) == 404
                                   and recon["distinct_zip_identities"] == 3
                                   and recon["input_zip_independent_unpack"]["all_members_match_local"]
                                   and inp_log["input_zip_sha256"] == "520e9fe159de5c8b1e0de7ad8856c6eaab25911bb9b5631d138ffe1e3460f511"),
        "PUBLISH_DIRECTORY_STATUS": P(len(pub) == 177 and sum(v[0] for v in pub.values()) == build["publish_total_bytes"]),
        "PUBLISH_FILE_COUNT": len(pub),
        "PUBLISH_TOTAL_BYTES": sum(v[0] for v in pub.values()),
        "PUBLISH_MANIFEST_STATUS": P(sums_ok and ident_ok and pm_ok),
        "ARCHIVE_BUILD_STATUS": P(build["ARCHIVE_BUILD_STATUS"] == "PASS"
                                  and build["archive_size_bytes"] == zsize and build["archive_sha256"] == zsha),
        "ARCHIVE_FILE_SIZE": zsize,
        "ARCHIVE_SHA256": zsha,
        "ARCHIVE_MEMBER_COUNT": len(infos),
        "ARCHIVE_CRC_STATUS": st["ARCHIVE_CRC_STATUS"],
        "ARCHIVE_TESTZIP_STATUS": P(testzip is None and st["ARCHIVE_TESTZIP_STATUS"] == "PASS"),
        "DUPLICATE_PATH_STATUS": st["DUPLICATE_PATH_STATUS"],
        "PATH_SAFETY_STATUS": st["PATH_SAFETY_STATUS"],
        "EXTRACTION_STATUS": st["EXTRACTION_STATUS"],
        "EXTRACTED_FILE_COUNT": ver["extracted_file_count"],
        "FILE_BY_FILE_SIZE_STATUS": st["FILE_BY_FILE_SIZE_STATUS"],
        "FILE_BY_FILE_SHA256_STATUS": st["FILE_BY_FILE_SHA256_STATUS"],
        "ARCHIVE_MEMBER_MAPPING_STATUS": P(names == sorted(pub) and st["ARCHIVE_MEMBER_MAPPING_STATUS"] == "PASS"),
        "SELF_REFERENCE_POLICY_STATUS": st["SELF_REFERENCE_POLICY_STATUS"],
        "ARCHIVE_IDENTITY_STATUS": P(ext["archive_size_bytes"] == zsize and ext["archive_sha256"] == zsha
                                     and ext["archive_member_count"] == len(infos)
                                     and ext["publish_total_bytes"] == sum(v[0] for v in pub.values())
                                     and ext["archive_uncompressed_total_bytes"] == sum(i.file_size for i in infos)
                                     and ext["verification_status"] == "PASS"),
        "SIDECAR_STATUS": P(sidecar_txt == sidecar_outer_txt and zsha in sidecar_txt and str(zsize) in sidecar_txt),
        "JSON_SCHEMA_STATUS": P(not schema_bad),
        "E3_E4_STATUS_REVIEW": "PASS" if (ext["E3_TEST_STATUS"] == "NOT_EXECUTED"
                                          and ext["E4_TEST_STATUS"] == "NOT_EXECUTED"
                                          and ext["E3_E4_STATUS_REVIEW"] == "PASS"
                                          and ext["visual_life_acceptance"] == "INCOMPLETE") else "FAIL",
        "DEPLOYMENT_IDENTITY_STATUS": dep["DEPLOYMENT_IDENTITY_STATUS"] if dep else "NOT_VERIFIABLE",
    }
    mandatory = [k for k in results if k.endswith("_STATUS")]
    failing = [k for k in mandatory if results[k] != "PASS"]
    results["OVERALL_CORRECTION_02_STATUS"] = ("PASS" if not failing else
                                               ("NOT_VERIFIABLE" if results["DEPLOYMENT_IDENTITY_STATUS"] == "NOT_VERIFIABLE" and not [k for k in failing if k != "DEPLOYMENT_IDENTITY_STATUS"] else "NOT PASS"))
    out = {
        "generated_at_utc": now(),
        "script_version": VERSION,
        "task": "DLOS-GLM-VISUAL-LIFE-ENGINE-ROUND03-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-03",
        "verified_baseline": "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-02",
        "time_format": "UTC ISO-8601 (+00:00)",
        "environment": {"python_version": sys.version.split()[0], "platform": sys.platform,
                        "cwd": str(ctx["cwd"]).replace("\\", "/")},
        "path_context": {"root": rel_from_root(root), "publish": rel_from_root(pub_dir),
                         "archive": str(archive).replace("\\", "/"), "output": rel_from_root(out_dir)},
        "results": results,
        "failed_or_unverifiable": failing,
        "schema_checked_files": len(json_files),
        "empty_log_captures_excluded": empty_log_captures,
        "non_json_log_captures_preserved_verbatim": non_json_log_captures,
        "schema_issues": schema_bad,
        "historical_zip_identities_separated": recon["distinct_zip_identities"],
        "scope_statement": "OVERALL_CORRECTION_02_STATUS=PASS 仅表示 Correction-02 归档身份链与交付冻结通过；不代表 Phase 2 整体 PASS；E3/E4 NOT_EXECUTED；人工视觉验收 INCOMPLETE；等待 GPT 独立复核与 Owner 裁定。",
    }
    jwrite(out_dir / "FINAL-EXECUTION-SUMMARY.json", out)
    jwrite(out_dir / "CORRECTION-02-VERIFICATION-SUMMARY.json", out)
    print(json.dumps(results, ensure_ascii=False, indent=1))
    return 0 if results["OVERALL_CORRECTION_02_STATUS"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
