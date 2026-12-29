# Correction-04 问题与解决矩阵

| 编号 | 问题 | 处置 | 证据 |
|---|---|---|---|
| C4-I-01 | 668 vs 664 文件数差 | 逐项查明为严格 DAG 后生成的 4 个身份/清单文件，全部纳入 | `CORRECTION-04-INPUT-DIFFERENCE-ANALYSIS.md/.json` |
| C4-I-02 | 214,135 bytes 差 | 4 文件字节和 = 214,135，零残差 | `CORRECTION-03-LOCAL-INPUT-MANIFEST.json`、`CORRECTION-03-UPLOADED-ZIP-MANIFEST.json` |
| C4-I-03 | 上传 ZIP 缺 C3 交付摘要与 C3 外层身份 | 逐字节纳入桌面外部 2 文件 | `CORRECTION-04-INPUT-DIFFERENCE-ANALYSIS.md` |
| C4-I-04 | C2 内部身份文件与外层身份混用 | 建立 Correction-04 独立外部身份 JSON 与 sidecar，明确隔离 | `CORRECTION-04-EXTERNAL-ARCHIVE-IDENTITY.json`（ZIP 外部） |
| C4-I-05 | 668/664/177/86 数字混用 | 按统计范围分别声明，不合并 | `CORRECTION-04-VERIFICATION-SUMMARY.json` |
