#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Correction-04 p6: clean-copy portability, CLI, CWD, and negative tests executed from the final ZIP."""
import datetime as dt
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

VERSION = "c4_p6_repro_tests.py/1.0"
ROOT = Path(__file__).resolve().parent.parent
DESK = ROOT.parent
ZIP_PATH = DESK / "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-04.zip"
LOGS = ROOT / "03-logs"
REPRO = ROOT / "06-repro-tests"


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def jwrite(p, obj):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write("\n")


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def run(cmd, cwd, env=None):
    p = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, encoding="utf-8",
                       errors="replace", env=env)
    return {"command": cmd, "cwd": str(cwd), "exit_code": p.returncode,
            "stdout": p.stdout[-6000:], "stderr": p.stderr[-2000:]}


def main():
    assert ZIP_PATH.is_file(), "final ZIP not found"
    LOGS.mkdir(parents=True, exist_ok=True)
    REPRO.mkdir(parents=True, exist_ok=True)
    clean = Path(tempfile.mkdtemp(prefix="c4-clean-copy-"))
    manifest = LOGS / "c4-p6-test-manifest.json"
    try:
        with zipfile.ZipFile(ZIP_PATH) as zf:
            zf.extractall(clean)
        entry = str(clean / "02-scripts" / "run_all_verifications.py")
        cli = str(clean / "07-correction-04" / "scripts" / "c4_p4_verify_archive_cli.py")
        pub = clean / "01-publish"
        arch = clean / "FINAL-ARCHIVE.zip"
        # Build a matching manifest for the extracted copy's publish set.
        files = []
        for dp, dn, fn in os.walk(pub):
            for f in fn:
                p = Path(dp) / f
                files.append({"path": p.relative_to(pub).as_posix(),
                              "bytes": p.stat().st_size, "sha256": sha_file(p)})
        jwrite(manifest, {"files": sorted(files, key=lambda x: x["path"])})
        env = os.environ.copy()
        env["PYTHONUTF8"] = "1"

        records = []
        def add(test, rec, expect_zero=True):
            rec["test"] = test
            rec["expected_exit_zero"] = expect_zero
            rec["passed"] = ((rec["exit_code"] == 0) if expect_zero else (rec["exit_code"] != 0))
            records.append(rec)

        # Positive portability tests.
        add("P1-DEFAULT-NO-ARGS-OUTSIDE-ROOT", run([sys.executable, "-X", "utf8", "-B", "-I", entry], tempfile.gettempdir(), env))
        add("P2-EXPLICIT-ROOT", run([sys.executable, "-X", "utf8", "-B", "-I", entry, "--root", str(clean)], tempfile.gettempdir(), env))
        add("P3-EXPLICIT-PUBLISH-DIR", run([sys.executable, "-X", "utf8", "-B", "-I", entry, "--root", str(clean),
                                             "--publish-dir", str(pub), "--archive", str(arch),
                                             "--output-dir", str(clean / "03-logs" / "p3")], clean, env))
        add("P4-EXPLICIT-ARCHIVE", run([sys.executable, "-X", "utf8", "-B", "-I", entry, "--archive", str(arch)], clean, env))
        add("P5-EXPLICIT-OUTPUT-DIR", run([sys.executable, "-X", "utf8", "-B", "-I", entry,
                                            "--output-dir", str(clean / "03-logs" / "p5")], clean, env))
        add("P6-CWD-PROJECT-ROOT", run([sys.executable, "-X", "utf8", "-B", "-I", entry], clean, env))
        add("P7-CWD-EXTERNAL-TEMP", run([sys.executable, "-X", "utf8", "-B", "-I", entry], tempfile.gettempdir(), env))
        add("P8-CWD-DESKTOP", run([sys.executable, "-X", "utf8", "-B", "-I", entry], DESK, env))
        add("P9-C4-CLI-PUBLISH-MANIFEST", run([sys.executable, "-X", "utf8", "-B", "-I", cli,
                                                "--root", str(clean), "--publish-dir", "01-publish",
                                                "--manifest", str(manifest)], tempfile.gettempdir(), env))
        add("P10-C4-CLI-ARCHIVE+EXTRACT", run([sys.executable, "-X", "utf8", "-B", "-I", cli,
                                                "--root", str(clean), "--archive", "FINAL-ARCHIVE.zip",
                                                "--manifest", str(manifest),
                                                "--extract-dir", str(clean / "06-repro-tests" / "independent-extract")],
                                               tempfile.gettempdir(), env))

        # Negative tests.
        mf = json.load(open(manifest, encoding="utf-8"))
        base_files = mf["files"]
        add("N1-INVALID-ROOT", run([sys.executable, "-X", "utf8", "-B", "-I", entry,
                                     "--root", str(clean / "DOES-NOT-EXIST")], tempfile.gettempdir(), env), False)
        add("N2-MISSING-PUBLISH", run([sys.executable, "-X", "utf8", "-B", "-I", entry,
                                        "--publish-dir", str(clean / "NO-PUBLISH")], tempfile.gettempdir(), env), False)
        add("N3-MISSING-ZIP", run([sys.executable, "-X", "utf8", "-B", "-I", entry,
                                    "--archive", str(clean / "NO-ARCHIVE.zip")], tempfile.gettempdir(), env), False)
        badzip = clean / "06-repro-tests" / "INVALID.zip"
        badzip.write_bytes(b"not a zip file")
        add("N4-INVALID-ZIP", run([sys.executable, "-X", "utf8", "-B", "-I", entry,
                                    "--archive", str(badzip)], tempfile.gettempdir(), env), False)
        ro = clean / "06-repro-tests" / "OUTPUT-BLOCKED-BY-FILE"
        ro.parent.mkdir(parents=True, exist_ok=True)
        ro.write_bytes(b"blocker")
        add("N5-UNWRITABLE-OUTPUT", run([sys.executable, "-X", "utf8", "-B", "-I", entry,
                                          "--output-dir", str(ro)], tempfile.gettempdir(), env), False)
        add("N6-INPUT-OUTPUT-OVERLAP", run([sys.executable, "-X", "utf8", "-B", "-I", entry,
                                             "--publish-dir", str(pub), "--output-dir", str(pub / "nested")],
                                            tempfile.gettempdir(), env), False)
        add("N7-UNSAFE-ARCHIVE-PATH", run([sys.executable, "-X", "utf8", "-B", "-I", cli,
                                            "--negative-selftest", "unsafe"], tempfile.gettempdir(), env), False)
        add("N8-DUPLICATE-MEMBER", run([sys.executable, "-X", "utf8", "-B", "-I", cli,
                                         "--negative-selftest", "duplicate"], tempfile.gettempdir(), env), False)
        miss = dict(mf)
        miss["files"] = base_files[:-1]
        mp_miss = clean / "06-repro-tests" / "MANIFEST-MISSING.json"
        jwrite(mp_miss, miss)
        add("N9-MANIFEST-MISSING-FILE", run([sys.executable, "-X", "utf8", "-B", "-I", cli,
                                              "--root", str(clean), "--publish-dir", "01-publish",
                                              "--manifest", str(mp_miss)], tempfile.gettempdir(), env), False)
        extra = dict(mf)
        extra["files"] = base_files + [{"path": "GHOST.txt", "bytes": 1, "sha256": "0" * 64}]
        mp_extra = clean / "06-repro-tests" / "MANIFEST-EXTRA.json"
        jwrite(mp_extra, extra)
        add("N10-MANIFEST-EXTRA-FILE", run([sys.executable, "-X", "utf8", "-B", "-I", cli,
                                             "--root", str(clean), "--publish-dir", "01-publish",
                                             "--manifest", str(mp_extra)], tempfile.gettempdir(), env), False)
        tampered = dict(mf)
        bad = dict(tampered["files"][0])
        bad["sha256"] = "0" * 64
        tampered["files"] = [bad] + tampered["files"][1:]
        mp_bad = clean / "06-repro-tests" / "MANIFEST-BAD-SHA.json"
        jwrite(mp_bad, tampered)
        add("N11-SHA-MISMATCH", run([sys.executable, "-X", "utf8", "-B", "-I", cli,
                                      "--root", str(clean), "--publish-dir", "01-publish",
                                      "--manifest", str(mp_bad)], tempfile.gettempdir(), env), False)

        # Compare C4 extracted-run results with C3 reviewed results (25 keys).
        c3_target = json.load(open(DESK / "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-03"
                                   / "03-logs" / "FINAL-EXECUTION-SUMMARY.json", encoding="utf-8"))
        c3_keys = dict(c3_target["results"])
        c4_out = {}
        for r in records:
            if r["test"] == "P1-DEFAULT-NO-ARGS-OUTSIDE-ROOT" and r["exit_code"] == 0:
                for line in r["stdout"].splitlines():
                    try:
                        obj = json.loads(line)
                        if isinstance(obj, dict):
                            c4_out.update(obj)
                    except Exception:
                        pass
                if not c4_out:
                    txt = r["stdout"]
                    st = txt.find("{")
                    en = txt.rfind("}")
                    if st >= 0 and en > st:
                        c4_out = json.loads(txt[st:en + 1])
        diffs = []
        for k, v in c3_keys.items():
            if c4_out.get(k) != v:
                diffs.append({"key": k, "c3": v, "c4": c4_out.get(k)})
        comparison = {
            "generated_at_utc": now(), "script_version": VERSION,
            "c3_reference": "03-logs/FINAL-EXECUTION-SUMMARY.json (Correction-02/03 reviewed 25-key results)",
            "compared_keys": len(c3_keys), "differences": diffs,
            "OLD_NEW_RESULT_STATUS": "PASS" if not diffs and c3_keys else "FAIL",
            "key_highlights": {k: c4_out.get(k) for k in ("PUBLISH_FILE_COUNT", "PUBLISH_TOTAL_BYTES",
                                                          "ARCHIVE_FILE_SIZE", "ARCHIVE_SHA256",
                                                          "OVERALL_CORRECTION_02_STATUS", "DEPLOYMENT_IDENTITY_STATUS")},
        }
        jwrite(REPRO / "result-comparison" / "OLD-NEW-COMPARISON.json", comparison)
        summary = {
            "generated_at_utc": now(), "script_version": VERSION,
            "clean_extract_dir": str(clean), "final_zip_sha256": sha_file(ZIP_PATH),
            "tests_run": len(records), "tests_passed": sum(1 for r in records if r["passed"]),
            "ALL_TESTS_PASSED": all(r["passed"] for r in records),
            "OLD_NEW_RESULT_STATUS": comparison["OLD_NEW_RESULT_STATUS"],
            "test_records": [{k: v for k, v in r.items() if k != "stdout"} for r in records],
        }
        jwrite(REPRO / "REPRO-TEST-SUMMARY.json", summary)
        jwrite(LOGS / "independent-reproduction.log", summary)
        print(json.dumps({k: summary[k] for k in ("tests_run", "tests_passed", "ALL_TESTS_PASSED",
                                                  "OLD_NEW_RESULT_STATUS", "final_zip_sha256")},
                         ensure_ascii=False, indent=1))
        return 0 if summary["ALL_TESTS_PASSED"] and comparison["OLD_NEW_RESULT_STATUS"] == "PASS" else 1
    finally:
        shutil.rmtree(clean, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
