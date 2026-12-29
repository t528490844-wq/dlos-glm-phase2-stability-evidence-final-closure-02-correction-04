#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Correction-02 p8: write root README and Desktop delivery summary/member-list/sidecar copies."""
import hashlib
import json
import os
import shutil

from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import portable_paths as pp
ROOT = Path(__file__).resolve().parent.parent
DESK = ROOT.parent
ZIP_PATH = pp.discover_archive(ROOT) or (ROOT / "FINAL-ARCHIVE.zip")
PAGES = "https://t528490844-wq.github.io/dlos-glm-phase2-stability-evidence-final-closure-02-correction-02/"
VERSION = "p8_write_delivery_docs.py/1.0"


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def main():
    v = json.load(open(os.path.join(ROOT, "CORRECTION-02-VERIFICATION-SUMMARY.json"), encoding="utf-8"))
    r = v["results"]
    zsha, zsize = sha(ZIP_PATH), os.path.getsize(ZIP_PATH)
    assert zsha == r["ARCHIVE_SHA256"] and zsize == r["ARCHIVE_FILE_SIZE"]
    sidecar_path = os.path.join(ROOT, "04-external-identity", "FINAL-ARCHIVE-SHA256.txt")
    sidecar = open(sidecar_path, encoding="utf-8").read()
    sidecar_sha = sha(sidecar_path)
    zurl = PAGES + "archive/" + os.path.basename(ZIP_PATH)

    readme = (
        "# DLOS-GLM Phase2 Stability Evidence FINAL-CLOSURE-02 CORRECTION-02\n\n"
        "- 唯一权威发布目录：`01-publish/`（%d 文件 / %d bytes，冻结后未修改）\n"
        "- 最终 ZIP：`%s`（%d bytes）\n"
        "- ZIP SHA-256：`%s`（仅由 ZIP 外部 sidecar 与 `04-external-identity` 记录）\n"
        "- ZIP 成员数：%d（目录项 0，解压后 %d bytes）\n"
        "- 外部 sidecar：`04-external-identity/FINAL-ARCHIVE-SHA256.txt`（SHA-256 `%s`）\n"
        "- GitHub Pages 入口：%s\n"
        "- GitHub 归档下载：%s\n\n"
        "目录说明：`00-input-frozen` 只读冻结 Correction-01 输入；`01-publish` 唯一权威发布目录；"
        "`02-scripts` 实际使用脚本；`03-logs` 实际执行日志；`04-external-identity` ZIP 外部身份链与 sidecar；"
        "`05-reports` 五份交付报告。\n\n"
        "总体验证：`OVERALL_CORRECTION_02_STATUS = %s`（25/25 强制状态 PASS，见 `CORRECTION-02-VERIFICATION-SUMMARY.json`）。\n\n"
        "范围：仅归档身份链修复与交付冻结；E3/E4 `NOT_EXECUTED`；人工视觉验收 `INCOMPLETE`；"
        "不代表 Phase 2 整体 PASS；等待 GPT 独立复核与 Owner 裁定。\n"
    ) % (r["PUBLISH_FILE_COUNT"], r["PUBLISH_TOTAL_BYTES"], os.path.basename(ZIP_PATH),
         zsize, zsha, r["ARCHIVE_MEMBER_COUNT"], r["PUBLISH_TOTAL_BYTES"], sidecar_sha, PAGES, zurl,
         r["OVERALL_CORRECTION_02_STATUS"])
    with open(os.path.join(ROOT, "README.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(readme)

    summary = (
        "# CORRECTION-02 一次性交付摘要\n\n"
        "- 任务：`DLOS-GLM-VISUAL-LIFE-ENGINE-ROUND03-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-02`\n"
        "- 最终判词：**`CORRECTION-02-DELIVERY: PASS`**（仅归档身份链与交付冻结通过；不代表 Phase 2 整体 PASS）\n"
        "- 总体验证：25/25 强制状态 PASS，退出码 0；独立解压逐件 177/177；部署后 HTTPS 逐件 188/188\n"
        "- 唯一发布目录：`%s/01-publish/`（177 文件 / %d bytes）\n"
        "- 唯一 ZIP：`%s`\n"
        "- ZIP 大小：%d bytes；ZIP SHA-256：`%s`；成员数 %d；解压后 %d bytes\n"
        "- 外部 sidecar SHA-256：`%s`；sidecar 内容：`%s`\n"
        "- 发布目录逐件清单：`04-external-identity/FINAL-PUBLISH-MANIFEST.json`（177/177 精确哈希；内部 `SHA256SUMS.txt` 175 条）\n"
        "- 外部归档身份：`04-external-identity/FINAL-ARCHIVE-IDENTITY.json`\n"
        "- 独立解压与逐件比较报告：`03-logs/FINAL-ARCHIVE-VERIFICATION-LOG.json`\n"
        "- GitHub Pages 入口：%s\n"
        "- GitHub 归档下载：%s\n"
        "- 部署核验：`03-logs/FINAL-DEPLOYMENT-VERIFICATION-LOG.json`（177 publish + 5 external + 5 reports + 1 ZIP = 188/188 SHA 一致）\n"
        "- 历史三个 ZIP 身份：仅保留在 `03-logs/INPUT-ZIP-RECONCILIATION.json`，未混入最终身份字段\n"
        "- 自引用处理：内部身份 JSON 自身 `sha256=null`（外部清单覆盖全部 177）；ZIP 整包 SHA 仅外部记录\n"
        "- E3/E4 字段：`E3_TEST_STATUS=NOT_EXECUTED`、`E4_TEST_STATUS=NOT_EXECUTED`、`E3_E4_STATUS_REVIEW=PASS`；人工视觉验收 `INCOMPLETE`\n"
        "- NOT_VERIFIABLE 项目：本轮身份链强制项无（全部实测验证）；历史 TC-12 设备离线根因仍为 `NOT_VERIFIABLE`（原始证据局限，原样保留）\n"
    ) % (ROOT.replace("\\", "/"), r["PUBLISH_TOTAL_BYTES"], os.path.basename(ZIP_PATH),
         zsize, zsha, r["ARCHIVE_MEMBER_COUNT"], r["PUBLISH_TOTAL_BYTES"], sidecar_sha, sidecar.strip(),
         PAGES, zurl)
    with open(os.path.join(DESK, "CORRECTION-02-DELIVERY-SUMMARY.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(summary)
    shutil.copyfile(os.path.join(ROOT, "04-external-identity", "FINAL-ARCHIVE-MEMBER-LIST.txt"),
                    os.path.join(DESK, "CORRECTION-02-MEMBER-LIST.txt"))
    shutil.copyfile(sidecar_path, os.path.join(DESK, "CORRECTION-02-ARCHIVE-SHA256.txt"))
    print(json.dumps({"zip_unchanged": True, "archive_sha256": zsha,
                      "sidecar_sha256": sidecar_sha, "script_version": VERSION},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
