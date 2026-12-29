#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Correction-04 p2: assemble the single authoritative publish set from frozen C3 inputs + C4 additions."""
import datetime as dt
import hashlib
import json
import shutil
import sys
import zipfile
from pathlib import Path

VERSION = "c4_p2_build_publish.py/1.0"
ROOT = Path(__file__).resolve().parent.parent
DESK = ROOT.parent
FROZEN = ROOT / "00-input-frozen"
PUB = ROOT / "01-publish"
LOGS = ROOT / "03-logs"
C3_DIR = DESK / "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-03"
C3_ZIP = DESK / "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-03.zip"


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def jwrite(p, obj):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write("\n")


def wtext(p, t):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(t)


def copy_verified(src, dst, expect_sha, expect_bytes):
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)
    assert dst.stat().st_size == expect_bytes and sha_file(dst) == expect_sha, (src, dst)


def main():
    local = json.load(open(FROZEN / "local-input-manifest.json", encoding="utf-8"))
    uploaded = json.load(open(FROZEN / "uploaded-zip-manifest.json", encoding="utf-8"))
    diff = json.load(open(LOGS / "input-difference-analysis.log", encoding="utf-8"))
    assert sha_file(C3_ZIP) == uploaded["archive_sha256"]
    if PUB.exists():
        shutil.rmtree(PUB)
    PUB.mkdir(parents=True)
    added = {"c3_uploaded_zip_members": 0, "c3_post_zip_files": 0, "c3_desktop_external": 0, "c4_additions": 0}

    # 1. All 664 C3 uploaded ZIP members, verbatim (byte-for-byte).
    with zipfile.ZipFile(C3_ZIP) as zf:
        for m in uploaded["members"]:
            b = zf.read(m["path"])
            assert len(b) == m["bytes"] and hashlib.sha256(b).hexdigest() == m["sha256"]
            d = PUB / m["path"]
            d.parent.mkdir(parents=True, exist_ok=True)
            d.write_bytes(b)
            added["c3_uploaded_zip_members"] += 1

    # 2. The 4 C3 post-ZIP identity/manifest files, verbatim.
    lmap = {x["path"]: x for x in local["files"]}
    for item in diff["local_only"]:
        src = C3_DIR / item["path"]
        copy_verified(src, PUB / item["path"], item["sha256"], item["bytes"])
        added["c3_post_zip_files"] += 1

    # 3. The 2 C3 desktop external files (missing from uploaded ZIP), verbatim.
    for x in diff["external_desktop_c3_files"]:
        src = Path(x["path"])
        copy_verified(src, PUB / src.name, x["sha256"], x["bytes"])
        added["c3_desktop_external"] += 1

    # 4. C4 input freeze / difference analysis documents.
    for name in ("CORRECTION-04-INPUT-DIFFERENCE-ANALYSIS.md",
                 "CORRECTION-04-INPUT-DIFFERENCE-ANALYSIS.json",
                 "CORRECTION-03-LOCAL-INPUT-MANIFEST.json",
                 "CORRECTION-03-UPLOADED-ZIP-MANIFEST.json"):
        copy_verified(ROOT / name, PUB / name, sha_file(ROOT / name), (ROOT / name).stat().st_size)
        added["c4_additions"] += 1
    for name in ("input-freeze-report.md", "correction-03-input-record.json"):
        copy_verified(FROZEN / name, PUB / ("CORRECTION-04-" + name), sha_file(FROZEN / name), (FROZEN / name).stat().st_size)
        added["c4_additions"] += 1

    # 5. C4 verification tools (self-locating / portable, no hardcoded user paths).
    scripts_dst = PUB / "07-correction-04" / "scripts"
    for p in sorted((ROOT / "02-scripts").glob("*.py")):
        if p.name.startswith("c4_p") and p.name != "c4_p0_freeze_inputs.py":
            copy_verified(p, scripts_dst / p.name, sha_file(p), p.stat().st_size)
            added["c4_additions"] += 1
    # Portable path module reused by C4 scripts.
    c3_pp = PUB / "02-scripts" / "portable_paths.py"
    copy_verified(c3_pp, scripts_dst / "portable_paths.py", sha_file(c3_pp), c3_pp.stat().st_size)
    added["c4_additions"] += 1

    # 6. C4 documentation, identity stub (self-reference declared), and pre-build reports.
    c4_zip_name = "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-04.zip"
    wtext(PUB / "CORRECTION-04-README.md", (
        "# DLOS-GLM Phase2 Stability Evidence FINAL-CLOSURE-02 CORRECTION-04\n\n"
        "本发布集合是 Correction-04 唯一权威交付内容，构成最终外层 ZIP `"
        + c4_zip_name + "` 的全部成员（成员与发布文件 1:1 映射）。\n\n"
        "- 输入冻结与差异调查：`CORRECTION-04-INPUT-FREEZE-REPORT.md`、`CORRECTION-04-INPUT-DIFFERENCE-ANALYSIS.md/.json`\n"
        "- 交付摘要：`CORRECTION-04-DELIVERY-SUMMARY.md`\n"
        "- 报告：`CORRECTION-04-EXECUTIVE-SUMMARY.md`、`CORRECTION-04-FINAL-REPORT.md`、"
        "`CORRECTION-04-REPRODUCIBILITY-REPORT.md`、`CORRECTION-04-ISSUE-AND-RESOLUTION-MATRIX.md`、"
        "`CORRECTION-04-UNRESOLVED-ISSUES.md`、`CORRECTION-04-VERIFICATION-SUMMARY.json`\n"
        "- 依赖与命令行：`CORRECTION-04-DEPENDENCIES.md`、`CORRECTION-04-CLI-USAGE.md`\n"
        "- 外层 ZIP 身份与 sidecar：**仅由 ZIP 外部** `CORRECTION-04-EXTERNAL-ARCHIVE-IDENTITY.json`、"
        "`CORRECTION-04-FINAL-ARCHIVE-SHA256.txt`、`CORRECTION-04-FINAL-ARCHIVE-MEMBER-LIST.txt`、"
        "`CORRECTION-04-FINAL-PUBLISH-MANIFEST.json` 提供，避免自引用伪证明。\n"
        "- 可移植验证入口：`02-scripts/run_all_verifications.py`（Correction-03 已审查脚本逐字节保留）。\n"
        "- Correction-02 原始 ZIP：`FINAL-ARCHIVE.zip`（32,561,638 bytes，SHA "
        "`45c96d6d5ecc23623a60fc105d32b7818cf2ce0eabe2bf5641896718096c4ec1`），未被重新打包。\n\n"
        "本轮通过仅代表最终交付包完整性、归档身份链与复现能力通过，不代表 Phase 2 整体 PASS，"
        "也不授权 P1、生产接入或 Phase 3；等待 GPT 独立复核与 Owner 最终裁定。\n"
    ))
    added["c4_additions"] += 1

    wtext(PUB / "CORRECTION-04-DEPENDENCIES.md", (
        "# 依赖说明\n\n"
        "- 运行时：Python 3.x 标准库（已实测 3.13.14 / win32，以及 Python 3.12.10 + OpenCV 5.1.0 + NumPy 2.5.5 仅用于历史录像解码，本轮不重跑）。\n"
        "- 第三方依赖：无（所有 C4 验证脚本仅使用 `argparse`、`hashlib`、`json`、`os`、`pathlib`、`sys`、`zipfile`、`urllib` 等标准库）。\n"
        "- 路径解析：`07-correction-04/scripts/portable_paths.py` 与 `02-scripts/portable_paths.py`，基于 `Path(__file__).resolve().parent.parent` 自动定位项目根。\n"
        "- 网络：仅部署/部署核验脚本需要 GitHub HTTPS 访问与 git 凭据；离线验证脚本不访问网络。\n"
    ))
    added["c4_additions"] += 1

    wtext(PUB / "CORRECTION-04-CLI-USAGE.md", (
        "# 命令行使用说明\n\n"
        "## 标准总体验证入口（Correction-03 已审查，逐字节保留）\n"
        "```bash\npython -X utf8 -B -I 02-scripts/run_all_verifications.py\n"
        "python -X utf8 -B -I 02-scripts/run_all_verifications.py --root <发布根目录> "
        "--publish-dir <发布目录> --archive <Correction-02原始ZIP> --output-dir <输出目录>\n```\n\n"
        "## Correction-04 归档与清单核验\n"
        "```bash\npython -X utf8 -B -I 07-correction-04/scripts/verify_publish_manifest.py "
        "--publish-dir <01-publish> --manifest <CORRECTION-04-FINAL-PUBLISH-MANIFEST.json>\n"
        "python -X utf8 -B -I 07-correction-04/scripts/verify_final_archive.py "
        "--archive <外层ZIP> --manifest <CORRECTION-04-FINAL-PUBLISH-MANIFEST.json> --extract-dir <独立解压目录>\n"
        "python -X utf8 -B -I 07-correction-04/scripts/verify_deployment.py "
        "--manifest <部署核验清单> --base-url <GitHub Pages URL>\n```\n\n"
        "相对 `--root` 以当前工作目录解析；相对 `--publish-dir` / `--archive` / `--output-dir` / `--extract-dir` 以项目根目录解析。"
        "不依赖原执行机用户名、桌面目录、盘符或临时路径。\n"
    ))
    added["c4_additions"] += 1

    jwrite(PUB / "CORRECTION-04-INTERNAL-IDENTITY-STUB.json", {
        "generated_at_utc": now(), "schema_version": "1.0",
        "artifact_name": c4_zip_name, "correction_id": "CORRECTION-04",
        "self_reference": True,
        "archive_size_bytes": None, "archive_sha256": None,
        "verification_status": "PENDING_EXTERNAL_IDENTITY",
        "policy": "This file is inside the ZIP and intentionally does NOT store the whole-ZIP SHA-256. "
                  "The authoritative outer ZIP identity is provided exclusively by the external files "
                  "CORRECTION-04-EXTERNAL-ARCHIVE-IDENTITY.json and CORRECTION-04-FINAL-ARCHIVE-SHA256.txt outside the ZIP.",
        "correction_02_original_zip": {
            "filename": "FINAL-ARCHIVE.zip", "size_bytes": 32561638,
            "sha256": "45c96d6d5ecc23623a60fc105d32b7818cf2ce0eabe2bf5641896718096c4ec1",
            "role": "Historical input; NOT the Correction-04 outer archive."
        }
    })
    added["c4_additions"] += 1

    wtext(PUB / "CORRECTION-04-DELIVERY-SUMMARY.md", (
        "# Correction-04 交付摘要（发布集合内版本）\n\n"
        "- 任务：`DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-04`\n"
        "- 外层 ZIP：" + c4_zip_name + "（实际字节数与 SHA-256 见 ZIP 外部 sidecar 与外部身份 JSON）。\n"
        "- 4 文件 / 214,135 bytes 差异：全部为 Correction-03 严格 DAG 在 ZIP 构建后生成的身份/清单文件，0 排除、0 待核验，详见 "
        "`CORRECTION-04-INPUT-DIFFERENCE-ANALYSIS.md`。\n"
        "- GPT 指出的缺失文件：`CORRECTION-03-DELIVERY-SUMMARY.md` 与 `CORRECTION-03-EXTERNAL-ARCHIVE-IDENTITY.json` 已逐字节纳入。\n"
        "- 身份隔离：Correction-02 历史原始 ZIP（`FINAL-ARCHIVE.zip`，32,561,638 bytes / "
        "`45c96d6d5ecc23623a60fc105d32b7818cf2ce0eabe2bf5641896718096c4ec1`）≠ Correction-03 外层 ZIP（130,508,759 bytes / "
        "`eb693ec404dc55f3775cac8e2a42e5e40942bbea88bda2e481fb3e6b4669654c`）≠ Correction-04 最终外层 ZIP。\n"
        "- 最终运行与部署结果由 ZIP 外部的 `CORRECTION-04-VERIFICATION-SUMMARY.json`、部署核验日志与外部身份文件记录。\n"
        "- 历史边界不变：E3/E4 `NOT_EXECUTED`，人工视觉 `INCOMPLETE`，设备离线根因 `NOT_VERIFIABLE`，AC-03 Owner 方案 A 不变。\n"
        "- 本轮通过仅代表最终交付包完整性、归档身份链与复现能力通过，不代表 Phase 2 整体 PASS；等待 GPT 独立复核与 Owner 最终裁定。\n"
    ))
    added["c4_additions"] += 1

    wtext(PUB / "CORRECTION-04-EXECUTIVE-SUMMARY.md", (
        "# Correction-04 执行摘要\n\n"
        "本轮只处理 Correction-03 最终交付完整性与外层归档身份闭环，不重新执行稳定性测试、不重审历史录像、不修改 Correction-01/02/03 历史证据与发布站点。\n\n"
        "- 实测输入：C3 本地目录 668 文件 / 142,680,401 bytes；上传 ZIP 130,508,759 bytes / "
        "`eb693ec404dc55f3775cac8e2a42e5e40942bbea88bda2e481fb3e6b4669654c` / 664 成员 / 142,466,266 bytes。\n"
        "- 差异结论：4 文件 / 214,135 bytes 全部由 C3 严格 DAG（先构建 ZIP、后写 4 个身份清单）产生，零残差、零排除、零 `NOT_VERIFIABLE`。\n"
        "- 权威发布集合：664 上传成员 + 4 后生成身份文件 + 2 桌面外部 C3 文件 + Correction-04 身份/报告/工具/文档；与最终外层 ZIP 成员 1:1 映射。\n"
        "- 外层身份：Correction-04 独立文件名、大小、SHA-256、sidecar、成员清单与外部身份 JSON，均置于 ZIP 之外，无循环哈希或自引用伪证明。\n"
        "- 可移植性：Correction-03 已审查验证脚本逐字节保留，最终归档独立副本运行结果见外部 `CORRECTION-04-VERIFICATION-SUMMARY.json`。\n"
        "- 判定规则：A–P 全部实证通过方记 `CORRECTION-04-DELIVERY: PASS`；不代表 Phase 2 整体 PASS。\n"
    ))
    added["c4_additions"] += 1

    wtext(PUB / "CORRECTION-04-FINAL-REPORT.md", (
        "# Correction-04 最终报告\n\n"
        "## 1. 问题与处置\n"
        "GPT 独立复核指出：本地 668 文件 / 142,680,401 bytes 与上传 ZIP 664 文件 / 142,466,266 bytes 存在 4 文件 / 214,135 bytes 差异；"
        "上传 ZIP 缺少 `CORRECTION-03-DELIVERY-SUMMARY.md` 与 Correction-03 外层身份文件；已有 `FINAL-ARCHIVE-IDENTITY.json` 与 `FINAL-ARCHIVE.zip.sha256` 记录的是 Correction-02 内部归档身份。\n\n"
        "## 2. 取证与结论\n"
        "先冻结两份独立清单（`CORRECTION-03-LOCAL-INPUT-MANIFEST.json`、`CORRECTION-03-UPLOADED-ZIP-MANIFEST.json`），"
        "再以规范化相对路径建立差异集合。4 个差异文件与字节数逐项吻合，成因是 `c3_p3_build_archive.py/1.1-strict-dag` 的严格 DAG 构建顺序。"
        "另 2 个桌面外部文件逐字节纳入，不修改其内容。\n\n"
        "## 3. 身份体系\n"
        "对象 A：Correction-02 历史原始 ZIP（32,561,638 bytes / `45c96d6d...`）；"
        "对象 B：Correction-04 正式发布集合 `01-publish/`；"
        "对象 C：Correction-04 最终完整交付 ZIP（独立文件名，外部身份与 sidecar）。三者严格隔离。\n\n"
        "## 4. 验证与部署\n"
        "最终 ZIP 构建、独立解压、CRC/testzip、逐件 SHA、可移植性与负面测试、Pages 部署与逐件 HTTPS SHA 核验结果见外部 "
        "`CORRECTION-04-VERIFICATION-SUMMARY.json` 与 `03-logs/`。\n\n"
        "## 5. 历史保护边界\n"
        "E3/E4 `NOT_EXECUTED`、人工视觉 `INCOMPLETE`、设备离线根因 `NOT_VERIFIABLE`、AC-03 Owner 方案 A、"
        "16,882 bytes 归档差异审计、11,461 帧录像统计、37 条历史矩阵均原样保留。\n"
    ))
    added["c4_additions"] += 1

    wtext(PUB / "CORRECTION-04-REPRODUCIBILITY-REPORT.md", (
        "# Correction-04 可复现性报告\n\n"
        "Correction-03 已审查的路径可移植性成果全部逐字节保留：`02-scripts/run_all_verifications.py`、"
        "`02-scripts/portable_paths.py`、`p0`–`p8` 与 `p4_verify_archive.py`。\n\n"
        "标准命令：\n```bash\npython -X utf8 -B -I 02-scripts/run_all_verifications.py\n```\n"
        "CLI：`--root`、`--publish-dir`、`--archive`、`--output-dir`；相对 `--root` 以 CWD 解析，其余以 `--root` 解析。\n\n"
        "从 Correction-04 最终 ZIP 解压的独立副本中执行的默认参数、显式参数、不同工作目录、错误路径、不安全归档、"
        "重复路径、清单缺失/多余与哈希不符测试的实际退出码与日志见外部 `07-correction-04/repro-tests/` 与 "
        "`CORRECTION-04-VERIFICATION-SUMMARY.json`。本轮不经由修改历史期望值制造一致。\n"
    ))
    added["c4_additions"] += 1

    wtext(PUB / "CORRECTION-04-ISSUE-AND-RESOLUTION-MATRIX.md", (
        "# Correction-04 问题与解决矩阵\n\n"
        "| 编号 | 问题 | 处置 | 证据 |\n|---|---|---|---|\n"
        "| C4-I-01 | 668 vs 664 文件数差 | 逐项查明为严格 DAG 后生成的 4 个身份/清单文件，全部纳入 | `CORRECTION-04-INPUT-DIFFERENCE-ANALYSIS.md/.json` |\n"
        "| C4-I-02 | 214,135 bytes 差 | 4 文件字节和 = 214,135，零残差 | `CORRECTION-03-LOCAL-INPUT-MANIFEST.json`、`CORRECTION-03-UPLOADED-ZIP-MANIFEST.json` |\n"
        "| C4-I-03 | 上传 ZIP 缺 C3 交付摘要与 C3 外层身份 | 逐字节纳入桌面外部 2 文件 | `CORRECTION-04-INPUT-DIFFERENCE-ANALYSIS.md` |\n"
        "| C4-I-04 | C2 内部身份文件与外层身份混用 | 建立 Correction-04 独立外部身份 JSON 与 sidecar，明确隔离 | `CORRECTION-04-EXTERNAL-ARCHIVE-IDENTITY.json`（ZIP 外部） |\n"
        "| C4-I-05 | 668/664/177/86 数字混用 | 按统计范围分别声明，不合并 | `CORRECTION-04-VERIFICATION-SUMMARY.json` |\n"
    ))
    added["c4_additions"] += 1

    wtext(PUB / "CORRECTION-04-UNRESOLVED-ISSUES.md", (
        "# Correction-04 未解决事项与边界\n\n"
        "- E3 连续 8 小时测试：`NOT_EXECUTED`；E4 异常恢复测试：`NOT_EXECUTED`。\n"
        "- 人工视觉生命感验收：`INCOMPLETE`；设备离线根因：`NOT_VERIFIABLE`。\n"
        "- AC-03：Owner 方案 A 不变，不主张 v0.2.5 与 v0.2.6 等价。\n"
        "- Phase 2 整体结项、P1、生产接入、Phase 3：未获授权。\n"
        "- 本轮通过仅代表最终交付包完整性、归档身份链与复现能力通过；等待 GPT 独立复核与 Owner 最终裁定。\n"
    ))
    added["c4_additions"] += 1

    rows = []
    for dp, dn, fn in __import__("os").walk(PUB):
        for f in fn:
            p = Path(dp) / f
            rows.append((p.relative_to(PUB).as_posix(), p.stat().st_size, sha_file(p)))
    rows.sort()
    jwrite(LOGS / "publish-build.log", {
        "generated_at_utc": now(), "script_version": VERSION,
        "publish_file_count": len(rows), "publish_total_bytes": sum(r[1] for r in rows),
        "added_counts": added, "frozen_before_build": True,
    })
    print(json.dumps({"publish_file_count": len(rows), "publish_total_bytes": sum(r[1] for r in rows),
                      "added": added}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
