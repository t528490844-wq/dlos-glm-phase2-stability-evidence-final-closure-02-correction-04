# FINAL REPRODUCIBILITY REPORT（Correction-01 修订）

## 运行环境（实测）
- Python 3.12.10 (`E:/9/Python3.12/python.exe`)，opencv-python-headless 5.1.0，numpy 2.5.5；无系统 ffmpeg 依赖。
- 纯结构/清单脚本使用 `python -X utf8 -B -I`（Python 3.13.14 亦可）；录像解码脚本使用上述 Python 3.12。

## 独立复现步骤
1. 校验权威冻结 ZIP：`287604175 B`、SHA-256 `3cd36ba027bb1255b7e1eb5c057c0b6b7598e75fcd4cb565ed83cf0a65804e4f`、59 成员；codeload ZIP `287621057 B`、SHA-256 `35ffb5015b3538d782bd8624d241b0226277c65188d7e7b94e4154fd10c28684`、80 raw entries。
2. `python -X utf8 -B -I 02-scripts/s1_archive_byte_accounting.py`：输出 16,882B 九项互斥分账（sum_check=16,882，residual=0）。
3. `"/e/9/Python3.12/python.exe" -X utf8 -B 02-scripts/s2_video_frame_verification.py`：13 段逐帧解码，11,461 帧、0→11460、seg-012 末帧亮度统计与 PNG 逐像素比对。
4. `python -X utf8 -B -I 02-scripts/s4_global_consistency.py`：严格类型全局一致性矩阵。
5. `python -X utf8 -B -I 02-scripts/s5_claim_to_evidence.py`：实测 SHA-256 填入 Claim 矩阵。
6. `python -X utf8 -B -I 02-scripts/s3_inventory_and_identity.py`：最终发布目录递归库存、66→64→58→56 映射、全部身份清单与 Verdict Matrix。
7. `python -X utf8 -B -I 02-scripts/s7_final_verification.py`：全量只读校验入口。

## 历史两次独立解码
V1 原始 GLM 审计与 V3 Final-02 复算的帧数、边界、分账残差与 V4 本轮结果一致；V4 新增 PNG 逐像素比对与末帧数值判定。
