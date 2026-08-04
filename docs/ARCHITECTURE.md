# RRLab-Benchmark — 架构设计

> 版本：2.0 | 更新日期：2026-08

## 一、定位

面向中文 AI 场景的多维度 LLM 能力评测框架，独立项目，可通过 `pip install` 或直接导入使用。

**核心特性**：
- 13 个能力维度 × 89 题（覆盖推理、知识、写作、工具调用、长文本等）
- 4 级难度梯度（easy / medium / hard / expert）加权评分，避免天花板效应
- 每题 3 次运行取中位数，提高可复现性
- 6 种评分方式（exact / keyword / tool_call / rubric / code_test / format_check）
- 支持任意 OpenAI 兼容 Provider，内置 12 家主流服务商预置配置

## 二、整体架构

```
┌──────────┐     ┌──────────────┐
│  CLI     │     │  库导入      │
│  cli.py  │     │  import      │
└────┬─────┘     └──────┬───────┘
     │                  │
     └──────────┬───────┘
                ▼
        ┌───────────────┐
        │   runner.py   │  ← 执行器：调度测试、控制并发、收集结果
        │  （每题3次    │
        │   取中位数）  │
        └───────┬───────┘
                │
     ┌──────────┼──────────┐
     ▼          ▼          ▼
┌─────────┐ ┌─────────┐ ┌─────────┐
│ cases/  │ │scoring/ │ │  llm_   │
│ 测试用例 │ │ 评分引擎 │ │caller.py│
│ 13维度  │ │ 6种方式  │ │ LiteLLM │
│ 89题    │ │         │ │ 统一调用 │
└─────────┘ └─────────┘ └────┬────┘
                              │
                       ┌──────┴──────┐
                       │ providers   │
                       │ .yaml       │
                       │ (API Key +  │
                       │  模型列表)  │
                       └─────────────┘

        ┌───────────────┐     ┌───────────────┐
        │   store/      │     │   analysis/   │
        │   sqlite_     │     │   value_      │
        │   store.py    │     │   index.py    │
        │   (持久化)    │     │   report.py   │
        └───────────────┘     └───────────────┘
```

## 三、核心数据流

```
1. 加载配置 (providers.yaml + benchmark.yaml)
2. 筛选要评测的模型和维度
3. 对每个模型:
   a. 对每道题:
      i.  调用 LLM (llm_caller.py)
      ii. 评分 (scoring/)
      iii. 重复 runs_per_test 次，取中位数
   b. 汇总维度得分
4. 保存结果 (store/)
5. 生成报告 (analysis/)
```

## 四、模块设计

### 4.1 models.py — 数据结构

| 类 | 说明 |
|----|------|
| `TestCase` | 测试用例定义（含 prompt、评分方式、难度、rubric/code_test_cases 等） |
| `TestResult` | 单次执行结果（含 score, response, latency, error） |
| `ModelReport` | 单个模型的完整评测报告（维度得分 + 等级 + 详细结果） |
| `BenchmarkMeta` | 评测元数据（版本、hash、环境、judge 模型、温度、运行次数） |

### 4.2 llm_caller.py — LLM 调用

- 读取 `providers.yaml` 获取 API Key、base_url、litellm_prefix
- 通过 LiteLLM 统一调用任何 Provider 的模型
- 支持工具定义传递（tools + tool_choice）
- 支持模型固定温度覆盖

### 4.3 scoring/ — 评分引擎

| 模块 | 评分方式 | 说明 |
|------|---------|------|
| `exact.py` | 精确匹配 | 数字/固定答案比对 |
| `keyword.py` | 关键词覆盖度 | 按关键词命中率评分 |
| `tool_call.py` | 工具调用检查 | 工具名称 + 参数校验 |
| `rubric.py` | LLM-as-Judge | 多条件评分，逐项打分 |
| `code_test.py` | 代码执行 | 提取代码 + 沙箱执行 + 单元测试 |
| `format_check.py` | 格式检查 | 长度/格式/关键词约束 |

### 4.4 cases/ — 测试用例

13 个维度，共 89 题，每题含难度标签与对应评分配置：

| 维度 | 文件 | 评分方式 |
|------|------|---------|
| coding | `coding.py` | code_test · keyword |
| math_reasoning | `math_reasoning.py` | exact · rubric |
| logic | `logic.py` | keyword · rubric |
| instruction_following | `instruction_following.py` | format_check · rubric |
| long_context | `long_context.py` | rubric |
| agent_tool_use | `agent_tool_use.py` | tool_call · rubric |
| chinese_writing | `chinese_writing.py` | rubric |
| scientific_writing | `scientific_writing.py` | rubric |
| reasoning | `reasoning.py` | rubric |
| knowledge_tech | `knowledge_tech.py` | keyword · rubric |
| knowledge_business | `knowledge_business.py` | keyword · rubric |
| knowledge_legal | `knowledge_legal.py` | keyword · rubric |
| knowledge_medical | `knowledge_medical.py` | rubric |

### 4.5 runner.py — 执行器

- 每题运行 `runs_per_test` 次，取中位数分数
- 支持单模型/多模型评测
- 支持指定维度/全部维度
- 支持快速模式（每维度 5 题 × 1 次）

### 4.6 store/ — 存储层

- `sqlite_store.py`: 本地 SQLite，表结构支持 per-case 结果
- JSON 导出，用于社区提交

### 4.7 analysis/ — 分析工具

- `value_index.py`: 性价比指数 = 能力得分 / log(价格+1)
- `report.py`: Markdown 详细报告（排名、维度对比、详细结果）

## 五、Provider 配置设计

`providers.yaml` 支持两种使用模式：

1. **预置模型列表**：每个 Provider 下列出常见模型及其定价（官方维护，随 git 更新）
2. **用户自定义**：`providers.local.yaml` 只写差异，运行时与官方配置深度合并
   - 同名 Provider：local 的 api_key / enabled 覆盖官方；models 列表追加
   - 新 Provider：整体追加

## 六、评分等级映射

| 原始分 (0-100) | 等级 (1-5) |
|----------------|-----------|
| ≥ 85 | 5 |
| ≥ 65 | 4 |
| ≥ 45 | 3 |
| ≥ 25 | 2 |
| < 25 | 1 |
