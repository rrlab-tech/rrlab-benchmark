"""性价比指数计算

公式：value_index = avg_score / log2(avg_cost_per_m + 1)

其中：
- avg_score: 所有维度的平均分 (0-100)
- avg_cost_per_m: 输入输出价格的平均值（元/百万tokens）

指数越高表示性价比越好。免费模型（cost=0）的指数设为 avg_score（最大化）。
"""

from __future__ import annotations

import math
import logging

logger = logging.getLogger("benchmark.analysis.value_index")


def compute_value_index(
    dimension_scores: dict[str, float],
    cost_input_per_m: float,
    cost_output_per_m: float,
) -> float:
    """计算单个模型的性价比指数

    Args:
        dimension_scores: {维度名: 原始分(0-100)}，如 {"coding": 85.0, "math_reasoning": 72.5}
        cost_input_per_m: 输入价格（元/百万tokens），来自 providers.yaml
        cost_output_per_m: 输出价格（元/百万tokens），来自 providers.yaml

    Returns:
        性价比指数（越高越好），保留 2 位小数
    """
    if not dimension_scores:
        return 0.0

    avg_score = sum(dimension_scores.values()) / len(dimension_scores)
    avg_cost = (cost_input_per_m + cost_output_per_m) / 2

    if avg_cost <= 0:
        # 免费模型，性价比极高，直接返回均分
        return round(avg_score, 2)

    value = avg_score / math.log2(avg_cost + 1)
    return round(value, 2)


def compute_all_value_indices(
    reports: list,
    config: dict,
) -> dict[str, float]:
    """为所有评测模型计算性价比指数

    遍历 ModelReport 列表，从 config 中查找每个模型的定价信息，
    然后调用 compute_value_index 计算性价比指数。

    Args:
        reports: ModelReport 列表（来自 runner.py 的 run_benchmark 返回值）
        config: 合并后的配置字典（来自 llm_caller.load_config()），
                需要包含 providers 字段以查找模型定价

    Returns:
        {model_id: value_index}，如 {"deepseek/deepseek-chat": 28.56}
    """
    results = {}
    providers = config.get("providers", {})

    for report in reports:
        # model_id 格式为 "provider_id/model_name"，如 "deepseek/deepseek-chat"
        provider_id, model_name = report.model_id.split("/", 1)
        provider_config = providers.get(provider_id, {})

        # 从 providers.yaml 中查找模型定价
        cost_input = 0.0
        cost_output = 0.0
        for model_def in provider_config.get("models", []):
            if model_def.get("id") == model_name:
                cost_input = model_def.get("cost_input_per_m", 0.0)
                cost_output = model_def.get("cost_output_per_m", 0.0)
                break

        vi = compute_value_index(report.dimension_scores, cost_input, cost_output)
        results[report.model_id] = vi
        logger.debug(
            "[ValueIndex] %s: %.2f (cost: %.1f/%.1f)",
            report.model_id, vi, cost_input, cost_output,
        )

    return results
