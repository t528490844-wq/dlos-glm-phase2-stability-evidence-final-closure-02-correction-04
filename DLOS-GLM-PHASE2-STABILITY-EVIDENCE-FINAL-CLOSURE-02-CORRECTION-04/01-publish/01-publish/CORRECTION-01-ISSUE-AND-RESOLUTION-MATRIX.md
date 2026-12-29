# CORRECTION-01 ISSUE AND RESOLUTION MATRIX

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

## Correction-02 身份链说明（只读口径）

- 本文件为 Correction-02 唯一权威发布目录 `01-publish/` 的内容；历史 Correction-01 证据结论原样保留。
- `CORRECTION-01-ARCHIVE-IDENTITY.json` 对自身哈希字段显式置 `null`（`self_reference=true`），不再记录自身旧版本哈希；`SHA256SUMS.txt` 排除自身与身份清单，逐件覆盖其余 175 文件。
- 最终发布目录全部 177 文件的逐件 SHA-256 由 ZIP 外部 `04-external-identity/FINAL-PUBLISH-MANIFEST.json` 完整覆盖。
- 最终 ZIP 的整体大小与 SHA-256 仅由 ZIP 外部 `04-external-identity/FINAL-ARCHIVE-IDENTITY.json` 与 `FINAL-ARCHIVE-SHA256.txt` 记录，不写入 ZIP 内部，避免循环哈希。
- `E3_E4_STATUS_REVIEW` 仅是对 `E3_TEST_STATUS=NOT_EXECUTED`、`E4_TEST_STATUS=NOT_EXECUTED` 状态记录的审查判词，绝不代表 E3/E4 测试 PASS；人工视觉验收仍为 `INCOMPLETE`。
