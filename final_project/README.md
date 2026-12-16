# Final Project · 用 NumPy 实现 OpenCLIP 图文检索

给定一句话，程序返回图库中最匹配的一张图片。输入本地图片时，程序从候选文本中选出一条已有的图注（caption）和新闻标题（headline）。两种查询共用同一个 512 维向量空间。

[实验报告](report.pdf) · [LaTeX 源码](report/main.tex) · [课程测试输出](evidence/check.txt) · [数值记录](evidence/metrics.json)

## 准备与运行

从仓库根目录进入 `final_project`。在 Python 3.10.8 上验证过，模型推理只需 NumPy 和 Pillow。权重、图片和教师参考值来自畅课原附件 `Python_Final_Project.zip`。保留原始 ZIP，不需要下载其他模型。

```bash
cd final_project
python -m pip install -r requirements.txt
python tools/prepare_data.py
python test.py --check
```

脚本默认读取用户下载目录中的 `Python_Final_Project.zip`。如果文件在其他位置，第三步改成 `python tools/prepare_data.py "D:/course/Python_Final_Project.zip"`。脚本只提取 `openclip.npz`、`demo_data/cases.json`、`demo_data/reference.npz` 和 10 张图片，逐项比对 SHA-256，不会用原版空缺代码覆盖答案。若已在课程解压目录运行，也可以直接把本项目的 6 个根目录 Python 文件复制过去，从该目录运行测试。

### 文本找图片

```bash
python test.py --text "a giant panda" --output results
```

输出匹配图片的路径。示例返回的文件名为 `n24_017ea726-ccc3-5ace-840d-11dac408bbea.jpg`。导出的图片、配对文本和得分位于 `results/text/`。

### 图片找图注

```bash
python test.py --image "demo_data/images/n24_017ea726-ccc3-5ace-840d-11dac408bbea.jpg" --output results
```

屏幕显示该图片匹配到的 caption 和 headline，导出结果位于 `results/image/`。可将参数换成其他本地图片。在命令行运行 `python test.py` 后可连续输入文本或图片路径，输入 `q` 退出。首次加载要读取约 613 MB 的权重并计算示例特征，连续查询会复用图库特征。

## 代码结构

| 文件 | 作用 |
| --- | --- |
| `preprocess_image.py` | 课程原版，缩放、中心裁剪和像素标准化 |
| `preprocess_text.py` | 课程原版，字节级 BPE、序列截断和补齐 |
| `image_encoder.py` | 练习 01–06，分块、多头注意力、残差、CLS 池化和归一化 |
| `text_encoder.py` | 练习 07，因果注意力、首个 EOT 池化及投影 |
| `clip.py` | 练习 08–09，双向余弦相似度与对称交叉熵 |
| `test.py` | 课程原版，参考值检查、交互查询和结果导出 |
| `tools/` | 本地恢复附件、校验文件、复现实验数据 |
| `evidence/` | 实际测试记录、矩阵、排名以及命令行双向检索记录 |

保留原版的步骤注释和接口，在三个指定文件内填完 45 处空缺。计算使用基础 NumPy 运算、Python 循环和标准库数学函数。推理直接使用课程提供的微调权重，不需要训练。教师参考值只用于核对结果。

## 验证结果与范围

`python test.py --check` 通过了 770 个 token ID 的逐项比较和两个编码器的 FP32 参考检查。5 个文搜图、5 个图搜文样例均命中预期的第一名，对称损失约为 `1.29219e-5`。这 10 对图文是老师预先选取的样例，不能据此估计完整数据集的准确率。

运行 `python tools/evaluate.py` 可以重新计算 [metrics.json](evidence/metrics.json)，涵盖批量推理、因果掩码、错配与等分对照、10×10 余弦矩阵和 6 个额外的短查询。记录的数组下标从 0 开始，报告中的样本编号从 1 开始。不同 BLAS 实现的浮点尾数可能略有差异。两条命令行查询的导出核验记录见 [cli.json](evidence/cli.json)。

附件里的 `data.csv` 有 20,000 条记录，默认检索只需其中已打包的 10 组样例。原脚本的可选 `--full-gallery` 还需要附件未包含的完整图片库、`datasets/sources.csv` 和教师端 `gallery.npz`。本报告的数值均由本地示例推理得到。
