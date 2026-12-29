# FINAL CLOSURE-02 · 最终审计报告（Correction-01 修订版）

- 任务链：`DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02` → `DLOS-GLM-VISUAL-LIFE-ENGINE-ROUND03-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01`
- 修订生成（UTC）：`2026-12-29T03:48:43.736859+00:00`
- 版本链：V0 冻结包 → V1 原始独立审计 → V2 Correction-01 → V3 Final Closure-02 → V4 本包（Correction-01 证据整改，历史 V0–V3 全部只读保留）

> 本修订版仅修复证据包的可复算性与内部一致性；E3/E4 保持 `NOT_EXECUTED`，人工视觉验收保持 `INCOMPLETE`；不代表 Phase 2 整体 PASS，不授权后续阶段。

## 问题 A：归档字节账（互斥分区，残差 0）

- 权威冻结 ZIP：`287604175 B` / `3cd36ba027bb1255b7e1eb5c057c0b6b7598e75fcd4cb565ed83cf0a65804e4f`（59 成员）；codeload ZIP：`287621057 B` / `35ffb5015b3538d782bd8624d241b0226277c65188d7e7b94e4154fd10c28684`（80 raw entries = 59 内容 + 3 根文件 + 18 目录条目）。
- 实际差异：`16,882 B`；九项互斥分区合计：`16,882 B`；未解释残差：`0`。
- 方向定义：codeload − dev；每一成员字节（本地头、压缩数据、中央目录项）与 EOCD 区恰好归属一个分项。

| 分项 | 定义 | 字节 |
|---|---|---:|
| A | 59 共同内容成员压缩数据差 | -3,560 |
| B | 59 共同内容成员本地头差 | 3,953 |
| C | 59 共同内容成员中央目录差 | 3,953 |
| D | 3 个仓库根文件压缩数据 | 5,274 |
| E | 3 个仓库根文件本地头 | 324 |
| F | 3 个仓库根文件中央目录 | 372 |
| G | 18 个目录条目本地头 | 3,119 |
| H | 18 个目录条目中央目录 | 3,407 |
| I | EOCD 区差（40B 注释） | 40 |
| **合计** | **互斥总和** | **16,882** |

- V3 错误定位：旧 `E=3,443 / F=3,779` 已包含 18 个目录条目本地 `3,119B` 与中央 `3,407B`，却又单列 `G/H`，重复计数 **6,526B**；`23,408 − 6,526 = 16,882`。修正后 `E=324, F=372`。
- 结构布局：两侧均连续无间隙、无 ZIP64、无实际 data descriptor 实体（bit3 置位但 CRC/大小在本地头直写），`unaccounted=0/0`。59 内容成员解压逐字节一致。

## 问题 B：全局一致性矩阵

- 底层检查：`14/14 PASS`，`all_consistent_after_notation=true`，`GLOBAL_CONSISTENCY_STATUS=PASS`。
- 字段类型固定：`consistent` 为 boolean、`inconsistency_reason` 为 string、`check_id` 稳定唯一、`evidence_refs` 指向实际存在文件、`check_result` 限定 `PASS|FAIL|NOT_VERIFIABLE`。
- 历史不一致（7 项）保留在 `historical_inconsistency` 中，最终包一致性单独记录于 `final_package_consistency`。最终判词矩阵由实际检查结果推导，不独立写入相反 PASS。

## 问题 C：录像证据

- 13 段逐帧解码：`901 + 10×899 + 898 + 672 = 11,461` 帧，全局帧号 `0→11460`，0 重复、0 缺失、0 重叠区间。
- 12 边界：`11` 严格递增 + `1` 同秒（17:18:02Z，帧号连续）+ 0 回退；`timestamps_non_decreasing=true`、`timestamps_strictly_increasing=false`。
- `FRAME-EVIDENCE/` 26 张 PNG 与 13 段解码首末帧 **26/26 逐像素一致**。
- **seg-012 末帧矛盾消解**：原始 `FRAME-EVIDENCE/seg-012-174809Z-last.png` 与解码末帧（672 帧 / 全局 #11460 / 17:59:20Z）逐像素相同；mean BGR `105.372883`、median gray `130.0`、max gray `254`、gray<20 占比 `1.9396%`、672 帧中低于 mean 40 的帧数 `0`。固定黑屏规则（mean_bgr<40 且 median_gray<40 且 gray<20 占比>0.5）下 **`last_frame_dark=false`（PROVEN_FALSE）**；画面为变暗桌面 + Windows 激活弹窗，不是黑屏。V3 中 `FINAL-VIDEO-BOUNDARY-MATRIX.json` 的 `true` 与报告“末帧黑屏”已更正。
- `video_decodable=true`，但 `file_integrity_complete=PARTIAL`（seg-012 截断，设备离线 18:00:06Z，根因未知 ME-11）。

## 问题 D：文件库存、哈希覆盖与身份清单

- 以最终实际发布目录 `01-publish/`（66 文件、逐件实测大小与 SHA-256）为唯一计算对象。
- 层级映射 `66→64→58→56`（`66 → 64 → 58 → 56`）：外层清单 64（排除 2 个外层自引用文件）；内层库存 58（再排除 README、最终报告与 4 个脚本）；Layer-1 56（再排除 `FINAL-PACKAGE-IDENTITY.json` 与 `FINAL-SHA256SUMS.txt`）。逐文件映射见 `FILE-LAYER-MAPPING.json`。
- 同路径哈希冲突 4 项由最终目录统一重算解决；所有清单遵循严格 DAG 生成顺序（判词→覆盖→库存→Layer-1→内层指纹→外层清单→外层指纹），自引用/后续 DAG 文件显式声明排除自身哈希，不存在循环哈希。

## 问题 E：Claim-to-Evidence

- `16` 项 Claim：`15` verified、`1 NOT_VERIFIABLE`（TC-12 设备离线根因，无 OS 日志）。权威 ZIP whole-file SHA-256 实测填入 `3cd36ba027bb1255b7e1eb5c057c0b6b7598e75fcd4cb565ed83cf0a65804e4f`。

## 历史事实锁定（未改变）

R1=v0.2.5、R2–R4=v0.2.6；四个独立实例；无单轮 8h；`E3_TEST_STATUS=NOT_EXECUTED`、`E4_TEST_STATUS=NOT_EXECUTED`；人工视觉验收 `INCOMPLETE`；37 条矩阵 29/4/0/0/4 逐 ID 保留；ME-01..13 全部披露；AC-03 Owner 方案 A 裁定（2026-12-28）保留，不主张 v0.2.5 与 v0.2.6 等价。
