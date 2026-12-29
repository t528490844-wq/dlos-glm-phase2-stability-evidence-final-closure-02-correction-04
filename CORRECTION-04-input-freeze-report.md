# Correction-03 输入冻结报告（Correction-04 前置基线）

- 生成时间（UTC）：2026-12-29T10:30:07.132924+00:00
- 脚本：c4_p0_freeze_inputs.py/1.0

## 输入 A：Correction-03 原始工作目录

- 路径：`C:\Users\SHAONVDEMENG\Desktop\DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-03`
- 实际文件数：668
- 实际总字节：142680401
- 声明值：668 文件 / 142,680,401 bytes（一致）
- 符号链接：0；空目录：0
- 路径检查：{"duplicate_paths": [], "case_conflicts": [], "unsafe_paths": []}

## 输入 B：GPT 实际收到的 Correction-03 上传 ZIP

- 路径：`C:\Users\SHAONVDEMENG\Desktop\DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-03.zip`
- 实际字节：130508759；SHA-256：`eb693ec404dc55f3775cac8e2a42e5e40942bbea88bda2e481fb3e6b4669654c`
- 实际文件成员：664；目录项：0
- 解压总字节：142466266
- `testzip()`：None；CRC 全通过：True
- 路径检查：{"duplicate_paths": [], "case_conflicts": [], "unsafe_paths": []}

## 初步差异（规范化相对路径为主键）

- 数量差：4；字节差：214135
- 仅存在于本地目录：["06-repro-tests/CORRECTION-03-ARCHIVE-IDENTITY.json", "06-repro-tests/FINAL-ARCHIVE-MEMBER-LIST.txt", "06-repro-tests/FINAL-ARCHIVE-SHA256.txt", "06-repro-tests/FINAL-DIRECTORY-INVENTORY.json"]
- 仅存在于 ZIP：[]
- 同路径不同字节：[]
- 同名不同路径：["final-archive-member-list.txt", "final-archive-sha256.txt"]

## 桌面外部 C3 文件（不在目录与 ZIP 内）

[
 {
  "path": "C:\\Users\\SHAONVDEMENG\\Desktop\\CORRECTION-03-DELIVERY-SUMMARY.md",
  "bytes": 4822,
  "sha256": "d08fe15b8fc0db8c490e1bcaee4c91a0e27f3bd7febd1e592e91c13c31e9632d"
 },
 {
  "path": "C:\\Users\\SHAONVDEMENG\\Desktop\\CORRECTION-03-EXTERNAL-ARCHIVE-IDENTITY.json",
  "bytes": 2141,
  "sha256": "9d45aa8cc38409d1d6576bc37270f5b7c0cd58b46043565d55c653d56a1b540f"
 }
]
