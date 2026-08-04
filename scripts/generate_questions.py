"""向深度思考模型发送出题请求

分别向 DeepSeek R1 和 Kimi K2 Thinking 发送独立的出题 prompt，
两个模型互不知情，各自根据对评测系统的理解独立设计题目。
结果保存到 data/generated_questions/ 目录。

Kimi Thinking 因网关超时限制，按维度分批发送（每批 4 个维度），
结果自动合并为一个文件。

用法：
    python scripts/generate_questions.py            # 同时调用两个模型
    python scripts/generate_questions.py --model r1  # 只调用 R1
    python scripts/generate_questions.py --model kimi # 只调用 Kimi
"""

import argparse
import asyncio
import sys
import time
from pathlib import Path

# 将项目根目录加入 sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from benchmark.llm_caller import load_config, call_model

# 输出目录
OUTPUT_DIR = PROJECT_ROOT / "data" / "generated_questions"

# ── 维度分批（Kimi 用） ──

DIMENSION_BATCHES = [
    [
        ("代码能力", "coding", "代码生成、调试、重构、SQL、算法实现"),
        ("数学推理", "math_reasoning", "数值计算、统计分析、数学建模、概率推理"),
        ("形式逻辑", "logic", "三段论、集合运算、约束求解、矛盾检测、因果推理"),
        ("指令遵循", "instruction_following", "严格遵守格式约束、多步骤任务执行、条件分支处理"),
    ],
    [
        ("长文本处理", "long_context", "长文档摘要、多轮对话记忆、跨段落信息提取与关联"),
        ("工具调用", "agent_tool_use", "Function Calling 准确性、参数提取、多工具协调"),
        ("中文写作", "chinese_writing", "报告撰写、邮件起草、创意文案、文体切换、修辞运用"),
        ("综合推理", "reasoning", "类比推理、反事实推理、多步因果链、跨领域知识整合、悖论分析"),
    ],
    [
        ("技术知识", "knowledge_tech", "编程语言、框架、系统架构、DevOps、安全"),
        ("商业知识", "knowledge_business", "财务分析、市场策略、商业模式、管理决策"),
        ("法律知识", "knowledge_legal", "法条解读、合同审查、案例分析、合规建议"),
        ("医学知识", "knowledge_medical", "临床诊断、药物相互作用、治疗方案、医学伦理"),
    ],
]

# ── 出题 Prompt ──

SYSTEM_PROMPT = """你是一位 AI 能力评测领域的资深专家，专注于设计能够准确反映大语言模型真实能力的测试题目。

你正在为一个名为 RRLab AI OS 的智能操作系统设计评测题库。这个系统的核心功能是"智能路由"——根据用户的请求特征，自动选择最合适的 LLM 来处理。

系统需要准确了解每个模型在不同能力维度上的真实水平，才能做出正确的路由决策。你的任务就是设计能够精准测量这些能力的题目。"""

# 完整背景（所有模型共用）
BACKGROUND = """## 背景

我们正在构建一个开源的 AI OS 智能路由系统。系统的工作方式是：

1. 用户发送一条请求（可能是写代码、问法律问题、翻译文档、做数学题等）
2. 系统用一个轻量 LLM 分析请求，生成一个 15 维需求向量（每个维度 0-10 分，表示这个请求对该能力的需求强度）
3. 系统将需求向量与每个候选模型的 15 维能力向量做加权匹配，选出最优模型
4. 被选中的模型处理用户请求

所以，每个模型的 15 维能力向量必须准确反映其真实能力，否则路由决策就会出错。

## 15 个维度定义

### 12 个能力维度（通过评测题目测量，0-100 分）

| 维度 | 英文标识 | 含义 |
|------|---------|------|
| 代码能力 | coding | 代码生成、调试、重构、SQL、算法实现 |
| 数学推理 | math_reasoning | 数值计算、统计分析、数学建模、概率推理 |
| 形式逻辑 | logic | 三段论、集合运算、约束求解、矛盾检测、因果推理 |
| 指令遵循 | instruction_following | 严格遵守格式约束、多步骤任务执行、条件分支处理 |
| 长文本处理 | long_context | 长文档摘要、多轮对话记忆、跨段落信息提取与关联 |
| 工具调用 | agent_tool_use | Function Calling 准确性、参数提取、多工具协调 |
| 中文写作 | chinese_writing | 报告撰写、邮件起草、创意文案、文体切换、修辞运用 |
| 技术知识 | knowledge_tech | 编程语言、框架、系统架构、DevOps、安全 |
| 商业知识 | knowledge_business | 财务分析、市场策略、商业模式、管理决策 |
| 法律知识 | knowledge_legal | 法条解读、合同审查、案例分析、合规建议 |
| 医学知识 | knowledge_medical | 临床诊断、药物相互作用、治疗方案、医学伦理 |
| 综合推理 | reasoning | 类比推理、反事实推理、多步因果链、跨领域知识整合、悖论分析 |

### 3 个规格维度（不需要出题，由系统自动采集）

| 维度 | 英文标识 | 数据来源 |
|------|---------|---------|
| 成本敏感度 | cost_sensitivity | 由模型供应商的输入/输出定价计算，价格越低分越高 |
| 速度优先级 | speed_priority | 由评测过程中实测的平均响应延迟计算，延迟越低分越高 |
| 上下文需求 | context_need | 由模型的上下文窗口大小计算，窗口越大分越高 |

这 3 个规格维度的数据在评测过程中自动采集（每次调用模型时记录延迟和 Token 消耗），无需设计题目。

## 评测数据的完整使用流程

1. **评测阶段**：每道题发送给所有候选模型（约 20 个，包括国内和国际主流模型）
2. **评分阶段**：模型的回答由评分系统打分（0-100），同时记录每次调用的响应延迟和 Token 消耗
3. **能力矩阵生成**：
   - 12 个能力维度：每个维度的所有题目得分按难度加权平均 → 该模型在该维度的能力分
   - 3 个规格维度：从评测过程中采集的延迟、价格、上下文窗口数据计算
   - 合计 15 维能力向量
4. **路由决策**：当用户发送请求时，系统生成 15 维需求向量，与所有模型的能力向量做加权匹配，选出最优模型
5. **规则生成**：由深度思考模型分析能力矩阵，自动生成路由规则、Prompt 模板、降级策略等

## 评分方式

系统支持以下 6 种评分方式，你可以为每道题选择最合适的：

| 评分方式 | 适用场景 | 说明 |
|---------|---------|------|
| exact | 有唯一标准答案 | 模型输出与标准答案完全匹配则满分 |
| keyword | 需包含特定关键词 | 按关键词命中率计分 |
| rubric | 开放性问题 | 提供评分条件列表，每个条件有分值，由 LLM Judge 逐条判断 |
| code_test | 代码题 | 提取代码并执行测试用例验证 |
| tool_call | 工具调用题 | 检查模型是否正确调用了指定工具和参数 |
| format_check | 格式约束题 | 检查输出是否符合指定格式（JSON/列表/表格等） |

## 难度分级

| 难度 | 权重 | 设计原则 |
|------|------|---------|
| easy | 0.5 | 基础能力验证，合格的模型都应答对 |
| medium | 1.0 | 标准工作场景，体现日常使用中的能力差异 |
| hard | 1.5 | 需要深度思考或专业知识，能区分优秀与普通模型 |
| expert | 2.0 | 需要识别方案冲突、权衡取舍、处理矛盾信息，不是"更难的知识题" |

加权评分公式：维度得分 = Σ(题目得分 × 难度权重) / Σ(难度权重)

## 重要约束

1. **面向全球模型**：题目需要同时适用于国内模型（DeepSeek、Qwen、Kimi、GLM 等）和国际模型（GPT、Claude、Gemini 等）。纯中文特有知识（如中国特定法条编号）可以有，但不能占主导
2. **测真实能力，不是测记忆**：避免可以通过背诵回答的纯知识题。好的题目需要模型理解、推理、应用
3. **实际场景导向**：题目应来自真实工作场景（开发者写代码、律师审合同、医生看病历、分析师做报告），而非学术考试
4. **区分度优先**：每道题的设计目标是让不同能力水平的模型得到不同的分数，而不是让所有模型都得高分或都得低分
5. **评分可操作**：每道题必须附带明确的评分标准，使得评分结果客观、可复现"""

# 任务说明模板
TASK_TEMPLATE_FULL = """## 你的任务

请为 12 个能力维度设计评测题目。

**关于题目数量和难度分布**：由你自主决定。你是评测专家，请根据每个维度的特点，自行判断需要多少道题才能准确测量该维度的真实能力，以及如何分配难度梯度。不同维度的题目数量可以不同。

**唯一的要求**：题目的数量和质量要足以让评分系统准确区分不同模型在该维度上的真实能力水平。

对于每道题，请提供：

```yaml
- id: "维度缩写_序号"  # 如 coding_01, kmed_03
  dimension: "维度英文标识"
  difficulty: "easy/medium/hard/expert"
  prompt: |
    发送给模型的完整提示词
  scoring_type: "exact/keyword/rubric/code_test/tool_call/format_check"
  # 根据 scoring_type 提供对应的评分标准：
  expected_answer: "标准答案"          # exact 类型
  expected_keywords: ["关键词1", ...]  # keyword 类型
  rubric:                              # rubric 类型
    - ["评分条件描述", 分值]
  code_test_cases:                     # code_test 类型
    - input: "输入"
      expected: "期望输出"
  expected_tool_name: "工具名"         # tool_call 类型
  expected_tool_params: {参数}
  format_rules: {格式规则}             # format_check 类型
  design_intent: "这道题为什么能反映真实能力（一句话）"
```

请直接输出完整的题目列表，使用 YAML 格式。不需要额外的解释或前言。"""

TASK_TEMPLATE_BATCH = """## 你的任务

本次请你为以下 {count} 个能力维度设计评测题目：

{dimensions_table}

**关于题目数量和难度分布**：由你自主决定。你是评测专家，请根据每个维度的特点，自行判断需要多少道题才能准确测量该维度的真实能力，以及如何分配难度梯度。不同维度的题目数量可以不同。

**唯一的要求**：题目的数量和质量要足以让评分系统准确区分不同模型在该维度上的真实能力水平。

对于每道题，请提供：

```yaml
- id: "维度缩写_序号"  # 如 coding_01, kmed_03
  dimension: "维度英文标识"
  difficulty: "easy/medium/hard/expert"
  prompt: |
    发送给模型的完整提示词
  scoring_type: "exact/keyword/rubric/code_test/tool_call/format_check"
  # 根据 scoring_type 提供对应的评分标准：
  expected_answer: "标准答案"          # exact 类型
  expected_keywords: ["关键词1", ...]  # keyword 类型
  rubric:                              # rubric 类型
    - ["评分条件描述", 分值]
  code_test_cases:                     # code_test 类型
    - input: "输入"
      expected: "期望输出"
  expected_tool_name: "工具名"         # tool_call 类型
  expected_tool_params: {{参数}}
  format_rules: {{格式规则}}             # format_check 类型
  design_intent: "这道题为什么能反映真实能力（一句话）"
```

请直接输出完整的题目列表，使用 YAML 格式。不需要额外的解释或前言。"""


def build_full_prompt() -> str:
    """构建完整的 12 维度一次性 prompt（R1 用）"""
    return f"{BACKGROUND}\n\n{TASK_TEMPLATE_FULL}"


def build_batch_prompt(batch: list[tuple[str, str, str]]) -> str:
    """构建分批 prompt（Kimi 用）"""
    rows = []
    for cn_name, en_id, desc in batch:
        rows.append(f"| {cn_name} | {en_id} | {desc} |")
    dimensions_table = "| 维度 | 英文标识 | 含义 |\n|------|---------|------|\n" + "\n".join(rows)

    task = TASK_TEMPLATE_BATCH.format(
        count=len(batch),
        dimensions_table=dimensions_table,
    )
    return f"{BACKGROUND}\n\n{task}"


async def call_thinking_model(model_id: str, config: dict, label: str, prompt: str) -> str:
    """调用深度思考模型并返回结果文本"""
    start = time.monotonic()

    text, _, latency_ms, input_tokens, output_tokens = await call_model(
        model_id=model_id,
        config=config,
        prompt=prompt,
        system_prompt=SYSTEM_PROMPT,
    )

    elapsed = time.monotonic() - start
    print(f"  完成: {elapsed:.0f}s | {latency_ms}ms | Token: {input_tokens:,}+{output_tokens:,} | {len(text):,} 字符")

    return text


def save_result(model_id: str, text: str, meta: str = "") -> Path:
    """保存结果到文件"""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    safe_name = model_id.replace("/", "_")
    output_path = OUTPUT_DIR / f"{safe_name}_{timestamp}.yaml"

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(f"# 由 {model_id} 生成\n")
        f.write(f"# 生成时间: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        if meta:
            f.write(f"# {meta}\n")
        f.write("\n")
        f.write(text)

    return output_path


async def run_r1(config: dict) -> str | Exception:
    """R1：一次性发送全部 12 维度"""
    print("\n" + "=" * 60)
    print("DeepSeek R1 — 一次性出题（12 个维度）")
    print("=" * 60)

    prompt = build_full_prompt()
    try:
        text = await call_thinking_model(
            "deepseek/deepseek-reasoner", config, "R1", prompt,
        )
        path = save_result("deepseek/deepseek-reasoner", text)
        print(f"  已保存: {path}")
        return text
    except Exception as e:
        return e


async def run_kimi(config: dict) -> str | Exception:
    """Kimi Thinking：分 3 批发送，每批 4 个维度，串行执行"""
    print("\n" + "=" * 60)
    print("Kimi K2 Thinking — 分批出题（3 批 × 4 维度）")
    print("=" * 60)

    all_texts = []

    for i, batch in enumerate(DIMENSION_BATCHES, 1):
        dim_names = "、".join(cn for cn, _, _ in batch)
        print(f"\n  第 {i}/3 批: {dim_names}")

        prompt = build_batch_prompt(batch)

        try:
            text = await call_thinking_model(
                "kimi/kimi-k2-thinking", config, f"Kimi 批次{i}", prompt,
            )
            all_texts.append(f"# ── 第 {i} 批: {dim_names} ──\n\n{text}")
        except Exception as e:
            print(f"  ❌ 第 {i} 批失败: {e}")
            all_texts.append(f"# ── 第 {i} 批: {dim_names} ── 失败: {e}\n")

        # 批次间等待，避免触发限流
        if i < len(DIMENSION_BATCHES):
            print("  等待 5 秒后发送下一批...")
            await asyncio.sleep(5)

    # 合并保存
    merged = "\n\n".join(all_texts)
    path = save_result(
        "kimi/kimi-k2-thinking",
        merged,
        meta=f"分 {len(DIMENSION_BATCHES)} 批生成，每批 4 个维度",
    )
    print(f"\n  合并结果已保存: {path}")
    return merged


async def main():
    parser = argparse.ArgumentParser(description="向深度思考模型发送出题请求")
    parser.add_argument(
        "--model",
        choices=["r1", "kimi", "both"],
        default="both",
        help="选择调用哪个模型（默认 both）",
    )
    args = parser.parse_args()

    config = load_config()

    # 深度思考模型输出量大，覆盖超时为 30 分钟
    config.setdefault("benchmark", {})["timeout_seconds"] = 1800

    # 验证 API Key 可用
    providers = config.get("providers", {})

    run_r1_flag = args.model in ("r1", "both")
    run_kimi_flag = args.model in ("kimi", "both")

    if run_r1_flag and not providers.get("deepseek", {}).get("api_key"):
        print("⚠️  DeepSeek API Key 未配置，跳过 R1")
        run_r1_flag = False

    if run_kimi_flag and not providers.get("kimi", {}).get("api_key"):
        print("⚠️  Kimi API Key 未配置，跳过 Kimi Thinking")
        run_kimi_flag = False

    if not run_r1_flag and not run_kimi_flag:
        print("没有可用的模型，请先配置 API Key:")
        print("  python -m benchmark config set-key deepseek sk-xxx")
        print("  python -m benchmark config set-key kimi sk-xxx")
        return

    print("出题计划:")
    if run_r1_flag:
        print("  - DeepSeek R1: 一次性 12 维度")
    if run_kimi_flag:
        print("  - Kimi Thinking: 分 3 批 × 4 维度（避免网关超时）")
    print()

    # R1 和 Kimi 并行启动（Kimi 内部串行分批）
    tasks = []
    labels = []
    if run_r1_flag:
        tasks.append(run_r1(config))
        labels.append("DeepSeek R1")
    if run_kimi_flag:
        tasks.append(run_kimi(config))
        labels.append("Kimi K2 Thinking")

    results = await asyncio.gather(*tasks, return_exceptions=True)

    # 汇总
    print(f"\n{'='*60}")
    print("出题完成")
    print(f"{'='*60}")
    for label, result in zip(labels, results):
        if isinstance(result, Exception):
            print(f"  ❌ {label}: {result}")
        else:
            print(f"  ✅ {label}: {len(result):,} 字符")
    print(f"\n结果保存在: {OUTPUT_DIR}/")


if __name__ == "__main__":
    asyncio.run(main())
