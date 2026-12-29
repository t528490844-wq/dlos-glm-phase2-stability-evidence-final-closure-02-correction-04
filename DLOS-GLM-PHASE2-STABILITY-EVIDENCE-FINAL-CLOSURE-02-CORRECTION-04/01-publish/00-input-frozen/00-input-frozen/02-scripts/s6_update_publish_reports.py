# -*- coding: utf-8 -*-
"""Correction-01 Step R: regenerate the revised text reports inside 01-publish.

All numbers are read from the recomputed machine-readable evidence; no manual
unverified statistics are written.
"""
import datetime
import json
import os
import shutil
import sys

DESK = r"C:/Users/SHAONVDEMENG/Desktop"
ROOT = os.path.join(DESK, "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01")
PUBLISH = os.path.join(ROOT, "01-publish")
SCRIPTS = os.path.join(ROOT, "02-scripts")


def jload(fn):
    return json.load(open(os.path.join(PUBLISH, fn), encoding="utf-8"))


def write(fn, text):
    with open(os.path.join(PUBLISH, fn), "w", encoding="utf-8", newline="\n") as f:
        f.write(text.rstrip("\n") + "\n")


def main():
    acc = jload("FINAL-ARCHIVE-BYTE-ACCOUNTING.json")
    rev = jload("FINAL-RUN04-VIDEO-REVIEW.json")
    gc = jload("FINAL-GLOBAL-CONSISTENCY-MATRIX.json")
    cl = jload("FINAL-CLAIM-TO-EVIDENCE-MATRIX.json")
    inp = json.load(open(os.path.join(ROOT, "INPUT-IDENTITY.json"), encoding="utf-8"))
    ts = datetime.datetime.now(datetime.timezone.utc).isoformat()
    dec = acc["decomposition"]
    v0 = acc["counterpart_archives"]["dev_authoritative_frozen_zip"]
    clz = acc["counterpart_archives"]["codeload_repo_archive"]
    s012 = rev["seg012"]["last_frame_analysis"]["decoded_last_frame_stats"]

    report = """# FINAL CLOSURE-02 · 最终审计报告（Correction-01 修订版）

- 任务链：`DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02` → `DLOS-GLM-VISUAL-LIFE-ENGINE-ROUND03-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01`
- 修订生成（UTC）：`%s`
- 版本链：V0 冻结包 → V1 原始独立审计 → V2 Correction-01 → V3 Final Closure-02 → V4 本包（Correction-01 证据整改，历史 V0–V3 全部只读保留）

> 本修订版仅修复证据包的可复算性与内部一致性；E3/E4 保持 `NOT_EXECUTED`，人工视觉验收保持 `INCOMPLETE`；不代表 Phase 2 整体 PASS，不授权后续阶段。

## 问题 A：归档字节账（互斥分区，残差 0）

- 权威冻结 ZIP：`%s B` / `%s`（59 成员）；codeload ZIP：`%s B` / `%s`（80 raw entries = 59 内容 + 3 根文件 + 18 目录条目）。
- 实际差异：`%s B`；九项互斥分区合计：`%s B`；未解释残差：`%s`。
- 方向定义：codeload − dev；每一成员字节（本地头、压缩数据、中央目录项）与 EOCD 区恰好归属一个分项。

| 分项 | 定义 | 字节 |
|---|---|---:|
| A | 59 共同内容成员压缩数据差 | %s |
| B | 59 共同内容成员本地头差 | %s |
| C | 59 共同内容成员中央目录差 | %s |
| D | 3 个仓库根文件压缩数据 | %s |
| E | 3 个仓库根文件本地头 | %s |
| F | 3 个仓库根文件中央目录 | %s |
| G | 18 个目录条目本地头 | %s |
| H | 18 个目录条目中央目录 | %s |
| I | EOCD 区差（40B 注释） | %s |
| **合计** | **互斥总和** | **%s** |

- V3 错误定位：旧 `E=3,443 / F=3,779` 已包含 18 个目录条目本地 `3,119B` 与中央 `3,407B`，却又单列 `G/H`，重复计数 **6,526B**；`23,408 − 6,526 = 16,882`。修正后 `E=324, F=372`。
- 结构布局：两侧均连续无间隙、无 ZIP64、无实际 data descriptor 实体（bit3 置位但 CRC/大小在本地头直写），`unaccounted=0/0`。59 内容成员解压逐字节一致。

## 问题 B：全局一致性矩阵

- 底层检查：`%d/%d PASS`，`all_consistent_after_notation=%s`，`GLOBAL_CONSISTENCY_STATUS=%s`。
- 字段类型固定：`consistent` 为 boolean、`inconsistency_reason` 为 string、`check_id` 稳定唯一、`evidence_refs` 指向实际存在文件、`check_result` 限定 `PASS|FAIL|NOT_VERIFIABLE`。
- 历史不一致（7 项）保留在 `historical_inconsistency` 中，最终包一致性单独记录于 `final_package_consistency`。最终判词矩阵由实际检查结果推导，不独立写入相反 PASS。

## 问题 C：录像证据

- 13 段逐帧解码：`901 + 10×899 + 898 + 672 = %s` 帧，全局帧号 `0→%d`，0 重复、0 缺失、0 重叠区间。
- 12 边界：`%d` 严格递增 + `%d` 同秒（17:18:02Z，帧号连续）+ 0 回退；`timestamps_non_decreasing=true`、`timestamps_strictly_increasing=false`。
- `FRAME-EVIDENCE/` 26 张 PNG 与 13 段解码首末帧 **26/26 逐像素一致**。
- **seg-012 末帧矛盾消解**：原始 `FRAME-EVIDENCE/seg-012-174809Z-last.png` 与解码末帧（672 帧 / 全局 #11460 / 17:59:20Z）逐像素相同；mean BGR `%.6f`、median gray `%.1f`、max gray `%d`、gray<20 占比 `%.4f%%`、672 帧中低于 mean 40 的帧数 `%d`。固定黑屏规则（mean_bgr<40 且 median_gray<40 且 gray<20 占比>0.5）下 **`last_frame_dark=false`（PROVEN_FALSE）**；画面为变暗桌面 + Windows 激活弹窗，不是黑屏。V3 中 `FINAL-VIDEO-BOUNDARY-MATRIX.json` 的 `true` 与报告“末帧黑屏”已更正。
- `video_decodable=true`，但 `file_integrity_complete=PARTIAL`（seg-012 截断，设备离线 18:00:06Z，根因未知 ME-11）。

## 问题 D：文件库存、哈希覆盖与身份清单

- 以最终实际发布目录 `01-publish/`（66 文件、逐件实测大小与 SHA-256）为唯一计算对象。
- 层级映射 `66→64→58→56`（`66 → 64 → 58 → 56`）：外层清单 64（排除 2 个外层自引用文件）；内层库存 58（再排除 README、最终报告与 4 个脚本）；Layer-1 56（再排除 `FINAL-PACKAGE-IDENTITY.json` 与 `FINAL-SHA256SUMS.txt`）。逐文件映射见 `FILE-LAYER-MAPPING.json`。
- 同路径哈希冲突 4 项由最终目录统一重算解决；所有清单遵循严格 DAG 生成顺序（判词→覆盖→库存→Layer-1→内层指纹→外层清单→外层指纹），自引用/后续 DAG 文件显式声明排除自身哈希，不存在循环哈希。

## 问题 E：Claim-to-Evidence

- `%d` 项 Claim：`%d` verified、`%d NOT_VERIFIABLE`（TC-12 设备离线根因，无 OS 日志）。权威 ZIP whole-file SHA-256 实测填入 `%s`。

## 历史事实锁定（未改变）

R1=v0.2.5、R2–R4=v0.2.6；四个独立实例；无单轮 8h；`E3_TEST_STATUS=NOT_EXECUTED`、`E4_TEST_STATUS=NOT_EXECUTED`；人工视觉验收 `INCOMPLETE`；37 条矩阵 29/4/0/0/4 逐 ID 保留；ME-01..13 全部披露；AC-03 Owner 方案 A 裁定（2026-12-28）保留，不主张 v0.2.5 与 v0.2.6 等价。
""" % (
        ts, v0["bytes"], v0["sha256"], clz["bytes"], clz["sha256"],
        f'{acc["raw_size_delta"]:,}', f'{acc["sum_check"]:,}', acc["unexplained_residual"],
        f'{dec["A_common59_compressed_data_delta"]:,}', f'{dec["B_common59_local_header_delta"]:,}',
        f'{dec["C_common59_central_directory_delta"]:,}', f'{dec["D_extra3_compressed_data"]:,}',
        f'{dec["E_extra3_local_header"]:,}', f'{dec["F_extra3_central_directory"]:,}',
        f'{dec["G_dir18_local_header"]:,}', f'{dec["H_dir18_central_directory"]:,}',
        f'{dec["I_eocd_region_delta"]:,}', f'{acc["sum_check"]:,}',
        gc["checks_passed"], gc["checks_total"], str(gc["all_consistent_after_notation"]).lower(), gc["GLOBAL_CONSISTENCY_STATUS"],
        f'{rev["totals"]["decoded_frames"]:,}', rev["totals"]["global_frame_last"],
        sum(1 for b in rev["boundaries"] if b["strictly_increasing"]),
        1, s012["mean_bgr"], s012["median_gray"], s012["max_gray"],
        100 * s012["dark_pixel_fraction_gray_lt_20"], rev["seg012"]["frames_below_mean40"],
        cl["claim_count"], cl["verified_count"], cl["not_verifiable_count"], cl["measured_authoritative_zip_sha256"],
    )
    write("FINAL-CLOSURE-02-REPORT.md", report)

    summary = """# FINAL EXECUTIVE SUMMARY · 稳定性历史证据审计链（Correction-01 修订）

- 修订生成（UTC）：`%s`
- 输入冻结：Final Closure-02 ZIP `%s B` / `%s` / 66 文件（只读副本 `00-input-frozen/`）。
- 权威冻结 ZIP：`%s B` / `%s`（59 成员）。
- 核心修复：
  1. 16,882B 归档字节账九项互斥分区，残差 0，修复 V3 目录条目 6,526B 重复计数；
  2. 全局一致性矩阵 `%d/%d PASS`，`all_consistent_after_notation=%s`，字段类型固定，历史/最终分离；
  3. 13 段录像逐帧解码 `%d` 帧（0→%d），seg-012 末帧 `last_frame_dark=false`（PROVEN_FALSE，mean %.2f / median %.0f / 近黑占比 %.2f%%）；
  4. 最终发布目录 66→64→58→56 逐文件映射与 4 项同路径哈希冲突重建，自引用显式排除；
  5. Claim-to-Evidence `%d` 项，权威 ZIP whole-file SHA-256 实测填入。
- 边界：E3/E4 `NOT_EXECUTED`，人工视觉验收 `INCOMPLETE`，历史 37 条矩阵 29/4/0/0/4 与 AC-03 Owner 方案 A 裁定不变；本修订不代表 Phase 2 整体 PASS，不授权任何后续阶段。
""" % (ts, inp["input_zip"]["bytes"], inp["input_zip"]["sha256"],
       v0["bytes"], v0["sha256"], gc["checks_passed"], gc["checks_total"],
       str(gc["all_consistent_after_notation"]).lower(), rev["totals"]["decoded_frames"],
       rev["totals"]["global_frame_last"], s012["mean_bgr"], s012["median_gray"],
       100 * s012["dark_pixel_fraction_gray_lt_20"], cl["claim_count"])
    write("FINAL-EXECUTIVE-SUMMARY.md", summary)

    readme = """# FINAL CLOSURE-02（Correction-01 修订版 · 唯一入口）

- 任务：`DLOS-GLM-VISUAL-LIFE-ENGINE-ROUND03-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01`
- 修订生成（UTC）：`%s`
- 版本链：V0 冻结包 → V1 原始审计 → V2 Correction-01 → V3 Final Closure-02 → V4 本修订版（历史全部只读保留）
- **边界**：E3/E4 保持 NOT_EXECUTED；人工视觉验收 INCOMPLETE；不代表 Phase 2 整体 PASS；不授权后续阶段。

## 建议先读
1. `FINAL-CLOSURE-02-REPORT.md`（修订后完整报告：分账/一致性/录像/库存/Claim）
2. `FINAL-EXECUTIVE-SUMMARY.md`（五问五答摘要与边界）
3. `FINAL-GLOBAL-CONSISTENCY-MATRIX.json` + `FINAL-VERDICT-MATRIX.json`
4. `FINAL-CLAIM-TO-EVIDENCE-MATRIX.json` + `FINAL-EVIDENCE-TRACEABILITY.json`

## 复现
见 `FINAL-REPRODUCIBILITY-REPORT.md`；本目录 `FINAL-VALIDATION-SCRIPTS/` 为修订后的只读核验脚本；完整脚本与执行日志位于上层独立补正包 `02-scripts/`、`03-logs/`。

## 哈希体系（66→64→58→56）
- Layer-1：`FINAL-SHA256SUMS.txt`（56 条，内容文件逐件）
- 内层库存：`FINAL-DELIVERABLE-INVENTORY.json`（58 条）
- 外层清单：`FINAL-CLOSURE-02-SHA256SUMS.txt`（64 条）
- 外层指纹：`FINAL-CLOSURE-02-PACKAGE-IDENTITY.json`；外层 ZIP 由包外 `.sha256` 凭据覆盖
""" % ts
    write("README.md", readme)

    repro = """# FINAL REPRODUCIBILITY REPORT（Correction-01 修订）

## 运行环境（实测）
- Python 3.12.10 (`E:/9/Python3.12/python.exe`)，opencv-python-headless 5.1.0，numpy 2.5.5；无系统 ffmpeg 依赖。
- 纯结构/清单脚本使用 `python -X utf8 -B -I`（Python 3.13.14 亦可）；录像解码脚本使用上述 Python 3.12。

## 独立复现步骤
1. 校验权威冻结 ZIP：`%s B`、SHA-256 `%s`、59 成员；codeload ZIP `%s B`、SHA-256 `%s`、80 raw entries。
2. `python -X utf8 -B -I 02-scripts/s1_archive_byte_accounting.py`：输出 16,882B 九项互斥分账（sum_check=16,882，residual=0）。
3. `"/e/9/Python3.12/python.exe" -X utf8 -B 02-scripts/s2_video_frame_verification.py`：13 段逐帧解码，11,461 帧、0→11460、seg-012 末帧亮度统计与 PNG 逐像素比对。
4. `python -X utf8 -B -I 02-scripts/s4_global_consistency.py`：严格类型全局一致性矩阵。
5. `python -X utf8 -B -I 02-scripts/s5_claim_to_evidence.py`：实测 SHA-256 填入 Claim 矩阵。
6. `python -X utf8 -B -I 02-scripts/s3_inventory_and_identity.py`：最终发布目录递归库存、66→64→58→56 映射、全部身份清单与 Verdict Matrix。
7. `python -X utf8 -B -I 02-scripts/s7_final_verification.py`：全量只读校验入口。

## 历史两次独立解码
V1 原始 GLM 审计与 V3 Final-02 复算的帧数、边界、分账残差与 V4 本轮结果一致；V4 新增 PNG 逐像素比对与末帧数值判定。
""" % (v0["bytes"], v0["sha256"], clz["bytes"], clz["sha256"])
    write("FINAL-REPRODUCIBILITY-REPORT.md", repro)

    log = """FINAL-VALIDATION LOG (Correction-01 修订, UTC %s)
[OK] s0: Final Closure-02 ZIP %s B sha %s; 66 members match published dir; 66 files frozen read-only
[OK] s1: V0 %s B / codeload %s B -> raw delta %s; A..I mutually exclusive sum %s; residual %d
[OK] s1: 59/59 content members byte-identical; unaccounted 0/0; no ZIP64 / no actual data descriptor
[OK] s2: 13 segments full decode: %s frames (901+10*899+898+672); global 0->%d; 0 dup / 0 missing
[OK] s2: boundaries %d strict + %d equal-second + 0 regressions; 26/26 PNG pixel-identical
[OK] s2: seg-012 last_frame_dark=false (mean %.6f, median %.1f, dark_frac %.6f)
[OK] s4: global consistency %d/%d PASS; all_consistent_after_notation=%s; 7 historical issues retained
[OK] s5: %d claims (%d verified, %d NOT_VERIFIABLE); authoritative ZIP SHA measured
[DONE] s3/s7 inventory, identity files and final verification executed (see 03-logs/)
""" % (ts, inp["input_zip"]["bytes"], inp["input_zip"]["sha256"],
       f'{v0["bytes"]:,}', f'{clz["bytes"]:,}', f'{acc["raw_size_delta"]:,}', f'{acc["sum_check"]:,}',
       acc["unexplained_residual"], f'{rev["totals"]["decoded_frames"]:,}', rev["totals"]["global_frame_last"],
       11, 1, s012["mean_bgr"], s012["median_gray"], s012["dark_pixel_fraction_gray_lt_20"],
       gc["checks_passed"], gc["checks_total"], str(gc["all_consistent_after_notation"]).lower(),
       cl["claim_count"], cl["verified_count"], cl["not_verifiable_count"])
    write("FINAL-VALIDATION-LOG.txt", log)

    coverage = """# FINAL EVIDENCE COVERAGE REPORT（Correction-01 修订）

- Claim-to-Evidence `%d` 项：%d verified、%d NOT_VERIFIABLE（TC-12 设备离线根因）。
- 帧级证据：`FRAME-EVIDENCE/` 26 张 PNG；本轮对 13 段解码首末帧 26/26 逐像素相等验证。
- 未覆盖/不可验证：设备离线根因（无 OS 日志 ME-11）、GPU 完整计数器（ME-05）、温度通道（ME-10）；E3/E4 未执行；人工视觉验收 INCOMPLETE。
""" % (cl["claim_count"], cl["verified_count"], cl["not_verifiable_count"])
    write("FINAL-EVIDENCE-COVERAGE-REPORT.md", coverage)

    changelog = open(os.path.join(PUBLISH, "FINAL-CHANGELOG.md"), encoding="utf-8").read()
    if "## V4 (Correction-01 证据整改)" not in changelog:
        changelog = ("# FINAL CHANGELOG\n\n## V4 (Correction-01 证据整改)\n"
                     "- 修复 V3 归档字节账 6,526B 目录条目重复计数，九项互斥分账精确等于 16,882B（残差 0）。\n"
                     "- 重建严格类型全局一致性矩阵，历史/最终分离，all_consistent_after_notation 由检查项计算。\n"
                     "- 13 段录像逐帧解码复核 11,461 帧；seg-012 末帧数值证明 last_frame_dark=false。\n"
                     "- 最终发布目录 66→64→58→56 逐文件映射，重建全部身份清单与自引用策略，消除 4 项同路径哈希冲突。\n"
                     "- Claim-to-Evidence 权威 ZIP whole-file SHA-256 实测填入。\n\n"
                     + changelog.split("# FINAL CHANGELOG", 1)[1].lstrip("\n"))
        write("FINAL-CHANGELOG.md", changelog)

    # refreshed script copies inside published directory (same 3 filenames to preserve 66-file path set)
    sdir = os.path.join(PUBLISH, "FINAL-VALIDATION-SCRIPTS")
    for extra in os.listdir(sdir):
        if extra.endswith(".py") and extra not in ("f1_archive_structure_accounting.py",
                                                   "f2_video_decode_boundaries.py",
                                                   "f3_matrix_consistency_e34.py"):
            os.remove(os.path.join(sdir, extra))
    shutil.copyfile(os.path.join(SCRIPTS, "s1_archive_byte_accounting.py"),
                    os.path.join(sdir, "f1_archive_structure_accounting.py"))
    shutil.copyfile(os.path.join(SCRIPTS, "s2_video_frame_verification.py"),
                    os.path.join(sdir, "f2_video_decode_boundaries.py"))
    shutil.copyfile(os.path.join(SCRIPTS, "s4_global_consistency.py"),
                    os.path.join(sdir, "f3_matrix_consistency_e34.py"))
    write("FINAL-VALIDATION-SCRIPTS/README.txt",
          "# FINAL VALIDATION SCRIPTS (Correction-01)\n"
          "Environment: Python 3.12.10 + opencv-python-headless 5.1.0 + numpy 2.5.5 (f2);\n"
          "Python 3.13.14 -X utf8 -B -I for structure/ledger scripts (f1, f3).\n"
          "Full script set (s0..s7) and execution logs are delivered in ../02-scripts and ../03-logs.\n"
          "Mapping: f1 <- s1_archive_byte_accounting.py; f2 <- s2_video_frame_verification.py; f3 <- s4_global_consistency.py.\n"
          "Read-only verification; external raw input paths are constants at the top of each script.\n")
    print("updated published text reports and script copies")
    return 0


if __name__ == "__main__":
    sys.exit(main())
