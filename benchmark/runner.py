"""评测执行器 — 调度测试，控制并发、收集结果

核心特性：
- 每题运行 runs_per_test 次，取中位数分数（提高可复现性）
- 支持快速模式（每维度 5 题 × 1 次）
- 独立运行，不依赖任何外部模块
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import platform
import statistics
import sys
import traceback
from dataclasses import dataclass, field
from typing import Callable

from tqdm import tqdm

from benchmark.models import TestCase, TestResult, ModelReport

logger = logging.getLogger("benchmark.runner")


def compute_test_hash(tests: list) -> str:
    """计算所有测试题目的内容哈希（用于验证题目未被篡改）

    将所有题目的 id + prompt + expected_answer + expected_keywords 拼接后，
    计算 SHA256 哈希并取前 16 位。

    相同的题目集始终产生相同的哈希值，用于跨次评测的结果比对。
    排序 key 为 test.id，确保顺序无关性。

    Args:
        tests: TestCase 列表

    Returns:
        SHA256 哈希的前 16 位十六进制字符串
    """
    content_parts = []
    for t in sorted(tests, key=lambda x: x.id):
        parts = [t.id, t.prompt]
        if t.expected_answer:
            parts.append(t.expected_answer)
        if t.expected_keywords:
            parts.extend(t.expected_keywords)
        content_parts.append("|".join(parts))

    full_content = "\n".join(content_parts)
    return hashlib.sha256(full_content.encode("utf-8")).hexdigest()[:16]


def build_meta(config: dict, tests: list) -> "BenchmarkMeta":
    """构建评测元数据

    收集本次评测的环境信息，构建 BenchmarkMeta 实例。
    此信息用于确保评测结果可追溯和复现。

    Args:
        config: 合并后的配置字典（来自 llm_caller.load_config()）
        tests: 本次评测使用的 TestCase 列表

    Returns:
        填充完毕的 BenchmarkMeta 实例
    """
    from benchmark.models import BenchmarkMeta
    from datetime import datetime

    # 获取 litellm 版本（可能未安装或版本属性不存在）
    try:
        import litellm
        litellm_version = litellm.__version__
    except (ImportError, AttributeError):
        litellm_version = "unknown"

    benchmark_cfg = config.get("benchmark", {})
    judge_cfg = config.get("judge", {})

    return BenchmarkMeta(
        benchmark_version="2.0",
        test_hash=compute_test_hash(tests),
        timestamp=datetime.now().isoformat(),
        environment={
            "python": platform.python_version(),
            "litellm": litellm_version,
            "platform": platform.platform(),
        },
        judge_models=[judge_cfg.get("primary", "deepseek/deepseek-chat")],
        temperature=benchmark_cfg.get("temperature", 0.0),
        runs_per_test=benchmark_cfg.get("runs_per_test", 3),
    )


async def run_benchmark(
    config: dict,
    model_ids: list[str] | None = None,
    dimensions: list[str] | None = None,
    quick: bool = False,
    runs_override: int = 0,
    on_model_complete: Callable[[ModelReport], None] | None = None,
) -> list[ModelReport]:
    """执行完整基准测试

    Args:
        config: 合并后的配置（providers + benchmark），来自 llm_caller.load_config()
        model_ids: 要测试的模型列表，None 表示全部启用模型
        dimensions: 要测试的维度，None 表示全部
        quick: 快速模式（每维度 5 题，运行 1 次）
        runs_override: 若 > 0，覆盖 benchmark.yaml 中的 runs_per_test 设置
        on_model_complete: 每个模型跑完后的回调，接收 ModelReport，用于增量保存

    Returns:
        每个模型的评测报告列表
    """
    # 延迟导入，避免在模块加载时就要求 cases 和 scoring 已存在
    from benchmark.cases import ALL_TESTS, DIMENSIONS
    from benchmark.llm_caller import call_model, get_enabled_models
    from benchmark.scoring import score_test

    # 确定测试模型
    if not model_ids:
        model_ids = get_enabled_models(config)
    if not model_ids:
        raise ValueError("没有可用的模型。请检查 providers.yaml 中的 API Key 和 enabled 设置。")

    # 过滤维度
    active_dims = set(dimensions) if dimensions else set(DIMENSIONS)
    tests = [t for t in ALL_TESTS if t.dimension in active_dims]

    # 快速模式：每维度只取前 5 题
    if quick:
        quick_tests: list[TestCase] = []
        dim_count: dict[str, int] = {}
        for t in tests:
            count = dim_count.get(t.dimension, 0)
            if count < 5:
                quick_tests.append(t)
                dim_count[t.dimension] = count + 1
        tests = quick_tests

    # 运行次数：从配置读取，CLI 参数可覆盖
    benchmark_cfg = config.get("benchmark", {})
    if quick:
        quick_cfg = config.get("quick_mode", {})
        runs_per_test = quick_cfg.get("runs_per_test", 1)
    else:
        runs_per_test = benchmark_cfg.get("runs_per_test", 3)

    if runs_override > 0:
        runs_per_test = runs_override

    rate_limit_delay = benchmark_cfg.get("rate_limit_delay", 1.0)

    logger.info(
        "[Benchmark] 开始测试: %d 个模型, %d 个维度, %d 道题, 每题 %d 次",
        len(model_ids), len(active_dims), len(tests), runs_per_test,
    )

    # ── 提前构建元数据（跑完一个模型即可附加，无需等全部完成）──
    meta = build_meta(config, tests)
    logger.info("[Benchmark] 测试哈希: %s", meta.test_hash)

    reports: list[ModelReport] = []

    model_bar = tqdm(
        model_ids,
        desc="评测进度",
        unit="模型",
        position=0,
    )
    for model_id in model_bar:
        model_bar.set_description(f"[{model_id.split('/')[-1]}]")
        report = ModelReport(model_id=model_id)

        q_bar = tqdm(
            tests,
            unit="题",
            position=1,
            leave=False,
        )
        for test in q_bar:
            q_bar.set_description(f"  {test.dimension} / {test.id}")

            # 每道题运行 runs_per_test 次
            run_scores: list[int] = []
            run_latencies: list[int] = []
            run_input_tokens: list[int] = []
            run_output_tokens: list[int] = []
            last_response = ""
            last_tool_calls: list | None = None
            last_detail = ""
            last_error: str | None = None

            for run_idx in range(runs_per_test):
                try:
                    text, tool_calls, latency, in_tok, out_tok = await _call_with_retry(
                        call_model, model_id, config, test, q_bar,
                    )
                    score, detail = await score_test(test, text, tool_calls, config=config)
                    run_scores.append(score)
                    run_latencies.append(latency)
                    run_input_tokens.append(in_tok)
                    run_output_tokens.append(out_tok)
                    last_response = text
                    last_tool_calls = _serialize_tool_calls(tool_calls)
                    last_detail = detail
                except Exception as e:
                    tqdm.write(
                        f"  ✗ {model_id} / {test.id} 第{run_idx + 1}次失败: {e}"
                    )
                    run_scores.append(0)
                    run_latencies.append(0)
                    run_input_tokens.append(0)
                    run_output_tokens.append(0)
                    last_error = traceback.format_exc()

                # 控制速率：两次运行之间等待
                if run_idx < runs_per_test - 1:
                    await asyncio.sleep(rate_limit_delay)

            # 取中位数分数和延迟
            median_score = int(statistics.median(run_scores)) if run_scores else 0
            median_latency = int(statistics.median(run_latencies)) if run_latencies else 0
            total_input_tokens = sum(run_input_tokens)
            total_output_tokens = sum(run_output_tokens)

            # 构造 TestResult，使用 models.py 中定义的全部必填字段
            result = TestResult(
                test_id=test.id,
                dimension=test.dimension,
                model_id=model_id,
                score=median_score,
                max_score=test.max_score,
                response=last_response,
                tool_calls=last_tool_calls,
                latency_ms=median_latency,
                input_tokens=total_input_tokens,
                output_tokens=total_output_tokens,
                error=last_error,
                scoring_detail=(
                    f"运行{runs_per_test}次: {run_scores} → 中位数{median_score}\n{last_detail}"
                    if runs_per_test > 1 else last_detail
                ),
                run_scores=run_scores,
                difficulty=test.difficulty,
            )
            report.test_results.append(result)

            # 进度条更新：只显示通过/未通过，不显示分数
            status = "✓" if median_score >= 60 else "✗"
            q_bar.set_postfix_str(status)
            logger.debug(
                "  %s %s: %d/%d (%dms) [%s]",
                status, test.id, median_score, test.max_score, median_latency,
                ",".join(str(s) for s in run_scores),
            )

            # 题目间间隔
            await asyncio.sleep(rate_limit_delay)

        # 汇总维度得分，附加元数据
        _compute_dimension_scores(report, active_dims)
        report.meta = meta
        reports.append(report)

        # 回调：每个模型跑完立即触发（用于增量保存）
        if on_model_complete:
            try:
                on_model_complete(report)
            except Exception as e:
                logger.warning("[Benchmark] on_model_complete 回调失败: %s", e)

    return reports


def _compute_dimension_scores(report: ModelReport, dimensions: set[str]) -> None:
    """计算每个维度的加权平均分并转换为 1-5 等级

    权重映射（按难度）：
      easy=0.5, medium=1.0, hard=1.5, expert=2.0

    等级映射规则（与 ARCHITECTURE.md 保持一致）：
      >= 85 → 5
      >= 65 → 4
      >= 45 → 3
      >= 25 → 2
      <  25 → 1
    """
    difficulty_weights = {
        "easy": 0.5,
        "medium": 1.0,
        "hard": 1.5,
        "expert": 2.0,
    }

    for dim in dimensions:
        dim_results = [r for r in report.test_results if r.dimension == dim]
        if not dim_results:
            continue

        # 加权平均：Σ(score × weight) / Σ(weight)
        weighted_sum = 0.0
        weight_total = 0.0
        for r in dim_results:
            w = difficulty_weights.get(r.difficulty, 1.0)
            weighted_sum += r.score * w
            weight_total += w

        avg = weighted_sum / weight_total if weight_total > 0 else 0.0
        report.dimension_scores[dim] = round(avg, 1)

        # 映射到 1-5 等级
        if avg >= 85:
            grade = 5
        elif avg >= 65:
            grade = 4
        elif avg >= 45:
            grade = 3
        elif avg >= 25:
            grade = 2
        else:
            grade = 1
        report.dimension_grades[dim] = grade

    # 计算平均延迟（排除延迟为 0 的失败记录）
    latencies = [r.latency_ms for r in report.test_results if r.latency_ms > 0]
    report.avg_latency_ms = int(sum(latencies) / len(latencies)) if latencies else 0
    report.error_count = sum(1 for r in report.test_results if r.error)


def _serialize_tool_calls(tool_calls) -> list | None:
    """将 tool_calls 序列化为可 JSON 存储的格式

    支持两种输入格式：
    - OpenAI SDK 对象（有 .function 属性）
    - 普通字典
    """
    if not tool_calls:
        return None
    result = []
    for tc in tool_calls:
        if hasattr(tc, "function"):
            # OpenAI SDK 对象格式
            result.append({
                "id": getattr(tc, "id", ""),
                "function": {
                    "name": tc.function.name,
                    "arguments": tc.function.arguments,
                },
            })
        elif isinstance(tc, dict):
            result.append(tc)
    return result


async def _call_with_retry(call_fn, model_id, config, test, progress_bar, max_retries=3):
    """带速率限制自动退避的 LLM 调用

    遇到 429/RateLimitError 时自动等待并重试，最多 max_retries 次。
    """
    for attempt in range(max_retries + 1):
        try:
            return await call_fn(
                model_id, config,
                prompt=test.prompt,
                system_prompt=test.system_prompt,
                tools=test.tools,
            )
        except Exception as e:
            err_str = str(e).lower()
            is_rate_limit = "rate" in err_str or "429" in err_str or "too many" in err_str
            if is_rate_limit and attempt < max_retries:
                wait = 10 * (attempt + 1)  # 10s, 20s, 30s
                tqdm.write(f"  ⏳ {model_id} 触发速率限制，等待 {wait}s 后重试 ({attempt+1}/{max_retries})")
                await asyncio.sleep(wait)
                continue
            raise
