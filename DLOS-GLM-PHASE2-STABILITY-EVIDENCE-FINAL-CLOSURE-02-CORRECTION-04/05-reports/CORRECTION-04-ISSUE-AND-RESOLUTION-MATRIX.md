# Correction-04 问题与解决矩阵

| 编号 | 问题 | 结论 | 证据 |
|---|---|---|---|
| C4-I-01 | 668 vs 664 文件数差 | 4 个严格 DAG 后生成文件，全部纳入 | `CORRECTION-04-INPUT-DIFFERENCE-ANALYSIS.md` |
| C4-I-02 | 214,135 bytes 差 | 4 文件字节和 = 214,135，残差 0 | `CORRECTION-03-LOCAL-INPUT-MANIFEST.json` |
| C4-I-03 | ZIP 缺 C3 交付摘要与外层身份 | 2 个桌面外部文件逐字节纳入 | `CORRECTION-04-INPUT-DIFFERENCE-ANALYSIS.md` |
| C4-I-04 | C2 内部身份与外层身份混用 | C4 独立外部身份/sidecar，内部 stub 声明 self_reference | `CORRECTION-04-EXTERNAL-ARCHIVE-IDENTITY.json` |
| C4-I-05 | 668/664/177/86 数字混用 | 按统计范围分离列示 | `CORRECTION-04-VERIFICATION-SUMMARY.json` |
| C4-I-06 | 外层 ZIP >100 MB 无法通过 git blob 推送 | 以 GitHub Release 资产提供下载并逐件 SHA 核验 | `03-logs/deployment-verification.log` |
