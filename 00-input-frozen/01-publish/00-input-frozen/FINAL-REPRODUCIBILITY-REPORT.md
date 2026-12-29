# FINAL REPRODUCIBILITY REPORT

## 独立复现步骤（第三方可执行）
1. 下载权威冻结 ZIP（287,604,175B）并校验 SHA-256 `3cd36ba0…`。
2. `python FINAL-VALIDATION-SCRIPTS/f1_archive.py`：解析双 ZIP 结构、59 成员比对、16,882B 分账（残差 0）。
3. `python FINAL-VALIDATION-SCRIPTS/f2_video.py`：从 `input/08-stability/run-2026-12-27T14-46-57` 逐帧解码 13 段（需 opencv-python-headless），输出帧数/边界/黑屏帧。
4. `python FINAL-VALIDATION-SCRIPTS/f3_matrix.py`：逐 ID 解析 37 行矩阵。
5. 分片复验: 拼接 .part001-003 后 SHA-256 应为 `35ffb501…`。

## GLM 两次独立运行结果
- 第一次（原审计）与第二次（Final-02 复算）: 帧数 901/899×11/672、边界 11 严格+1 同秒、分账残差 0——完全一致。

## 环境依赖
Python 3.12 + opencv-python-headless；无 ffmpeg 依赖（OpenCV 自带后端）。