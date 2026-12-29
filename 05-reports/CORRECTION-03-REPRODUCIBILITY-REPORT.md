# DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-03

- 最终判词：**`CORRECTION-03-DELIVERY: PASS`**（仅表示验证工具可移植性与独立复现通过；不代表 Phase 2 整体 PASS）
- 唯一输入基线：Correction-02（404 文件 / 73038637 bytes；ZIP `32,561,638 B` / `45c96d6d5ecc23623a60fc105d32b7818cf2ce0eabe2bf5641896718096c4ec1`）
- 独立副本测试：`D:/DLOS-REPRO-TEST/Correction-03`；测试总数 11，通过 11；新旧结果比较 PASS（25 项全一致）
- Correction-02 历史验证结果保持不变：177 发布文件 / 36,377,175 bytes；ZIP 177 成员；25/25 强制状态 PASS
- 历史边界：E3/E4 `NOT_EXECUTED`；人工视觉验收 `INCOMPLETE`；设备离线根因 `NOT_VERIFIABLE`；AC-03 Owner 方案 A 不变；不启动 P1/生产/Phase 3。

## 1. 原版本（Correction-02）绝对路径问题
Correction-02 `02-scripts/run_all_verifications.py` 及 p0–p8 将 `DESK` 硬编码为原执行机用户桌面绝对路径，并写死`DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-02` 目录名与固定 ZIP 路径。该版本不具备跨机器可移植性，独立审查方须手工修改源码路径。**不再宣称 Correction-02 原始工具具备完全可移植性。**

## 2. 本轮修复与自动定位机制
新增 `02-scripts/portable_paths.py`；所有脚本以 `Path(__file__).resolve().parent.parent` 定位项目根目录，不依赖 CWD、HOME、桌面目录、用户名或盘符。

## 3. 命令行参数与解析规则
| 参数 | 用途 | 相对路径解析基准 | 默认值 |
|---|---|---|---|
| `--root` | 项目根目录 | 当前工作目录 | `Path(__file__).resolve().parent.parent` |
| `--publish-dir` | 权威发布目录 | `--root` | `<root>/01-publish` |
| `--archive` | 待验证 ZIP | `--root` | `<root>/FINAL-ARCHIVE.zip` / `<root>/<root-name>.zip` / `<root>/00-input-frozen/` 内唯一 ZIP |
| `--output-dir` | 验证日志输出目录 | `--root` | `<root>/03-logs` |

## 4. 运行环境与依赖
- Python `3.13.14`（仅标准库）；无第三方依赖；时间格式 UTC ISO-8601。
- 支持 Windows / POSIX 等提供 `pathlib` 与 `zipfile` 的环境。

## 5. 标准运行命令
```bash
python -X utf8 -B -I 02-scripts/run_all_verifications.py
```

## 6. 独立副本运行命令
```bash
python -X utf8 -B -I <独立副本>/02-scripts/run_all_verifications.py --root <独立副本> --publish-dir <独立副本>/01-publish --archive <独立副本>/FINAL-ARCHIVE.zip --output-dir <独立副本>/03-logs/independent-run
```

## 7. 不同工作目录与错误路径测试结果（实际退出码）
| 测试 | 退出码 | 预期 |
|---|---:|---|
| `C1-DEFAULT-NO-ARGS` | 0 | 退出 0 |
| `C2-EXPLICIT-ARGS-INDEPENDENT-COPY` | 0 | 退出 0 |
| `C4-CWD-PROJECT-ROOT` | 0 | 退出 0 |
| `C4-CWD-EXTERNAL-TEMP` | 0 | 退出 0 |
| `C4-CWD-OTHER-DISK` | 0 | 退出 0 |
| `C3-ERR-MISSING-ZIP` | 2 | 非零退出 + 明确错误 |
| `C3-ERR-MISSING-PUBLISH` | 2 | 非零退出 + 明确错误 |
| `C3-ERR-INVALID-ROOT` | 2 | 非零退出 + 明确错误 |
| `C3-ERR-UNWRITABLE-OUTPUT` | 2 | 非零退出 + 明确错误 |
| `C3-ERR-INPUT-OUTPUT-OVERLAP` | 2 | 非零退出 + 明确错误 |
| `C3-ERR-FROZEN-OVERLAP` | 2 | 非零退出 + 明确错误 |

## 8. 新旧结果比较
`PASS`：25 项全一致，差异 0 项。

## 9. 当前仍存在的限制
- `DEPLOYMENT_IDENTITY_STATUS` 在总入口中读取 `03-logs/FINAL-DEPLOYMENT-VERIFICATION-LOG.json`（Correction-02 历史部署核验记录）；Correction-03 本轮公网部署核验见 `06-repro-tests/FINAL-DEPLOYMENT-VERIFICATION-LOG.json`。独立离线副本不重新发起 HTTPS 请求；如需重新核验公网部署，须另行提供可访问 URL 与凭据。
- `ARCHIVE_CRC_STATUS` 等历史逐件解压状态取自交付的 `FINAL-ARCHIVE-VERIFICATION-LOG.json`，同时入口对实际 ZIP 重新计算 SHA-256、大小、成员与 CRC/testzip；独立完整解压逐件比对可运行 `python -X utf8 -B -I 02-scripts/p4_verify_archive.py`。
- E3/E4 `NOT_EXECUTED`、人工视觉验收 `INCOMPLETE` 等历史测试状态不在本轮范围。
