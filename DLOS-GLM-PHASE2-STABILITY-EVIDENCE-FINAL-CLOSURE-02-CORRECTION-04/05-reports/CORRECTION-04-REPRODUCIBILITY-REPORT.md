# Correction-04 可复现性报告

从最终 ZIP 解压至全新独立目录并执行：默认参数、显式 `--root`/`--publish-dir`/`--archive`/`--output-dir`、3 个不同工作目录、11 项错误路径（含不安全归档路径、重复成员路径、清单缺失/多余、SHA 不符的内存级负向自检）。

- 实际执行：21 项，通过 21 项，退出码与运行环境见 `06-repro-tests/REPRO-TEST-SUMMARY.json` 与 `03-logs/independent-reproduction.log`。
- 与 C3 已审查 25 键结果比较：PASS，差异 0 项。
- 关键基准：`PUBLISH_FILE_COUNT=177`、`PUBLISH_TOTAL_BYTES=36377175`、`ARCHIVE_FILE_SIZE=32561638`、`ARCHIVE_SHA256=45c96d6d5ecc23623a60fc105d32b7818cf2ce0eabe2bf5641896718096c4ec1`。
