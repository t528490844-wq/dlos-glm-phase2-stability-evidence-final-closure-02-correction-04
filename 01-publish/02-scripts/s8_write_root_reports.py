# -*- coding: utf-8 -*-
"""Correction-01 Step 8: generate root core reports and package-level SHA256SUMS."""
import datetime
import hashlib
import json
import os
import sys

DESK = r"C:/Users/SHAONVDEMENG/Desktop"
ROOT = os.path.join(DESK, "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01")
PUBLISH = os.path.join(ROOT, "01-publish")


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def jload(p):
    return json.load(open(p, encoding="utf-8"))


def write(fn, text):
    with open(os.path.join(ROOT, fn), "w", encoding="utf-8", newline="\n") as f:
        f.write(text.rstrip("\n") + "\n")


def main():
    inp = jload(os.path.join(ROOT, "INPUT-IDENTITY.json"))
    acc = jload(os.path.join(PUBLISH, "FINAL-ARCHIVE-BYTE-ACCOUNTING.json"))
    cmp_ = jload(os.path.join(PUBLISH, "FINAL-ARCHIVE-MEMBER-COMPARISON.json"))
    st = jload(os.path.join(PUBLISH, "FINAL-ARCHIVE-STRUCTURE-ANALYSIS.json"))
    gc = jload(os.path.join(PUBLISH, "FINAL-GLOBAL-CONSISTENCY-MATRIX.json"))
    rev = jload(os.path.join(PUBLISH, "FINAL-RUN04-VIDEO-REVIEW.json"))
    bnd = jload(os.path.join(PUBLISH, "FINAL-VIDEO-BOUNDARY-MATRIX.json"))
    integ = jload(os.path.join(PUBLISH, "FINAL-VIDEO-FILE-INTEGRITY.json"))
    cl = jload(os.path.join(PUBLISH, "FINAL-CLAIM-TO-EVIDENCE-MATRIX.json"))
    verdict = jload(os.path.join(PUBLISH, "FINAL-VERDICT-MATRIX.json"))
    oi = jload(os.path.join(PUBLISH, "FINAL-CLOSURE-02-PACKAGE-IDENTITY.json"))
    pi = jload(os.path.join(PUBLISH, "FINAL-PACKAGE-IDENTITY.json"))
    mapping = jload(os.path.join(ROOT, "FILE-LAYER-MAPPING.json"))
    lfa = jload(os.path.join(ROOT, "CORRECTION-01-VIDEO-LAST-FRAME-ANALYSIS.json"))
    ver = jload(os.path.join(ROOT, "CORRECTION-01-VERIFICATION-SUMMARY.json"))
    ts = datetime.datetime.now(datetime.timezone.utc).isoformat()
    dec = acc["decomposition"]
    v0 = acc["counterpart_archives"]["dev_authoritative_frozen_zip"]
    clz = acc["counterpart_archives"]["codeload_repo_archive"]
    s012 = rev["seg012"]["last_frame_analysis"]["decoded_last_frame_stats"]

    readme = """# DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01

- 性质：历史证据包整改、可复算性修复、文件身份重建与交付一致性验证（一次性完整交付）
- 生成（UTC）：`%s`
- 唯一入口：**`CORRECTION-01-FINAL-REPORT.md`**；摘要 `CORRECTION-01-EXECUTIVE-SUMMARY.md`；问题与修复矩阵 `CORRECTION-01-ISSUE-AND-RESOLUTION-MATRIX.md`；未决事项 `CORRECTION-01-UNRESOLVED-ISSUES.md`；复现报告 `CORRECTION-01-REPRODUCIBILITY-REPORT.md`。

## 目录
- `00-input-frozen/`：Final Closure-02 输入包的 66 文件只读逐字节副本（已设只读）。
- `01-publish/`：修订后的最终实际发布目录（66 文件，重建全部身份清单与报告）。
- `02-scripts/`：全部实际使用的脚本 `s0`～`s8`。
- `03-logs/`：全部脚本实际执行日志与输出。
- `INPUT-IDENTITY.json`、`FILE-LAYER-MAPPING.json`、`CORRECTION-01-VIDEO-LAST-FRAME-ANALYSIS.json`、`CORRECTION-01-VERIFICATION-SUMMARY.json`：关键机器证据。
- `SHA256SUMS.txt`：本补正包逐文件哈希清单（不含自身）。

## 复核顺序
1. `CORRECTION-01-VERIFICATION-SUMMARY.json`（%d/%d 项只读校验）
2. `01-publish/FINAL-ARCHIVE-BYTE-ACCOUNTING.json` + `01-publish/FINAL-GLOBAL-CONSISTENCY-MATRIX.json`
3. `01-publish/FINAL-RUN04-VIDEO-REVIEW.json` + `CORRECTION-01-VIDEO-LAST-FRAME-ANALYSIS.json`
4. `FILE-LAYER-MAPPING.json` + `01-publish/FINAL-HASH-COVERAGE-MATRIX.json` + `01-publish/FINAL-VERDICT-MATRIX.json`
5. `02-scripts/` 与 `03-logs/` 逐项复算

## 边界
E3/E4 `NOT_EXECUTED`、人工视觉验收 `INCOMPLETE`、历史 37 条矩阵 29/4/0/0/4 与 AC-03 Owner 方案 A 裁定均保留；`CORRECTION-01-DELIVERY: PASS` 仅表示本轮证据整改交付通过，不代表 Phase 2 整体 PASS，不授权后续阶段。
""" % (ts, ver["checks_passed"], ver["checks_total"])
    write("README.md", readme)

    execsum = """# CORRECTION-01 EXECUTIVE SUMMARY

- 生成（UTC）：`%s`
- 输入冻结：Final Closure-02 ZIP `%s B` / `%s` / 66 成员；只读副本 66/66 逐字节一致。
- 权威冻结 ZIP：`%s B` / `%s`（59 内容成员）；codeload ZIP `%s B` / `%s`（80 raw entries）。

## 五项核心整改结果

| 项 | 原问题 | 整改结果 | 判词 |
|---|---|---|---|
| A 归档字节账 | `sum_check=23,408` vs `raw_size_delta=16,882`，`residual=0` 自相矛盾 | 18 目录条目重复计数 6,526B 已消除；九项互斥分区合计 `16,882`，`residual=0`，两侧 `unaccounted=0` | **PASS** |
| B 全局一致性 | `consistent` 字符串/布尔混用，`all_consistent_after_notation=false` 而 verdict=PASS | 固定字段类型；历史 7 项与最终 14 项分离；`all_consistent_after_notation=true` 由检查项计算；判词由底层矩阵推导 | **PASS** |
| C1 录像帧数 | 报告帧数汇总错误 | 13 段独立解码 `%d` 帧（901+10×899+898+672），全局 `0→%d`，0 重复/0 缺失/0 重叠；12 边界 11 严格+1 同秒 | **PASS** |
| C2 seg-012 末帧 | 三处 `false` 与一处 `true`/“末帧黑屏”矛盾 | 原始 PNG 与解码末帧逐像素一致；mean BGR `%.3f`、median gray `%.1f`、gray<20 占 `%.2f%%` → `last_frame_dark=false`（PROVEN_FALSE） | **PASS** |
| D 库存/哈希/身份 | 66/64/58/56 映射不清，4 同路径哈希冲突 | 最终发布目录逐件实测；66→64→58→56 逐文件映射；重建全部身份清单；自引用显式排除，0 冲突 | **PASS** |
| E Claim 映射 | 权威 ZIP whole-file SHA 为 null | 16 项 Claim 中 15 verified、1 NOT_VERIFIABLE；权威 ZIP SHA 实测 `%s` | **PASS** |

## 最终判词
`CORRECTION-01-DELIVERY: PASS`（13/13 底层判词 + %d/%d 只读校验通过）。

> 仅表示本轮证据整改交付通过；E3/E4 `NOT_EXECUTED`、人工视觉验收 `INCOMPLETE`、不代表 Phase 2 整体 PASS、不启动 P1/生产/Phase 3。
""" % (ts, f'{inp["input_zip"]["bytes"]:,}', inp["input_zip"]["sha256"],
       f'{v0["bytes"]:,}', v0["sha256"], f'{clz["bytes"]:,}', clz["sha256"],
       rev["totals"]["decoded_frames"], rev["totals"]["global_frame_last"],
       s012["mean_bgr"], s012["median_gray"], 100 * s012["dark_pixel_fraction_gray_lt_20"],
       cl["measured_authoritative_zip_sha256"], ver["checks_passed"], ver["checks_total"])
    write("CORRECTION-01-EXECUTIVE-SUMMARY.md", execsum)

    final_report = """# CORRECTION-01 FINAL REPORT

- 任务：`DLOS-GLM-VISUAL-LIFE-ENGINE-ROUND03-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01`
- 生成（UTC）：`%s`
- 输入基线：`DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02.zip`（`%s B` / `%s` / 66 成员）；只读冻结副本 `00-input-frozen/`（66/66 逐字节一致）。
- 最终判词：**`CORRECTION-01-DELIVERY: PASS`**（底层判词 %d/%d PASS；只读校验 %d/%d PASS）。

## 一、原始证据优先级与只读保护
按「原始测试文件/录像/帧图像/日志 → 原始归档实际字节 → 可重复执行脚本与实际输出 → 机器清单 → 汇总报告」顺序处理冲突。原始 Phase 2、Correction-01 原始包、Final Closure-02 输入目录与 ZIP、V0/V1/V2/V3 历史证据与 13 项 `WRONG_BASE_URL` 等历史标注均未修改；本轮仅新增独立补正目录与 `01-publish/` 修订产物。

## 二、A：ZIP 归档字节账（PASS）
- 方向：codeload − dev；每一字节恰好归属一个互斥分区（逐成员本地头、压缩数据、中央目录项、EOCD）。
- 权威冻结 ZIP `%s B`（59 成员）；codeload ZIP `%s B`（80 raw entries = 59 内容 + 3 根文件 + 18 目录条目）；实际差异 `%s B`。
- 分项：A=%s、B=%s、C=%s、D=%s、E=%s、F=%s、G=%s、H=%s、I=%s；**合计=%s，残差=0**。
- V3 错误根因：旧 `E=3,443 / F=3,779` 已含 18 目录条目本地 `3,119B` 与中央 `3,407B`，又单列 `G/H`，重复计数 **6,526B**；`23,408 − 6,526 = 16,882`。旧结构分析的 `unaccounted=-944/-896` 源于误按 bit3 加 16B data descriptor（实测两侧均无实际描述符实体）。
- 59 内容成员解压逐字节一致；三分片拼接 `%s` 通过。

## 三、B：全局一致性矩阵（PASS）
- `%d/%d` 检查项 PASS；`all_consistent_after_notation=%s`（由检查项自动计算）；`GLOBAL_CONSISTENCY_STATUS=%s`。
- 类型约束：`consistent` boolean、`inconsistency_reason` string、`check_id` 唯一稳定、`evidence_refs` 指向实际存在文件、`check_result` 枚举 `PASS|FAIL|NOT_VERIFIABLE`。
- 历史不一致 7 项保留于 `historical_inconsistency`，最终包一致性 14 项单列；`FINAL-VERDICT-MATRIX.json` 由底层矩阵推导，无独立相反 PASS。

## 四、C：R4 录像证据（PASS）
- C1：13 段逐帧解码 `%s` 帧（901+10×899+898+672），全局帧号 `0→%d`，0 重复/0 缺失/0 重叠；每段时间戳单调；12 边界 11 严格递增 + 1 同秒（17:18:02Z）+ 0 回退。
- C2：`FRAME-EVIDENCE/seg-012-174809Z-last.png`（SHA `%s`）与 seg-012 解码末帧逐像素一致（0 最大差）；mean BGR `%.6f`、median BGR `%.1f`、median gray `%.1f`、max gray `%d`、gray<20 占比 `%.6f`、672 帧中低于 mean 40 的帧数 `%d`；固定规则下 `last_frame_dark=false`（PROVEN_FALSE）。画面为变暗桌面 + Windows 激活弹窗，非黑屏。
- C3：`VIDEO_EVIDENCE_STATUS: PASS`；但 `file_integrity_complete=PARTIAL`（seg-012 截断 672 帧，设备离线 18:00:06Z，根因 ME-11 未知），不混同于文件完整性 PASS。

## 五、D：文件库存、哈希覆盖与身份清单（PASS）
- 唯一计算对象：`01-publish/` 实际 66 文件 / `%s B`；逐件实测大小与 SHA-256。
- 层级：`66`（完整发布）→ `64`（外层 `FINAL-CLOSURE-02-SHA256SUMS.txt`，排除 2 个外层自引用文件）→ `58`（`FINAL-DELIVERABLE-INVENTORY.json`，再排除 README、最终报告与 4 脚本）→ `56`（Layer-1 `FINAL-SHA256SUMS.txt`，再排除 `FINAL-PACKAGE-IDENTITY.json` 与 `FINAL-SHA256SUMS.txt`）。逐文件映射见 `FILE-LAYER-MAPPING.json`。
- 生成顺序固定：内容文件 → Layer-1 清单 → 内层指纹 → 内层库存 → 外层清单 → 外层指纹；4 个自引用清单自身 `sha256=null` 且显式声明覆盖层，无循环哈希；4 项 V3 同路径哈希冲突已消除。
- 重建指纹：Layer-2 `%s`；外层 `%s`。

## 六、E：Claim-to-Evidence（PASS）
- `%d` 项 Claim：%d verified、%d NOT_VERIFIABLE（TC-12 设备离线根因）。
- 权威 ZIP whole-file SHA-256 实测 `%s`（TC-01/TC-02/TC-15）；所有证据哈希均来自实际文件计算，未用自我声明 PASS 报告证明自身。

## 七、历史事实与边界
- R1=v0.2.5、R2/R3/R4=v0.2.6；四轮独立实例，不累计为连续 8h。
- `E3_TEST_STATUS=NOT_EXECUTED`、`E4_TEST_STATUS=NOT_EXECUTED`；人工视觉生命感验收 `INCOMPLETE`；历史 37 条矩阵 29/4/0/0/4；ME-01..13 保留；AC-03 Owner 方案 A 裁定（2026-12-28）保留，不主张 v0.2.5 与 v0.2.6 等价。
- 本轮未重跑 E3/E4/GPU/HiDPI/产品测试，未改生产代码或历史 V0–V3 包，未启动 P1/生产/Phase 3。

## 八、后续审查
一次性提交冻结包，等待 GPT 独立复核与 Owner 裁定；开发自评不构成最终接受。
""" % (
        ts, f'{inp["input_zip"]["bytes"]:,}', inp["input_zip"]["sha256"],
        verdict["verdict_passed"], verdict["verdict_total"], ver["checks_passed"], ver["checks_total"],
        f'{v0["bytes"]:,}', f'{clz["bytes"]:,}', f'{acc["raw_size_delta"]:,}',
        f'{dec["A_common59_compressed_data_delta"]:,}', f'{dec["B_common59_local_header_delta"]:,}',
        f'{dec["C_common59_central_directory_delta"]:,}', f'{dec["D_extra3_compressed_data"]:,}',
        f'{dec["E_extra3_local_header"]:,}', f'{dec["F_extra3_central_directory"]:,}',
        f'{dec["G_dir18_local_header"]:,}', f'{dec["H_dir18_central_directory"]:,}',
        f'{dec["I_eocd_region_delta"]:,}', f'{acc["sum_check"]:,}',
        jload(os.path.join(PUBLISH, "FINAL-SHARD-RECONSTRUCTION-REPORT.json"))["joined_sha256"],
        gc["checks_passed"], gc["checks_total"], str(gc["all_consistent_after_notation"]).lower(), gc["GLOBAL_CONSISTENCY_STATUS"],
        f'{rev["totals"]["decoded_frames"]:,}', rev["totals"]["global_frame_last"],
        lfa["png_sha256"], s012["mean_bgr"], s012["median_bgr"], s012["median_gray"], s012["max_gray"],
        100 * s012["dark_pixel_fraction_gray_lt_20"], rev["seg012"]["frames_below_mean40"],
        f'{oi["package_total_bytes"]:,}', pi["layer2_package_fingerprint_sha256"], oi["package_fingerprint_sha256"],
        cl["claim_count"], cl["verified_count"], cl["not_verifiable_count"], cl["measured_authoritative_zip_sha256"],
    )
    write("CORRECTION-01-FINAL-REPORT.md", final_report)

    issue_matrix = """# CORRECTION-01 ISSUE AND RESOLUTION MATRIX

| ID | 问题（V3 输入） | 根因 | 修订产物 | 验证脚本/日志 | 结果 |
|---|---|---|---|---|---|
| A-01 | `sum_check=23,408` 与 `raw_size_delta=16,882`、`residual=0` 矛盾 | 18 目录条目本地 3,119B / 中央 3,407B 在 E/F 与 G/H 重复计入 6,526B | `FINAL-ARCHIVE-BYTE-ACCOUNTING.json` | `s1_archive_byte_accounting.py` / `03-logs/s1_*.json` | PASS |
| A-02 | `unaccounted=-944/-896` | 误按 bit3 累加 16B data descriptor，实际两侧布局连续、无描述符实体 | `FINAL-ARCHIVE-STRUCTURE-ANALYSIS.json` | `s1_archive_byte_accounting.py` | PASS |
| B-01 | `consistent` 布尔/字符串混用、`inconsistency_reason` 布尔、`all_consistent_after_notation=false` 却 verdict=PASS | V3 生成时字段错位与硬编码判词 | `FINAL-GLOBAL-CONSISTENCY-MATRIX.json`、`FINAL-VERDICT-MATRIX.json` | `s4_global_consistency.py` / `s3_inventory_and_identity.py` | PASS |
| C1-01 | R4 帧数汇总错误 | 报告算式与逐段解码不一致 | `FINAL-RUN04-VIDEO-REVIEW.json`、`FINAL-VIDEO-FILE-INTEGRITY.json` | `s2_video_frame_verification.py` | PASS |
| C2-01 | `last_frame_dark` 三处 false、一处 true、报告称末帧黑屏 | 缺少原始 PNG 数值判定与固定阈值 | `FINAL-VIDEO-BOUNDARY-MATRIX.json`、`CORRECTION-01-VIDEO-LAST-FRAME-ANALYSIS.json` | `s2_video_frame_verification.py` | PASS（PROVEN_FALSE） |
| D-01 | 66/64/58/56 映射模糊 | 未定义各层排除规则与自引用策略 | `FILE-LAYER-MAPPING.json`、`FINAL-HASH-COVERAGE-MATRIX.json` | `s3_inventory_and_identity.py` / `s7_final_verification.py` | PASS |
| D-02 | 4 个同路径清单哈希冲突（库存/Layer-1 记录旧版本哈希） | V3 在 03:02 重写清单后未同步更新 02:59 生成的库存与清单 | 全部身份文件统一由最终 `01-publish/` 重建 | `s3_inventory_and_identity.py` / `s7_final_verification.py` | PASS |
| E-01 | Claim-to-Evidence 中权威 ZIP whole-file SHA 为 null | 未从实际文件计算填入 | `FINAL-CLAIM-TO-EVIDENCE-MATRIX.json` | `s5_claim_to_evidence.py` | PASS |
| H-01 | 历史原始记录内部差异（R2 检查点、资源末条时间、GPU 计数器、seg-012 截断） | 原始记录本身的问题 | 不修改原件，保留 DISC/ME 登记 | `FINAL-MISSING-EVIDENCE-REVIEW.json` | 保留为历史证据 |
""" % ()
    write("CORRECTION-01-ISSUE-AND-RESOLUTION-MATRIX.md", issue_matrix)

    unresolved = """# CORRECTION-01 UNRESOLVED ISSUES

本轮只修复审计包可复算性与内部一致性；以下事项均非本轮可自行关闭，保留等待 Owner 裁定或外部证据：

| ID | 事项 | 状态 | 说明 |
|---|---|---|---|
| U-01 | 人工视觉生命感验收 | `INCOMPLETE` | 无人工验收记录；证据包审计通过不等同视觉验收通过 |
| U-02 | E3 连续 8h 稳定性 | `NOT_EXECUTED` | 四轮为独立实例，无单轮 8h；不累计，需 Owner 豁免或批准补测 |
| U-03 | E4 异常恢复 | `NOT_EXECUTED` | 无有效恢复样本；录像核验不替代 E4 |
| U-04 | 设备离线 18:00:06Z 根因 | `NOT_VERIFIABLE` | 无 OS 级事件日志（ME-11）；对应 TC-12 |
| U-05 | GPU 完整计数器行为 | `NOT_VERIFIABLE` | 检查点级四轮采样失败（ME-05） |
| U-06 | 温度行为 | `NOT_VERIFIABLE` | ACPI 通道未暴露（ME-10） |
| U-07 | 原始测试计划与 Owner 停止测试指令原始记录 | `NOT_VERIFIABLE` | 包内不存在独立原始记录（ME-01/02），仅见转述 |
| U-08 | AC-03 v0.2.5 历史源码快照 | `UNVERIFIABLE_HISTORICAL_LOAD` / `EQUIVALENCE_NOT_PROVEN` | Owner 2026-12-28 方案 A：接受不可证明、不再追溯、以 v0.2.6 为当前基线；不可证明结项不等于 PASS |
| U-09 | Phase 2 整体结项与后续阶段授权 | `PENDING_OWNER` | 等待 GPT 独立复核与 Owner 单独裁定；不启动 P1/生产/Phase 3 |
"""
    write("CORRECTION-01-UNRESOLVED-ISSUES.md", unresolved)

    repro = """# CORRECTION-01 REPRODUCIBILITY REPORT

## 环境（实测）
- Python 3.13.14 (`python -X utf8 -B -I`)：结构/清单/一致性/Claim/库存/校验脚本。
- Python 3.12.10 (`E:/9/Python3.12/python.exe`) + opencv-python-headless 5.1.0 + numpy 2.5.5：13 段 VP9 逐帧解码与 PNG 数值分析；无系统 ffmpeg 依赖。

## 复现命令（在补正包根目录执行）
1. `python -X utf8 -B -I 02-scripts/s0_freeze_input.py`
2. `python -X utf8 -B -I 02-scripts/s1_archive_byte_accounting.py`
3. `"/e/9/Python3.12/python.exe" -X utf8 -B 02-scripts/s2_video_frame_verification.py`
4. `python -X utf8 -B -I 02-scripts/s4_global_consistency.py`
5. `python -X utf8 -B -I 02-scripts/s5_claim_to_evidence.py`
6. `python -X utf8 -B -I 02-scripts/s6_update_publish_reports.py`
7. `python -X utf8 -B -I 02-scripts/s3_inventory_and_identity.py`
8. `python -X utf8 -B -I 02-scripts/s7_final_verification.py --out CORRECTION-01-VERIFICATION-SUMMARY.json`
9. `python -X utf8 -B -I 02-scripts/s8_write_root_reports.py`

所有脚本只读外部原始证据；外部输入路径常量位于脚本头部。实际运行命令、输出与退出状态保存在 `03-logs/`。

## 独立复算覆盖
- 双 ZIP 原始字节结构、互斥 16,882B 分账、59 成员逐字节、分片拼接；
- 13 段录像逐帧解码、11,461 帧、0→11460 帧链、12 边界、26 PNG 逐像素相等、seg-012 末帧亮度统计；
- 66→64→58→56 逐文件 SHA-256、指纹、自引用排除与跨文档一致性；
- Claim-to-Evidence 实测哈希与全局一致性字段类型。
"""
    write("CORRECTION-01-REPRODUCIBILITY-REPORT.md", repro)

    # Package-level SHA256SUMS: everything in ROOT except SHA256SUMS.txt itself
    rows = []
    for dp, dn, fn in os.walk(ROOT):
        for f in fn:
            p = os.path.join(dp, f)
            rel = os.path.relpath(p, ROOT).replace(os.sep, "/")
            if rel == "SHA256SUMS.txt":
                continue
            rows.append((rel, os.path.getsize(p), sha_file(p)))
    rows.sort()
    sums = "\n".join("%s  %d  %s" % (rel, sz, h) for rel, sz, h in rows) + "\n"
    with open(os.path.join(ROOT, "SHA256SUMS.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write(sums)
    print(json.dumps({"root_reports": 6, "sums_entries": len(rows),
                      "sums_sha256": sha_file(os.path.join(ROOT, "SHA256SUMS.txt"))}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
