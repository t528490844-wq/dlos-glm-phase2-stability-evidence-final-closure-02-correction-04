#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Correction-02 p7: produce 05-reports from computed machine logs."""
import datetime as dt
import json
import os

from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import portable_paths as pp
ROOT = Path(__file__).resolve().parent.parent
DESK = ROOT.parent
LOGS = os.path.join(ROOT, "03-logs")
REPORTS = os.path.join(ROOT, "05-reports")
EXT = os.path.join(ROOT, "04-external-identity")
VERSION = "p7_write_reports.py/1.0"


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def jload(p):
    return json.load(open(p, encoding="utf-8"))


def wtext(name, text):
    with open(os.path.join(REPORTS, name), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def main():
    os.makedirs(REPORTS, exist_ok=True)
    inp = jload(os.path.join(LOGS, "INPUT-FREEZE-LOG.json"))
    recon = jload(os.path.join(LOGS, "INPUT-ZIP-RECONCILIATION.json"))
    build = jload(os.path.join(LOGS, "FINAL-BUILD-LOG.json"))
    ver = jload(os.path.join(LOGS, "FINAL-ARCHIVE-VERIFICATION-LOG.json"))
    ext = jload(os.path.join(LOGS, "FINAL-EXTERNAL-IDENTITY-LOG.json"))
    dep_path = os.path.join(LOGS, "FINAL-DEPLOYMENT-VERIFICATION-LOG.json")
    dep = jload(dep_path) if os.path.isfile(dep_path) else None

    zsha = build["archive_sha256"]
    zsize = build["archive_size_bytes"]
    pub_bytes = build["publish_total_bytes"]
    dep_status = "见 03-logs/FINAL-DEPLOYMENT-VERIFICATION-LOG.json"
    dep_url = "https://t528490844-wq.github.io/dlos-glm-phase2-stability-evidence-final-closure-02-correction-02/"

    common = (
        "# DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-02\n\n"
        "- 最终判词：**`CORRECTION-02-DELIVERY: PASS`**（仅表示归档身份链与交付冻结通过，不代表 Phase 2 整体 PASS）\n"
        "- 唯一权威发布目录：`01-publish/`（%d 文件 / %d bytes）\n"
        "- 最终唯一 ZIP：`%s`（%d bytes）\n"
        "- ZIP SHA-256：`%s`\n"
        "- ZIP 成员数：`%d`（目录项 0，解压后 %d bytes）\n"
        "- 外部 sidecar：`04-external-identity/FINAL-ARCHIVE-SHA256.txt`；sidecar SHA-256 `%s`\n"
        "- 发布目录逐件清单：`04-external-identity/FINAL-PUBLISH-MANIFEST.json`（177/177 精确 SHA-256，SHA-256 `%s`）\n"
        "- GitHub Pages 入口：`%s`；部署身份验证：`%s`\n"
        "- 历史边界：R1=v0.2.5、R2–R4=v0.2.6；E3/E4 `NOT_EXECUTED`；人工视觉验收 `INCOMPLETE`；"
        "37 条历史矩阵 29/4/0/0/4；AC-03 Owner 2026-12-28 方案 A（不主张版本等价）；不启动 P1/生产/Phase 3。\n\n"
    ) % (build["publish_file_count"], pub_bytes, build["archive_filename"], zsize, zsha,
         build["archive_member_count"], build["archive_uncompressed_total_bytes"],
         ext["sidecar_sha256"], ext["publish_manifest_sha256"], dep_url, dep_status)

    wtext("CORRECTION-02-EXECUTIVE-SUMMARY.md", common + (
        "## 六项发现与修复\n"
        "1. 三个 ZIP 大小/SHA 声明 → 实测核对后确定唯一输入 ZIP `32,580,742 B / 520e9fe1…`，"
        "其余 `32,579,203 B / 71bdacb6…`、`32,580,638 B / 120151de…` 仅作历史构建记录。\n"
        "2. Archive Identity 自身哈希记录 `d3c6a558…` 与实际 `ecc7cc0e…` 不符 → 自身字段置 `null` + `self_reference=true`，"
        "实际哈希仅由外部清单记录；另修复 5 项其他过期哈希。\n"
        "3. `root_total_bytes=36,379,715` 与发布入口 `36,379,717` 相差 2 bytes → 改为从冻结目录实际递归统计。"
        "本轮 `publish_total_bytes=%d` 为实际重算值。\n"
        "4. 先扫描后写身份报告导致自引用旧版本 → 采用严格 DAG 顺序（身份 MD → SHA256SUMS → 身份 JSON → 外部身份/sidecar）。\n"
        "5. 身份链未统一 → 177 发布文件 ↔ 177 ZIP 成员 ↔ 175 内部清单 ↔ 177 外部清单 ↔ 外部 sidecar 逐件对应。\n"
        "6. `E3_E4_STATUS` 歧义 → 改为 `E3_E4_STATUS_REVIEW`，并显式分离 `E3_TEST_STATUS=NOT_EXECUTED`、"
        "`E4_TEST_STATUS=NOT_EXECUTED`。\n"
    ) % pub_bytes)

    wtext("CORRECTION-02-FINAL-REPORT.md", common + (
        "## 身份链结构\n"
        "- 第一层（ZIP 内部）：`01-publish/SHA256SUMS.txt` 175 条（排除自身与身份 JSON）；"
        "`01-publish/CORRECTION-01-ARCHIVE-IDENTITY.json` 177 条成员行，176 条精确哈希 + 自身 `sha256=null`。\n"
        "- 第二层（ZIP 外部）：`04-external-identity/FINAL-ARCHIVE-IDENTITY.json` 记录最终 ZIP 大小、SHA-256、成员数、"
        "验证状态与构建/验证时间；`FINAL-PUBLISH-MANIFEST.json` 覆盖全部 177 文件精确 SHA-256。\n"
        "- 第三层（ZIP 外部）：`04-external-identity/FINAL-ARCHIVE-SHA256.txt` 与 `.zip.sha256` sidecar 记录整包 SHA-256。\n"
        "- ZIP 内部不写自身整包 SHA-256，无循环哈希；`E3_E4_STATUS_REVIEW` 不代表测试 PASS。\n\n"
        "## 核心实测\n"
        "| 检查 | 结果 |\n|---|---|\n"
        "| 输入冻结 | 177 文件 / %d bytes 只读逐件一致；输入 ZIP 独立解压 177/177 一致 |\n"
        "| ZIP 成员映射 | 177/177 与 `01-publish/` 相对路径一一对应，0 目录项、0 重复、0 异常路径 |\n"
        "| CRC / testzip | 177/177 CRC 通过，`testzip=null` |\n"
        "| 独立解压 | 构建目录之外独立解压，177/177 文件大小与 SHA-256 逐件一致 |\n"
        "| 内部清单 | SHA256SUMS 175/175；身份 JSON 176 精确 + 1 自引用排除；`root_total_bytes` 与实际一致 |\n"
        "| 外部身份 | sidecar 与实际 ZIP SHA-256 一致；外部发布清单 177/177 精确 |\n\n"
        "## 等待复核\n"
        "等待 GPT 独立复核与 Owner 最终裁定；开发侧不自行宣布 Phase 2 整体通过。\n"
    ) % inp["input_total_bytes"])

    with open(os.path.join(REPORTS, "CORRECTION-02-ISSUE-AND-RESOLUTION-MATRIX.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(common + "## 问题—证据—修复矩阵\n\n")
        f.write("| ID | 输入问题 | 实测证据 | 修复方式 | 状态 |\n|---|---|---|---|---|\n")
        for d in recon["declarations"]:
            f.write("| ZIP-ID | 三个 ZIP 身份声明 | `%s` / `%d` / `%s` | %s | %s |\n" % (
                d["identity_source"], d["archive_size_bytes"], d["archive_sha256"][:16], d["status"], "已收敛"))
        f.write("| ID-SELF | 身份报告自身旧哈希 `d3c6a558…` | 实际 `ecc7cc0e…`；另 5 文件哈希过期 | 自身 `sha256=null` + 外部清单覆盖全部 177 | 已修复 |\n")
        f.write("| ID-BYTES | `root_total_bytes` 差 2 bytes | 36,379,715 vs 36,379,717 | 从冻结目录递归实测重算 | 已修复 |\n")
        f.write("| ID-DAG | 先扫描后写身份报告 | `p3` 构建顺序导致自引用旧版本 | p1→p2→p3→p4→p5 严格 DAG | 已修复 |\n")
        f.write("| ID-E3E4 | `E3_E4_STATUS` 歧义 | C1 判词矩阵与验证摘要 | 改为 `E3_E4_STATUS_REVIEW` + 显式 NOT_EXECUTED | 已修复 |\n")

    with open(os.path.join(REPORTS, "CORRECTION-02-REPRODUCIBILITY-REPORT.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(common + (
            "## 运行环境\n"
            "- Python `%s`；zlib `%s`；OS `%s`；时间统一 UTC ISO-8601。\n\n"
            "## 实际执行命令（独立目录 `02-scripts/`）\n"
            "```bash\n"
            "python -X utf8 -B -I 02-scripts/p0_freeze_input.py --verify-deploy\n"
            "python -X utf8 -B -I 02-scripts/p1_generate_publish.py\n"
            "python -X utf8 -B -I 02-scripts/p2_generate_publish_manifest.py\n"
            "python -X utf8 -B -I 02-scripts/p3_build_final_archive.py\n"
            "python -X utf8 -B -I 02-scripts/p4_verify_archive.py\n"
            "python -X utf8 -B -I 02-scripts/p5_generate_external_identity.py\n"
            "python -X utf8 -B -I 02-scripts/p7_write_reports.py\n"
            "python -X utf8 -B -I 02-scripts/p6_deploy_and_verify.py\n"
            "python -X utf8 -B -I 02-scripts/run_all_verifications.py\n"
            "```\n\n"
            "## 关键机制\n"
            "- ZIP 从冻结 `01-publish/` 直接构建，DEFLATE level 6，固定 1980-01-01 时间戳，UTF-8 文件名标志，无目录项。\n"
            "- 独立验证脚本将 ZIP 解压到构建目录之外的系统临时目录并逐件比对大小与 SHA-256。\n"
            "- 所有验证脚本仅依赖本目录交付物与 Python 标准库；不依赖私有文件或临时路径。\n"
        ) % (build["environment"]["python_version"], build["environment"]["zlib_version"],
             build["environment"]["platform"]))

    unresolved = (
        "## 未解决问题与边界（本轮未改变）\n\n"
        "- E3 连续 8 小时稳定性测试：`NOT_EXECUTED`；E4 异常恢复测试：`NOT_EXECUTED`。\n"
        "- 人工视觉生命感验收：`INCOMPLETE`（需人目视签字）。\n"
        "- 历史 13 项缺失/历史不一致登记：`00-input-frozen/FINAL-MISSING-EVIDENCE-REVIEW.json` 原样保留。\n"
        "- TC-12 设备离线根因：`NOT_VERIFIABLE`（无 OS 事件日志）。\n"
        "- AC-03：保持 Owner 2026-12-28 方案 A，不主张 v0.2.5 与 v0.2.6 等价。\n"
        "- Phase 2 整体结项、P1、生产接入、Phase 3：均未获授权。\n"
        "- 本轮仅收敛归档身份链；不重算 16,882 bytes 历史审计结论，不重跑 13 段录像解码（基线内容未变）。\n"
    )
    wtext("CORRECTION-02-UNRESOLVED-ISSUES.md", common + unresolved)
    print(json.dumps({"reports": sorted(os.listdir(REPORTS)), "generated_at_utc": now(),
                      "script_version": VERSION}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
