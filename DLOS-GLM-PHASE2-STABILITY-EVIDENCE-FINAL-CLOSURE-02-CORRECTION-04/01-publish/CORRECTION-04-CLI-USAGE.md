# 命令行使用说明

## 标准总体验证入口（Correction-03 已审查，逐字节保留）
```bash
python -X utf8 -B -I 02-scripts/run_all_verifications.py
python -X utf8 -B -I 02-scripts/run_all_verifications.py --root <发布根目录> --publish-dir <发布目录> --archive <Correction-02原始ZIP> --output-dir <输出目录>
```

## Correction-04 归档与清单核验
```bash
python -X utf8 -B -I 07-correction-04/scripts/verify_publish_manifest.py --publish-dir <01-publish> --manifest <CORRECTION-04-FINAL-PUBLISH-MANIFEST.json>
python -X utf8 -B -I 07-correction-04/scripts/verify_final_archive.py --archive <外层ZIP> --manifest <CORRECTION-04-FINAL-PUBLISH-MANIFEST.json> --extract-dir <独立解压目录>
python -X utf8 -B -I 07-correction-04/scripts/verify_deployment.py --manifest <部署核验清单> --base-url <GitHub Pages URL>
```

相对 `--root` 以当前工作目录解析；相对 `--publish-dir` / `--archive` / `--output-dir` / `--extract-dir` 以项目根目录解析。不依赖原执行机用户名、桌面目录、盘符或临时路径。
