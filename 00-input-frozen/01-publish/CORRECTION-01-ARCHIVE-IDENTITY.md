# CORRECTION-02 权威发布目录归档身份（内部摘要）

- 唯一权威发布目录：`01-publish/`（177 文件，36377175 bytes）
- 最终 ZIP 成员路径：`01-publish/` 内相对路径，无额外前缀；成员数 177，ZIP 目录项 0
- 压缩：`ZIP_DEFLATED` (level 6)，按相对路径字典序写入，UTF-8 文件名标志置位
- 内部清单：`SHA256SUMS.txt`（175 条，排除自身与 `CORRECTION-01-ARCHIVE-IDENTITY.json`）
- 内部身份：`CORRECTION-01-ARCHIVE-IDENTITY.json`（177 条成员行，仅自身 `sha256=null` 显式自引用排除）
- 完整 177 文件逐件 SHA-256：ZIP 外部 `04-external-identity/FINAL-PUBLISH-MANIFEST.json`
- 最终 ZIP 整体大小与 SHA-256：ZIP 外部 `04-external-identity/FINAL-ARCHIVE-IDENTITY.json` 及 `FINAL-ARCHIVE-SHA256.txt`；ZIP 内部不记录自身整包 SHA-256，避免循环哈希
- E3/E4 状态分离：`E3_TEST_STATUS=NOT_EXECUTED`、`E4_TEST_STATUS=NOT_EXECUTED`、`E3_E4_STATUS_REVIEW=PASS`（仅审查状态记录，非测试 PASS）；人工视觉验收 `INCOMPLETE`

> 本摘要不含自身旧哈希；历史三个 ZIP 身份仅作为输入核对记录保存在 `03-logs/INPUT-ZIP-RECONCILIATION.json`。
