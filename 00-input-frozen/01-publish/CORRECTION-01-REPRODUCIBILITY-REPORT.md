# CORRECTION-01 REPRODUCIBILITY REPORT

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

## Correction-02 身份链说明（只读口径）

- 本文件为 Correction-02 唯一权威发布目录 `01-publish/` 的内容；历史 Correction-01 证据结论原样保留。
- `CORRECTION-01-ARCHIVE-IDENTITY.json` 对自身哈希字段显式置 `null`（`self_reference=true`），不再记录自身旧版本哈希；`SHA256SUMS.txt` 排除自身与身份清单，逐件覆盖其余 175 文件。
- 最终发布目录全部 177 文件的逐件 SHA-256 由 ZIP 外部 `04-external-identity/FINAL-PUBLISH-MANIFEST.json` 完整覆盖。
- 最终 ZIP 的整体大小与 SHA-256 仅由 ZIP 外部 `04-external-identity/FINAL-ARCHIVE-IDENTITY.json` 与 `FINAL-ARCHIVE-SHA256.txt` 记录，不写入 ZIP 内部，避免循环哈希。
- `E3_E4_STATUS_REVIEW` 仅是对 `E3_TEST_STATUS=NOT_EXECUTED`、`E4_TEST_STATUS=NOT_EXECUTED` 状态记录的审查判词，绝不代表 E3/E4 测试 PASS；人工视觉验收仍为 `INCOMPLETE`。
