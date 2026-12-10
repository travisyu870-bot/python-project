# Project 2：Iris 分类器可视化

用 Matplotlib 展示分类区域、每类概率、三维分界平面和三维概率，并回放课程附件保存的模型学习状态。

仓库位置：https://github.com/travisyu870-bot/python-project/tree/main/project2

## 运行

使用 Python 3.10 或更高版本，在本目录执行：

```bash
python -m pip install -r requirements.txt
python run_all.py
```

完整运行会生成六张必做图、两张拓展静态图、61帧动画、模型指标和检查日志。计算使用 CPU，Iris 由 scikit-learn 提供，不需要下载外部数据。需要单独运行时：

```bash
python main.py --completed
python extension.py
python verify_submission.py
```

`main.py --out other_outputs --completed` 可更改基础图输出目录。`extension.py --no-gif` 只跳过动画导出，保留关键帧和曲线。完整验证默认检查本目录的 outputs/，建议提交前运行 run_all.py。

实际验证环境：Python 3.10.8，NumPy 1.26.4，Matplotlib 3.10.9，scikit-learn 1.7.2，Pillow 12.3.0。Matplotlib 的最低版本设为3.8，以支持拓展图使用的图外图例布局。

## 文件与任务

| 文件 | 用途 |
| --- | --- |
| main.py | 沿用题目的数据划分和模型设置，调用六次必做绘图并记录验证指标 |
| tasks.py | 四个必做绘图函数、三维网格和平面计算、回放单帧接口 |
| extension.py | Task 4：读取301组保存参数，生成关键帧、准确率曲线和GIF |
| verify_submission.py | 检查平面概率、类别列映射、标准化与数据划分、统一色标和输出文件 |
| run_all.py | 一次执行全部生成和检查命令，将真实输出保存在 outputs/run_results.txt |
| data/learning_states.npz | 课程提供的301组权重和偏置，不重新训练或改写 |
| data/learning_history.csv | 课程提供的逐轮准确率，原值是0到1之间的比例 |
| report.pdf | 学校模板版报告，共8页，正文6页 |
| report/main.tex | 报告的主LaTeX文件，使用XeLaTeX |
| report/figures/ | 报告引用的八张图，与outputs中的对应图片一致 |

## 生成结果

- Task 1：logistic_regions.png、logistic_probabilities.png、forest_regions.png、forest_probabilities.png。
- Task 2：boundary_3d.png。
- Task 3：probability_3d.png。
- Task 4：learning_replay.png、learning_accuracy.png、learning_replay.gif。
- 证据：metrics.json 包含验证行号、混淆矩阵和误分类坐标；extension_metrics.json 包含回放核对结果；run_results.txt 包含运行日志。

所有图均采用黑白或灰度。真实类别用圆、三角、方形区分；概率以灰度表示，深色为高概率，色条始终为0到1。三维小探针带细边框，便于识别接近白色的低概率点。

## 评估设置与结果

二维特征按 `[petal length, petal width]` 排列，单位为厘米。沿用随机种子42的分层划分，训练105条、验证45条；StandardScaler只在训练行上拟合，并复用于验证行和网格。两个模型使用相同的160×120网格和坐标范围。

逻辑回归验证集41/45正确（91.1%），随机森林43/45正确（95.6%）。这些是本次固定划分下的结果，不能由此推出随机森林对所有划分都更好。图中真实样本包含全部150条，准确率仅用留出的45条计算。

三维模型沿用原始单位，在100条versicolor和virginica上拟合；特征顺序是 `[sepal width, petal length, petal width]`。其输出用于解释模型几何形状，没有额外报告留出准确率。边界由线性分数为0得到，平面顶点的预测概率经检查为0.5。

Task 4 的保存权重形状为 `[301,2,3]`，偏置为 `[301,3]`，使用训练集标准化后的二维特征。重新计算全部301轮的训练、验证准确率，与CSV中的比例乘100后逐项比较，容差为1e-10个百分点。最后一轮训练97.1%、验证91.1%。GIF每5轮取一帧，共61帧；报告放入了0、15、300轮关键帧及全部301轮的曲线。

## 报告

报告使用课程提供的 Experiment_Report_Template_SZU_Python2026 模板，保留 A4、12pt、1英寸页边距、独立封面、Objectives、Overview、Implementations、Results、Discussion 与教师批阅页。姓名、学号、班级已填写。

将 report/ 中的 main.tex、.latexmkrc、README.md 和 figures/ 上传至 Overleaf，选择 XeLaTeX，以 main.tex 为主文件。模板使用 Noto Serif CJK SC，Overleaf提供该字体。fonts/ 是本地可选字体目录，不属于上传包。

## 材料来源与实现范围

题目与初始模型流程来自课程的 project2-visualization-student.zip；保存参数和准确率CSV均保留原文件。Iris由 scikit-learn 内置提供。报告模板由课程提供，原模板署名 Chao Fan 和 Kewei Ou。

本项目补全绘图、增加回放和检查、整理指标与报告。课程讲义PDF不属于运行依赖，具体任务说明请参考原始课程压缩包。
