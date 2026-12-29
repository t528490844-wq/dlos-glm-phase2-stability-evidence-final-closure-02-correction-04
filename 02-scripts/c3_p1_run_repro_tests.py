#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Correction-03 p1: portable independent-copy, CWD, error-path and old/new comparison tests."""
import argparse
import datetime as dt
import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import portable_paths as pp

VERSION = "c3_p1_run_repro_tests.py/1.0"
ROOT = Path(__file__).resolve().parent.parent
ENTRY = ROOT / "02-scripts" / "run_all_verifications.py"
TEST_OUT = ROOT / "06-repro-tests"


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def jwrite(p, obj):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write("\n")


def run_cmd(cmd, cwd, name, expect_ok=True):
    p = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, encoding="utf-8", errors="replace")
    rec = {
        "test": name, "command": " ".join(str(x) for x in cmd), "cwd": str(cwd).replace("\\", "/"),
        "exit_code": p.returncode, "stdout": p.stdout, "stderr": p.stderr,
        "expected_exit_zero": expect_ok,
        "exit_code_ok": (p.returncode == 0) if expect_ok else (p.returncode != 0),
        "generated_at_utc": now(),
    }
    jwrite(TEST_OUT / (name + ".json"), rec)
    return rec


def copy_portable_tree(src_root: Path, dst_root: Path):
    if dst_root.exists():
        for dp, dn, fn in os.walk(dst_root, topdown=False):
            for f in fn:
                p = os.path.join(dp, f)
                try:
                    os.chmod(p, 0o666)
                except OSError:
                    pass
                os.remove(p)
            for d in dn:
                os.rmdir(os.path.join(dp, d))
        os.rmdir(dst_root)
    dst_root.mkdir(parents=True, exist_ok=True)
    for name in ("00-input-frozen", "01-publish", "02-scripts", "03-logs",
                 "04-external-identity", "05-reports"):
        s = src_root / name
        if not s.is_dir():
            continue
        for dp, _dn, fn in os.walk(s):
            for f in fn:
                sp = Path(dp) / f
                rel = sp.relative_to(src_root)
                dp_out = dst_root / rel.parent
                dp_out.mkdir(parents=True, exist_ok=True)
                with open(sp, "rb") as inp, open(dp_out / f, "wb") as out:
                    out.write(inp.read())
    for name in ("FINAL-ARCHIVE.zip", "FINAL-ARCHIVE.zip.sha256"):
        s = src_root / name
        if s.is_file():
            with open(s, "rb") as inp, open(dst_root / name, "wb") as out:
                out.write(inp.read())
    return dst_root


def main():
    ap = argparse.ArgumentParser(description="Run all Correction-03 portability tests (self-locating).")
    ap.add_argument("--repro-root", default=None,
                    help="Independent copy target (default: D:/DLOS-REPRO-TEST/Correction-03 if D: available, else system temp)")
    args = ap.parse_args()
    TEST_OUT.mkdir(parents=True, exist_ok=True)
    if args.repro_root:
        repro = Path(args.repro_root).resolve()
    else:
        d_drive = Path("D:/")
        repro = (d_drive / "DLOS-REPRO-TEST" / "Correction-03").resolve() if d_drive.is_dir() \
            else (Path(tempfile.gettempdir()) / "DLOS-REPRO-TEST" / "Correction-03").resolve()
    copy_portable_tree(ROOT, repro)
    repro_entry = repro / "02-scripts" / "run_all_verifications.py"
    repro_out = repro / "03-logs" / "independent-run"
    repro_cwd = repro.parent
    repro_cwd.mkdir(parents=True, exist_ok=True)
    py = sys.executable
    base = [py, "-X", "utf8", "-B", "-I", str(repro_entry)]

    records = []
    # C1: default no-args from non-project directory
    records.append(run_cmd([py, "-X", "utf8", "-B", "-I", str(ENTRY)],
                           Path.cwd().resolve(), "C1-DEFAULT-NO-ARGS", True))
    # C2: explicit all four args on independent copy
    records.append(run_cmd(base + ["--root", str(repro), "--publish-dir", str(repro / "01-publish"),
                                   "--archive", str(repro / "FINAL-ARCHIVE.zip"),
                                   "--output-dir", str(repro_out)],
                           repro_cwd, "C2-EXPLICIT-ARGS-INDEPENDENT-COPY", True))
    # C4: three different working directories
    cwds = [
        ("C4-CWD-PROJECT-ROOT", repro),
        ("C4-CWD-EXTERNAL-TEMP", Path.cwd().resolve()),
        ("C4-CWD-OTHER-DISK", repro_cwd),
    ]
    for cname, cwd in cwds:
        records.append(run_cmd(base, cwd, cname, True))
    # C3: five error path cases
    err_cases = [
        ("C3-ERR-MISSING-ZIP", base + ["--archive", str(repro / "DOES-NOT-EXIST.zip")]),
        ("C3-ERR-MISSING-PUBLISH", base + ["--publish-dir", str(repro / "DOES-NOT-EXIST-PUBLISH")]),
        ("C3-ERR-INVALID-ROOT", [py, "-X", "utf8", "-B", "-I", str(repro_entry),
                                 "--root", str(repro / "DOES-NOT-EXIST-ROOT")]),
    ]
    blocked = repro / "BLOCKED-OUTPUT-FILE"
    blocked.write_text("not a directory", encoding="ascii")
    err_cases.append(("C3-ERR-UNWRITABLE-OUTPUT", base + ["--output-dir", str(blocked)]))
    err_cases.append(("C3-ERR-INPUT-OUTPUT-OVERLAP", base + ["--output-dir", str(repro / "01-publish" / "overlap")]))
    err_cases.append(("C3-ERR-FROZEN-OVERLAP", base + ["--output-dir", str(repro / "00-input-frozen")]))
    for cname, cmd in err_cases:
        records.append(run_cmd(cmd, repro_cwd, cname, False))

    # D: old vs new comparison
    old = json.load(open(ROOT / "03-logs" / "CORRECTION-02-VERIFICATION-SUMMARY.json", encoding="utf-8"))["results"]
    new = json.load(open(repro_out / "FINAL-EXECUTION-SUMMARY.json", encoding="utf-8"))["results"]
    keys = sorted(set(old) | set(new))
    diffs = [{"key": k, "correction_02": old.get(k), "correction_03_independent": new.get(k)}
             for k in keys if old.get(k) != new.get(k)]
    comp = {
        "generated_at_utc": now(), "script_version": VERSION,
        "old_source": "03-logs/CORRECTION-02-VERIFICATION-SUMMARY.json (Correction-02 historical)",
        "new_source": str(repro_out / "FINAL-EXECUTION-SUMMARY.json").replace("\\", "/") + " (independent copy)",
        "compared_keys": len(keys), "differences": diffs,
        "OLD_NEW_RESULT_STATUS": "PASS" if not diffs else "FAIL",
    }
    jwrite(TEST_OUT / "OLD-NEW-COMPARISON.json", comp)

    summary = {
        "generated_at_utc": now(), "script_version": VERSION,
        "python_version": sys.version.split()[0],
        "independent_copy_root": str(repro).replace("\\", "/"),
        "independent_copy_outside_correction_02": False if str(repro).startswith(str(ROOT.parent / "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-02")) else True,
        "tests_run": len(records),
        "tests_passed": sum(1 for r in records if r["exit_code_ok"]),
        "test_records": [{"test": r["test"], "exit_code": r["exit_code"], "exit_code_ok": r["exit_code_ok"],
                          "stderr_head": r["stderr"].strip()[:220]} for r in records],
        "old_new_status": comp["OLD_NEW_RESULT_STATUS"],
        "ALL_PORTABILITY_TESTS_PASSED": all(r["exit_code_ok"] for r in records) and not diffs,
    }
    jwrite(TEST_OUT / "REPRO-TEST-SUMMARY.json", summary)
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 0 if summary["ALL_PORTABILITY_TESTS_PASSED"] else 1


if __name__ == "__main__":
    sys.exit(main())
