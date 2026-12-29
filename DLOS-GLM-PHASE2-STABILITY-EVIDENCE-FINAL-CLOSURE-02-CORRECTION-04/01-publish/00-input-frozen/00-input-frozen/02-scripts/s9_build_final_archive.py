# -*- coding: utf-8 -*-
"""Correction-01 Step 9: write archive identity report, refresh root reports,
build the final frozen Correction-01 ZIP + external .sha256 sidecar, and verify
every member against the actual package-root files.

Whole-file ZIP SHA-256 is deliberately placed in the external sidecar only, so
the ZIP and its internal identity report never contain a circular self-hash.
"""
import datetime
import hashlib
import json
import os
import subprocess
import sys
import zipfile

DESK = r"C:/Users/SHAONVDEMENG/Desktop"
ROOT = os.path.join(DESK, "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01")
ZIP_NAME = "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01.zip"
PREFIX = "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01/"
ZP = os.path.join(DESK, ZIP_NAME)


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


def write_json(fn, obj):
    with open(os.path.join(ROOT, fn), "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write("\n")


def write_text(fn, text):
    with open(os.path.join(ROOT, fn), "w", encoding="utf-8", newline="\n") as f:
        f.write(text.rstrip("\n") + "\n")


def main():
    inp = json.load(open(os.path.join(ROOT, "INPUT-IDENTITY.json"), encoding="utf-8"))
    TS = inp["generated_at_utc"]
    ver = json.load(open(os.path.join(ROOT, "CORRECTION-01-VERIFICATION-SUMMARY.json"), encoding="utf-8"))
    if "--pass1" not in sys.argv:
        assert ver["checks_passed"] == ver["checks_total"] == 18 and ver["all_ok"] is True, "verification summary not final"

    # --- step 1: independent archive identity report (inside ZIP, no own ZIP SHA) ---
    rows = walk(ROOT)
    member_rows = [{"path": PREFIX + p, "bytes": sz, "sha256": h} for p, (sz, h) in rows.items()]
    identity = {
        "schema": "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01/archive-identity/v1",
        "task": "DLOS-GLM-VISUAL-LIFE-ENGINE-ROUND03-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01",
        "generated_at_utc": TS,
        "archive_name": ZIP_NAME,
        "archive_prefix": PREFIX,
        "member_count": len(member_rows),
        "root_file_count": len(rows),
        "root_total_bytes": sum(sz for sz, h in rows.values()),
        "whole_file_sha256": None,
        "whole_file_sha256_source": ZIP_NAME + ".sha256 (external sidecar; avoids circular self-hash)",
        "self_reference_policy": "ZIP whole-file SHA-256 cannot be stored inside the ZIP itself; it is published in the external .sha256 sidecar beside the archive.",
        "compression": "ZIP_DEFLATED (level 6), deterministic sorted member order",
        "verification_summary": {"checks_passed": ver["checks_passed"], "checks_total": ver["checks_total"], "all_ok": ver["all_ok"]},
        "members": member_rows,
    }
    write_json("CORRECTION-01-ARCHIVE-IDENTITY.json", identity)
    write_text("CORRECTION-01-ARCHIVE-IDENTITY.md", """# CORRECTION-01 ARCHIVE IDENTITY

- 归档：`%s`
- 包内前缀：`%s`
- 成员数：`%d`（与包根目录实际文件数一致）
- 包根目录内容字节总计：`%d`
- 包根清单：`SHA256SUMS.txt`（逐文件 SHA-256，不含自身）
- 权威 ZIP whole-file SHA-256：不在包内自引用，见归档同级 `%s.sha256`
- 压缩：`ZIP_DEFLATED` (level 6)，按相对路径排序写入
- 验证摘要：`%d/%d PASS`（`CORRECTION-01-VERIFICATION-SUMMARY.json`）

> 本归档身份报告记录逐成员字节与 SHA-256；整包 SHA-256 由外部 sidecar 独立提供，避免循环哈希。
""" % (ZIP_NAME, PREFIX, len(member_rows), identity["root_total_bytes"], ZIP_NAME,
       ver["checks_passed"], ver["checks_total"]))

    # --- step 2: refresh root reports + package-level SHA256SUMS.txt ---
    proc = subprocess.run([sys.executable, "-X", "utf8", "-B", "-I",
                           os.path.join(ROOT, "02-scripts", "s8_write_root_reports.py")],
                          capture_output=True, text=True, encoding="utf-8")
    assert proc.returncode == 0, proc.stderr
    # s8 logs are kept OUTSIDE ROOT so no file inside ROOT changes after s8
    # computes SHA256SUMS.txt (prevents stdout-redirection hash drift).
    with open(os.path.join(DESK, "CORRECTION-01-S8-STDOUT.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(proc.stdout)
    with open(os.path.join(DESK, "CORRECTION-01-S8-STDERR.log"), "w", encoding="utf-8", newline="\n") as f:
        f.write(proc.stderr)

    # --- step 3: build final ZIP ---
    rows = walk(ROOT)
    with zipfile.ZipFile(ZP, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for p in sorted(rows):
            zf.write(os.path.join(ROOT, p.replace("/", os.sep)), PREFIX + p)
    zsha = sha_file(ZP)
    zsize = os.path.getsize(ZP)
    sidecar = "%s  %d  %s\n" % (zsha, zsize, ZIP_NAME)
    with open(ZP + ".sha256", "w", encoding="utf-8", newline="\n") as f:
        f.write(sidecar)

    # --- step 4: read-back verification ---
    with zipfile.ZipFile(ZP) as zf:
        names = zf.namelist()
        testzip = zf.testzip()
        bad = []
        for info in zf.infolist():
            assert info.filename.startswith(PREFIX), info.filename
            rel = info.filename[len(PREFIX):]
            data = zf.read(info)
            if rel not in rows or len(data) != rows[rel][0] or hashlib.sha256(data).hexdigest() != rows[rel][1]:
                bad.append(rel)
    dup = len(names) - len(set(names))
    result = {
        "zip": ZP.replace("\\", "/"),
        "zip_bytes": zsize,
        "zip_sha256": zsha,
        "sidecar": (ZP + ".sha256").replace("\\", "/"),
        "sidecar_content": sidecar.strip(),
        "members": len(names),
        "root_files": len(rows),
        "root_total_bytes": sum(sz for sz, h in rows.values()),
        "testzip": testzip,
        "duplicate_paths": dup,
        "member_mismatches": bad,
        "root_sums_sha256": sha_file(os.path.join(ROOT, "SHA256SUMS.txt")),
        "all_ok": (testzip is None and dup == 0 and not bad and len(names) == len(rows)
                   and sidecar.strip().split("  ")[0] == zsha),
    }
    # Log is written OUTSIDE the archived ROOT so the ZIP never contains a stale
    # self-referential build log; the authoritative whole-file SHA lives in sidecar.
    write_text(os.path.join(DESK, "CORRECTION-01-S9-BUILD-LOG.json"),
               json.dumps(result, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps(result, ensure_ascii=False, indent=1))
    return 0 if result["all_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
