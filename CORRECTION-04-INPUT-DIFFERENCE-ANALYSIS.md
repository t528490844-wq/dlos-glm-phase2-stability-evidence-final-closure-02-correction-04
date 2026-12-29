# Correction-04 输入差异调查（4 文件 / 214,135 bytes）

- 生成时间（UTC）：2026-12-29T10:30:49.685191+00:00
- 脚本：c4_p1_difference_analysis.py/1.0
- 判词：`PASS`（全部差异逐项可解释，无 `NOT_VERIFIABLE` 项）

## 1. 输入实测基线

| 对象 | 实测值 | 与声明对比 |
|---|---|---|
| C3 本地目录 | 668 文件 / 142,680,401 bytes | 一致 |
| 上传 C3 ZIP | 130,508,759 bytes / `eb693ec404dc55f3775cac8e2a42e5e40942bbea88bda2e481fb3e6b4669654c` | 一致 |
| 上传 ZIP 解压 | 664 文件成员 / 142,466,266 bytes / 目录项 0 | 一致 |
| 数量差 | 668 − 664 = 4 | 已解释 |
| 字节差 | 142,680,401 − 142,466,266 = 214,135 bytes | 已解释 |

路径检查：本地与 ZIP 均无重复路径、无大小写冲突、无不安全路径、无符号链接、无空目录；`testzip()=None`、CRC 全通过。

## 2. 4 个差异文件逐项分析

| 路径 | 字节 | SHA-256 | 分类 |
|---|---:|---|---|
| `06-repro-tests/CORRECTION-03-ARCHIVE-IDENTITY.json` | 1438 | `9e8109306179e1d5452b3a9ee53f5014a035521b36181f4f8dd6612263958974` | A_MUST_INCLUDE |
| `06-repro-tests/FINAL-ARCHIVE-MEMBER-LIST.txt` | 90018 | `4be8295308beae50887843d54a73055e6c7307d4f79b93757596dc4ea73dbbcd` | A_MUST_INCLUDE |
| `06-repro-tests/FINAL-ARCHIVE-SHA256.txt` | 147 | `fbc4b2cc8cdf912ac280657483f736b511aeae4ba2a6939d3d104b8ccc6fe554` | A_MUST_INCLUDE |
| `06-repro-tests/FINAL-DIRECTORY-INVENTORY.json` | 122532 | `5fb142629161ca70e9fa0658722d10ac940f3092a07d2b675e53206cb5a7c601` | A_MUST_INCLUDE |

四项合计：214135 bytes，与 214,135 bytes 差额完全相等；零残差。

### 逐项成因与处置

- `06-repro-tests/CORRECTION-03-ARCHIVE-IDENTITY.json`（1438 bytes）：c3_p3_build_archive.py/1.1-strict-dag 在 ZIP 构建完成后写入的 Correction-03 外层归档身份文件；用于记录 ZIP 大小、SHA-256、成员数、sidecar SHA 与严格 DAG 声明。为严格 DAG 避免 ZIP 内写入自身整包哈希，故构建前被排除。
  - 旧 ZIP 未包含原因：Strict DAG: written after ZIP build so that ZIP internal files never contain the whole-ZIP SHA-256 or a stale self-hash.
  - 最终处置：纳入 Correction-04 正式发布集合；由 Correction-04 外部 sidecar 与外部身份 JSON 单独记录 Correction-04 最终 ZIP 身份，不混用 Correction-03/Correction-02 身份。

- `06-repro-tests/FINAL-ARCHIVE-MEMBER-LIST.txt`（90018 bytes）：c3_p3_build_archive.py/1.1-strict-dag 构建后生成的 664 成员逐件清单（path  bytes  sha256）；生成时依赖最终 ZIP 的 SHA-256 头部，故不能先于 ZIP 构建。
  - 旧 ZIP 未包含原因：Strict DAG: written after ZIP build so that ZIP internal files never contain the whole-ZIP SHA-256 or a stale self-hash.
  - 最终处置：纳入 Correction-04 正式发布集合；由 Correction-04 外部 sidecar 与外部身份 JSON 单独记录 Correction-04 最终 ZIP 身份，不混用 Correction-03/Correction-02 身份。

- `06-repro-tests/FINAL-ARCHIVE-SHA256.txt`（147 bytes）：c3_p3_build_archive.py/1.1-strict-dag 构建后写入的 Correction-03 外层 ZIP sidecar（含真实 ZIP SHA-256）。
  - 旧 ZIP 未包含原因：Strict DAG: written after ZIP build so that ZIP internal files never contain the whole-ZIP SHA-256 or a stale self-hash.
  - 最终处置：纳入 Correction-04 正式发布集合；由 Correction-04 外部 sidecar 与外部身份 JSON 单独记录 Correction-04 最终 ZIP 身份，不混用 Correction-03/Correction-02 身份。

- `06-repro-tests/FINAL-DIRECTORY-INVENTORY.json`（122532 bytes）：c3_p3_build_archive.py/1.1-strict-dag 构建后写入的 664 文件逐件 SHA-256 最终目录清单；其生成在 ZIP 构建之后，不属于当时冻结的归档输入。
  - 旧 ZIP 未包含原因：Strict DAG: written after ZIP build so that ZIP internal files never contain the whole-ZIP SHA-256 or a stale self-hash.
  - 最终处置：纳入 Correction-04 正式发布集合；由 Correction-04 外部 sidecar 与外部身份 JSON 单独记录 Correction-04 最终 ZIP 身份，不混用 Correction-03/Correction-02 身份。

## 3. 其他差异集合

- 仅存在于 ZIP：0；同路径不同字节：0。
- 同名不同路径：2 组，均分别记录未合并：

  - `final-archive-member-list.txt`：本地 ["00-input-frozen/04-external-identity/FINAL-ARCHIVE-MEMBER-LIST.txt", "04-external-identity/FINAL-ARCHIVE-MEMBER-LIST.txt", "06-repro-tests/FINAL-ARCHIVE-MEMBER-LIST.txt"]；ZIP ["00-input-frozen/04-external-identity/FINAL-ARCHIVE-MEMBER-LIST.txt", "04-external-identity/FINAL-ARCHIVE-MEMBER-LIST.txt"]。仅文件名相同、路径不同；分别记录，不合并。04-external-identity/ 与 00-input-frozen/04-external-identity/ 下同名文件记录的是 Correction-02 内部归档身份，不得与 06-repro-tests/ 下 Correction-03 外层身份混用。
  - `final-archive-sha256.txt`：本地 ["00-input-frozen/04-external-identity/FINAL-ARCHIVE-SHA256.txt", "04-external-identity/FINAL-ARCHIVE-SHA256.txt", "06-repro-tests/FINAL-ARCHIVE-SHA256.txt"]；ZIP ["00-input-frozen/04-external-identity/FINAL-ARCHIVE-SHA256.txt", "04-external-identity/FINAL-ARCHIVE-SHA256.txt"]。仅文件名相同、路径不同；分别记录，不合并。04-external-identity/ 与 00-input-frozen/04-external-identity/ 下同名文件记录的是 Correction-02 内部归档身份，不得与 06-repro-tests/ 下 Correction-03 外层身份混用。

## 4. GPT 指出上传 ZIP 缺失的桌面外部文件

| 路径 | 字节 | SHA-256 |
|---|---:|---|
| `C:\Users\SHAONVDEMENG\Desktop\CORRECTION-03-DELIVERY-SUMMARY.md` | 4822 | `d08fe15b8fc0db8c490e1bcaee4c91a0e27f3bd7febd1e592e91c13c31e9632d` |
| `C:\Users\SHAONVDEMENG\Desktop\CORRECTION-03-EXTERNAL-ARCHIVE-IDENTITY.json` | 2141 | `9d45aa8cc38409d1d6576bc37270f5b7c0cd58b46043565d55c653d56a1b540f` |

两者均位于桌面而非 C3 工作目录，故不参与 668/664 差额；本轮逐字节纳入正式发布集合。

## 5. 差异结论与权威集合定义

不是遗漏、重复或统计口径错误，而是 Correction-03 严格 DAG 构建顺序造成的预期差异：c3_p3_build_archive.py/1.1-strict-dag 先递归冻结目录并构建 664 成员 ZIP，随后才写入 4 个包含 ZIP 整包哈希/成员清单/目录清单的身份文件。因此本地目录为 668 文件 / 142,680,401 bytes，而上传 ZIP 为 664 成员 / 142,466,266 bytes，差额 214,135 bytes 恰等于这 4 个文件字节之和。

Correction-04 正式发布集合 = 上传 ZIP 的 664 个逐字节一致成员 + 4 个严格 DAG 后生成的 Correction-03 身份/清单文件 + 2 个桌面外部 Correction-03 文件（交付摘要与外部归档身份） + Correction-04 专属报告/身份/manifest/日志/验证工具。所有同名不同路径文件分别保留，Correction-02 内部身份与 Correction-03/Correction-04 外层身份严格隔离。

统计范围声明：668=C3 本地目录递归文件数；664=C3 上传 ZIP 文件成员数（目录项 0）；177=C2 原始发布目录文件数；86=C3 GitHub Pages 部署核验文件数；各数字统计范围不同，不得混用。Correction-04 自身各范围数量见 CORRECTION-04-VERIFICATION-SUMMARY.json。

## 6. 排除与待核验清单

- 排除文件：0（四项均为正式交付必需文件，全部纳入）。
- `NOT_VERIFIABLE`：0。
