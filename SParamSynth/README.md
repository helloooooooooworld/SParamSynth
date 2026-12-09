# SParamSynth

一个轻量的 **合成双端口 S 参数数据集生成器**。用 JSON 指定扫频范围、样本数、随机种子以及 S11/S21/S12/S22 各自的 dB 范围和曲线形态，一条命令生成数据、统计摘要和概览图。适合绘图流程演示、数据处理测试与受控的合成样例。

## 安装与运行

需要 Python 3.11 或更新版本。进入本目录后：

```sh
python -m pip install .
sparamsynth examples/passband.json --output build/passband
sparamsynth examples/flat_ranges.json --output build/flat_ranges
```

也可以不安装项目，设置 `PYTHONPATH=src` 后运行 `python -m sparamsynth.cli examples/passband.json --output build/passband`。运行会写入输出目录；请为每次实验使用独立目录。

## 配置方式

参见 [通带示例](examples/passband.json) 和 [平坦范围示例](examples/flat_ranges.json)。完整字段：

| 字段 | 含义 |
| --- | --- |
| `samples`, `seed` | 正整数样本数；非负整数随机种子，同一配置和环境下可复现 |
| `frequency.start/stop/points/unit` | 频率起止、点数与单位；支持 Hz、kHz、MHz、GHz |
| `parameters.S11/S21/S12/S22` | 必须提供全部四条双端口曲线 |
| `min_db`, `max_db` | 每个频率点允许的幅度 dB 范围，最终数据会裁剪到该范围 |
| `profile` | `flat` 常值、`linear` 两端随机线性变化、`peak` 高斯峰、`notch` 高斯谷 |
| `noise_db` | 可选，逐点高斯扰动的标准差，默认 0 dB |

每个样本的峰/谷位置与宽度、曲线高度或端点由随机种子控制。相位使用独立随机初相和线性频率斜率；当前版本不提供相位范围配置。

## 输出

- `config.json`：使用的配置副本。
- `dataset.csv`：长表，列为 `sample, frequency_hz, parameter, magnitude_db, phase_deg, real, imag`。样本编号从 0 开始。
- `sample_0000.s2p` 等：每个样本一个 Touchstone 文件，`# Hz S RI R 50`，数据顺序 S11、S21、S12、S22。
- `summary.json`：每个参数的全体频点、全体样本的最小值、最大值、均值、标准差、5%/50%/95% 分位数，以及数据集大小。
- `overview.png`：四个参数的曲线叠加（最多绘出前 30 个样本）和全体数值直方图。红线为频点中位数或全体均值。

使用 Python API：

```python
from sparamsynth import load_config, generate, write_dataset
from sparamsynth.report import report

config = load_config("examples/passband.json")
frequency_hz, s = generate(config)  # s.shape: (samples, points, 2, 2)
write_dataset("build/passband", config, frequency_hz, s)
summary = report("build/passband", frequency_hz, s)
print(summary["parameters"]["S21"])
```

## 数据含义与限制

幅度使用 `20 log10(|S|)`，相位以度表示；复数由幅度和相位构造。矩阵索引为 `s[样本, 频点, 输出端口, 输入端口]`，端口索引在 Python 中从 0 开始。配置的范围是 **逐频点硬边界**，不是样本均值范围。直方图合并所有样本和频点，所以扫频点数会影响它的权重。

四个 S 参数分别合成；**不保证互易、无源、因果或电路可实现**。即使设置 S12 与 S21 相同的规则，它们的随机曲线和相位仍然不同。若需训练具有物理约束的电路模型，应另行加入网络约束或使用仿真/测量数据。

项目只依赖 NumPy 和 Matplotlib，图采用无界面后端。运行 `python -m pytest -q` 可执行测试。许可证：MIT。
