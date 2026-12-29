# CORRECTION-01 UNRESOLVED ISSUES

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

## Correction-02 身份链说明（只读口径）

- 本文件为 Correction-02 唯一权威发布目录 `01-publish/` 的内容；历史 Correction-01 证据结论原样保留。
- `CORRECTION-01-ARCHIVE-IDENTITY.json` 对自身哈希字段显式置 `null`（`self_reference=true`），不再记录自身旧版本哈希；`SHA256SUMS.txt` 排除自身与身份清单，逐件覆盖其余 175 文件。
- 最终发布目录全部 177 文件的逐件 SHA-256 由 ZIP 外部 `04-external-identity/FINAL-PUBLISH-MANIFEST.json` 完整覆盖。
- 最终 ZIP 的整体大小与 SHA-256 仅由 ZIP 外部 `04-external-identity/FINAL-ARCHIVE-IDENTITY.json` 与 `FINAL-ARCHIVE-SHA256.txt` 记录，不写入 ZIP 内部，避免循环哈希。
- `E3_E4_STATUS_REVIEW` 仅是对 `E3_TEST_STATUS=NOT_EXECUTED`、`E4_TEST_STATUS=NOT_EXECUTED` 状态记录的审查判词，绝不代表 E3/E4 测试 PASS；人工视觉验收仍为 `INCOMPLETE`。
