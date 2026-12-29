# DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-03

- 最终判词：**`CORRECTION-03-DELIVERY: PASS`**（仅表示验证工具可移植性与独立复现通过；不代表 Phase 2 整体 PASS）
- 唯一输入基线：Correction-02（404 文件 / 73038637 bytes；ZIP `32,561,638 B` / `45c96d6d5ecc23623a60fc105d32b7818cf2ce0eabe2bf5641896718096c4ec1`）
- 独立副本测试：`D:/DLOS-REPRO-TEST/Correction-03`；测试总数 11，通过 11；新旧结果比较 PASS（25 项全一致）
- Correction-02 历史验证结果保持不变：177 发布文件 / 36,377,175 bytes；ZIP 177 成员；25/25 强制状态 PASS
- 历史边界：E3/E4 `NOT_EXECUTED`；人工视觉验收 `INCOMPLETE`；设备离线根因 `NOT_VERIFIABLE`；AC-03 Owner 方案 A 不变；不启动 P1/生产/Phase 3。

## 路径解析机制
- `SCRIPT_DIR = Path(__file__).resolve().parent`；`DEFAULT_PROJECT_ROOT = SCRIPT_DIR.parent`。
- 相对 `--root` 以当前工作目录为基准；相对 `--publish-dir` / `--archive` / `--output-dir` 统一以 `--root` 为基准。
- 默认发布目录 `<root>/01-publish`；默认输出 `<root>/03-logs`；默认 ZIP `<root>/FINAL-ARCHIVE.zip` 或 `<root>/<root-name>.zip` 或 `<root>/00-input-frozen/` 内唯一 `.zip`。
- 无硬编码用户名、桌面目录、盘符或固定源目录；缺失必要输入给出可读错误并返回非零退出码。

## 测试执行明细（实际退出码）
| 测试 | 退出码 | 符合预期 |
|---|---:|---|
| `C1-DEFAULT-NO-ARGS` | 0 | PASS |
| `C2-EXPLICIT-ARGS-INDEPENDENT-COPY` | 0 | PASS |
| `C4-CWD-PROJECT-ROOT` | 0 | PASS |
| `C4-CWD-EXTERNAL-TEMP` | 0 | PASS |
| `C4-CWD-OTHER-DISK` | 0 | PASS |
| `C3-ERR-MISSING-ZIP` | 2 | PASS |
| `C3-ERR-MISSING-PUBLISH` | 2 | PASS |
| `C3-ERR-INVALID-ROOT` | 2 | PASS |
| `C3-ERR-UNWRITABLE-OUTPUT` | 2 | PASS |
| `C3-ERR-INPUT-OUTPUT-OVERLAP` | 2 | PASS |
| `C3-ERR-FROZEN-OVERLAP` | 2 | PASS |

## 新旧比较
比较字段共 25 项，差异 0 项；详见 `06-repro-tests/OLD-NEW-COMPARISON.json`。

## 边界
Correction-02 原始目录、ZIP、哈希清单与全部历史证据均未修改。等待 GPT 独立复核与 Owner 裁定。
