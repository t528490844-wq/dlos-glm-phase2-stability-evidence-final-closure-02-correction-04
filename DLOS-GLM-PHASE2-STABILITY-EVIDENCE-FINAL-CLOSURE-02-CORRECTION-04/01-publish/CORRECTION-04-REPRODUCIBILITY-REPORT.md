# Correction-04 可复现性报告

Correction-03 已审查的路径可移植性成果全部逐字节保留：`02-scripts/run_all_verifications.py`、`02-scripts/portable_paths.py`、`p0`–`p8` 与 `p4_verify_archive.py`。

标准命令：
```bash
python -X utf8 -B -I 02-scripts/run_all_verifications.py
```
CLI：`--root`、`--publish-dir`、`--archive`、`--output-dir`；相对 `--root` 以 CWD 解析，其余以 `--root` 解析。

从 Correction-04 最终 ZIP 解压的独立副本中执行的默认参数、显式参数、不同工作目录、错误路径、不安全归档、重复路径、清单缺失/多余与哈希不符测试的实际退出码与日志见外部 `07-correction-04/repro-tests/` 与 `CORRECTION-04-VERIFICATION-SUMMARY.json`。本轮不经由修改历史期望值制造一致。
