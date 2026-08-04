# RRLab-Benchmark

<div align="center">

**面向中文 AI 场景的多维度 LLM 能力评测基准**

*A Multi-Dimensional LLM Benchmark Focused on Chinese AI Scenarios*

[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](https://python.org)
[![Questions](https://img.shields.io/badge/Questions-89-green)](#维度--dimensions)
[![Providers](https://img.shields.io/badge/Providers-12-orange)](#配置--configuration)

[维度](#维度--dimensions) · [榜单](#榜单--leaderboard) · [快速开始](#快速开始--quick-start) · [配置](#配置--configuration) · [评分机制](#评分机制--scoring) · [贡献](#贡献--contributing)

</div>

---

## 简介 / About

RRLab-Benchmark 是面向中文场景的 LLM 能力评测框架，包含 **89 道题目**，覆盖 **13 个能力维度**，支持 **12 个主流 Provider**（国内 + 国际）。

**核心特点：**

- 🎯 **难度梯度**：easy / medium / hard / **expert** 四级，加权评分（0.5 / 1.0 / 1.5 / 2.0）避免天花板效应
- 🔬 **6 种评分方式**：精确匹配、关键词、工具调用、LLM-as-Judge、代码执行、格式检查
- 🔁 **可复现性**：题目哈希 + 每题多次运行取中位数，跨次评测结果可比对
- ⚡ **快速模式**：每维度 5 题，适合快速对比新模型上线效果

*RRLab-Benchmark is an LLM evaluation framework for Chinese AI scenarios, featuring 89 questions across 13 capability dimensions and support for 12 major providers (domestic + international).*

---

## 维度 / Dimensions

| 维度 | Dimension | 题数 | 分布 e/m/h/x | 评分方式 |
|------|-----------|:----:|:------------:|---------|
| 代码能力 | Coding | 8 | 2/2/2/2 | code_test · keyword |
| 数学推理 | Math Reasoning | 7 | 1/2/2/2 | exact · rubric |
| 形式逻辑 | Logic | 7 | 1/2/2/2 | keyword · rubric |
| 指令遵循 | Instruction Following | 7 | 2/1/2/2 | format_check · rubric |
| 长文本 | Long Context | 6 | 0/2/2/2 | rubric |
| 工具调用 | Agent Tool Use | 6 | 1/2/2/1 | tool_call · rubric |
| 中文写作 | Chinese Writing | 6 | 1/2/2/1 | rubric |
| 学术写作 | Scientific Writing | 15 | 2/4/5/4 | rubric |
| 推理 | Reasoning | 5 | 0/1/1/3 | rubric |
| 技术知识 | Knowledge: Tech | 6 | 1/2/2/1 | keyword · rubric |
| 商业知识 | Knowledge: Business | 5 | 0/2/2/1 | keyword · rubric |
| 法律知识 | Knowledge: Legal | 5 | 0/2/2/1 | keyword · rubric |
| 医学知识 | Knowledge: Medical | 6 | 1/1/2/2 | rubric |
| **合计 / Total** | | **89** | **12/25/28/24** | |

> e=easy · m=medium · h=hard · x=expert

**Expert 题设计原则 / Expert Question Design：** Expert 题不是"更难的 hard 题"，而是要求模型识别方案间的冲突并论证取舍（如多病共存临床决策、辛普森悖论分析、矛盾 RCT 结果解读）。

---

## 榜单 / Leaderboard

> 官方评测结果将在 v1.0 发布后更新。分数为加权均分（0–100），等级为 1–5 星。
>
> *Official results will be published after v1.0 release. Scores are difficulty-weighted averages (0–100).*

| 模型 / Model | 综合 | 代码 | 数学 | 逻辑 | 指令 | 长文 | 工具 | 写作 | 技知 | 商知 | 法知 | 医知 |
|-------------|:----:|:----:|:----:|:----:|:----:|:----:|:----:|:----:|:----:|:----:|:----:|:----:|
| *(即将更新)* | — | — | — | — | — | — | — | — | — | — | — | — |

---

## 快速开始 / Quick Start

### 安装 / Installation

```bash
git clone https://github.com/rrlab-tech/rrlab-benchmark.git
cd rrlab-benchmark
pip install -r requirements.txt
```

### 运行 / Run

**交互向导（推荐）/ Interactive Wizard (Recommended)**

```bash
python -m benchmark run
```

向导会引导你选择 Provider、填写 API Key、选择模型和评测模式，并在开始前显示预估费用。

*The wizard guides you through selecting providers, entering API keys, choosing models and mode, with a cost estimate before starting.*

**直接运行 / Direct Run**

```bash
# 快速模式（每维度 5 题）/ Quick mode (5 questions per dimension)
python -m benchmark run --models deepseek/deepseek-chat --quick

# 完整模式，多个模型 / Full mode, multiple models
python -m benchmark run --models deepseek/deepseek-chat,openai/gpt-4o

# 指定维度 / Specific dimensions
python -m benchmark run --models deepseek/deepseek-chat --dimensions coding,math_reasoning --quick
```

**查看所有可用模型 / List All Models**

```bash
python -m benchmark config list
```

---

## 配置 / Configuration

### API Key 设置 / Setting API Keys

```bash
# 方式一：交互向导自动填写（推荐）
python -m benchmark run

# 方式二：命令行直接设置
python -m benchmark config set-key openai sk-xxx
python -m benchmark config set-key deepseek sk-xxx
python -m benchmark config set-key kimi sk-xxx
```

API Key 写入 `config/providers.local.yaml`（已加入 `.gitignore`，不会提交到版本控制）。

*API keys are stored in `config/providers.local.yaml` which is gitignored.*

### 价格更新 / Updating Prices

当 Provider 调整价格时，无需修改官方 `providers.yaml`：

```bash
python -m benchmark config set-price openai/gpt-4o --input 15.0 --output 60.0
```

### 添加新模型 / Adding New Models

```bash
python -m benchmark config add-model \
  --provider openai --id gpt-5.4-turbo --name "GPT-5.4 Turbo" \
  --input 36.25 --output 145.0 --context 128
```

### 配置分层 / Config Layering

```
config/providers.yaml        ← 官方维护，随 git pull 更新
config/providers.local.yaml  ← 本地覆盖，优先级更高，不入 git
```

`providers.local.yaml` 只需写差异部分，运行时自动深度合并。

---

## 评分机制 / Scoring

### 难度加权 / Difficulty Weighting

```
加权均分 = Σ(题目得分 × 难度权重) / Σ(难度权重)

难度权重 / Weights:  easy=0.5 · medium=1.0 · hard=1.5 · expert=2.0
```

加权评分使模型在 expert 题上的差距被放大，有效避免简单题撑高分数的天花板效应。

*Difficulty weighting amplifies score gaps on expert questions, preventing ceiling effects from easy questions.*

### 等级映射 / Grade Mapping

| 加权均分 / Score | 等级 / Grade |
|:---------------:|:------------:|
| ≥ 85 | ⭐⭐⭐⭐⭐ (5) |
| ≥ 65 | ⭐⭐⭐⭐ (4) |
| ≥ 45 | ⭐⭐⭐ (3) |
| ≥ 25 | ⭐⭐ (2) |
| < 25 | ⭐ (1) |

### 可复现性 / Reproducibility

每次评测生成 `test_hash`（题目内容的 SHA256 前 16 位），用于验证题目未被篡改。完整模式下每题运行 3 次，取中位数分数。

---

## 自测指南 / Self-Testing Guide

适合有 API Key 的用户自行验证特定模型的能力。评测结果仅供参考，与官方榜单（由维护者在统一环境下运行）可能存在差异。

**评估费用参考 / Cost Reference**（以完整模式、全维度为例）：

| 模型 | 预估费用（89题×3次） |
|------|-------------------|
| DeepSeek V3 | ~¥3–5 |
| GLM-4 Flash / 1.5 Flash | 免费 |
| Kimi K2.5 | ~¥15–25 |
| Claude Sonnet 4.6 | ~¥30–50 |

*费用因题目长度和模型输出而异，交互向导会在开始前显示预估。*

---

## 贡献 / Contributing

欢迎通过 Pull Request 贡献新题目或报告评分逻辑问题。

*Contributions of new test cases and scoring improvements are welcome.*

**贡献题目 / Contributing Questions：**

1. 参考 `benchmark/cases/coding.py` 了解 `TestCase` 数据结构
2. 每道新题需包含：`difficulty`、`scoring_type`、评分标准（`rubric` / `expected_keywords` / `expected_answer`）
3. 建议每个 PR 包含 1–3 道同维度题目，并附简要说明出题意图

**Expert 题贡献要求：** 必须要求模型识别方案冲突并论证取舍，不接受"更难的知识题"。

---

## 引用 / Citation

如果本项目对你的研究有帮助，请引用：

*If this project is useful for your research, please cite:*

```bibtex
@misc{rrlabbenchmark2026,
  title   = {RRLab-Benchmark: A Multi-Dimensional LLM Benchmark for Chinese AI Scenarios},
  author  = {RRLab},
  year    = {2026},
  url     = {https://github.com/rrlab-tech/rrlab-benchmark}
}
```

---

## 许可证 / License

[Apache License 2.0](LICENSE) © 2026 RRLab
