# 依赖说明

- 运行时：Python 3.x 标准库（已实测 3.13.14 / win32，以及 Python 3.12.10 + OpenCV 5.1.0 + NumPy 2.5.5 仅用于历史录像解码，本轮不重跑）。
- 第三方依赖：无（所有 C4 验证脚本仅使用 `argparse`、`hashlib`、`json`、`os`、`pathlib`、`sys`、`zipfile`、`urllib` 等标准库）。
- 路径解析：`07-correction-04/scripts/portable_paths.py` 与 `02-scripts/portable_paths.py`，基于 `Path(__file__).resolve().parent.parent` 自动定位项目根。
- 网络：仅部署/部署核验脚本需要 GitHub HTTPS 访问与 git 凭据；离线验证脚本不访问网络。
