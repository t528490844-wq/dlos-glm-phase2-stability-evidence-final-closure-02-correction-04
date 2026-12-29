# FINAL VALIDATION SCRIPTS

运行环境: Python 3.12 + opencv-python-headless（录像复算需要）。
脚本为只读核验；路径常量在文件头部，可按需改指本包解压目录。

- f1_archive_structure_accounting.py: 双 ZIP 结构解析+59 成员比对+16,882B 分账
- f2_video_decode_boundaries.py: 13 段录像逐帧解码+12 边界+seg-012
- f3_matrix_consistency_e34.py: 37 行矩阵逐 ID+ME 登记+E3/E4