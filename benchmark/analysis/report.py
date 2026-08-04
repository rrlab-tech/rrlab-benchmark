"""Markdown 评测报告生成

从 ModelReport 列表生成完整的 Markdown 格式评测报告，包含：
- 总分排名表
- 性价比排名（如有配置）
- 维度得分对比表
- 详细测试结果（按维度分组）
"""

from __future__ import annotations

import logging
from datetime import datetime

logger = logging.getLogger("benchmark.analysis.report")

# 维度权重（方案 B：高区分度维度加权，知识类降权）
# 设计依据：agent_tool_use / coding / math 模型间差异最大，知识类差异最小
DIMENSION_WEIGHTS: dict[str, float] = {
    "agent_tool_use":       3.0,
    "coding":               2.0,
    "math_reasoning":       2.0,
    "logic":                1.5,
    "instruction_following": 1.5,
    "long_context":         1.5,
    "chinese_writing":      1.0,
    "reasoning":            1.5,
    "knowledge_tech":       1.0,
    "knowledge_business":   0.5,
    "knowledge_legal":      0.5,
    "knowledge_medical":    0.5,
}


def _weighted_avg(dimension_scores: dict) -> float:
    """按 DIMENSION_WEIGHTS 计算加权均分"""
    total_score = 0.0
    total_weight = 0.0
    for dim, score in dimension_scores.items():
        w = DIMENSION_WEIGHTS.get(dim, 1.0)
        total_score += score * w
        total_weight += w
    return total_score / total_weight if total_weight > 0 else 0.0


def generate_report(
    reports: list,
    config: dict | None = None,
    quick: bool = False,
) -> str:
    """生成 Markdown 格式的评测报告

    Args:
        reports: ModelReport 列表（来自 runner.py 的 run_benchmark 返回值）
        config: 合并后的配置字典（用于计算性价比指数），None 则跳过性价比排名
        quick: 是否为快速模式（影响报告标注）

    Returns:
        完整的 Markdown 格式报告字符串
    """
    from benchmark.cases import DIMENSIONS

    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    # 取第一个模型的测试题数作为总题数（所有模型题目相同）
    total_tests = sum(len(r.test_results) for r in reports[:1]) if reports else 0

    lines = [
        "# RRLab Benchmark V2 — 评测报告",
        "",
        f"- 测试时间: {now}",
        f"- 测试模型: {len(reports)} 个",
        f"- 测试题数: {total_tests} 道{'（快速模式）' if quick else ''}",
        f"- Benchmark 版本: 2.0",
        f"- 总分计算: 维度加权均分（agent_tool_use×3 / coding·math×2 / logic·指令·长文×1.5 / 写作·技术×1 / 知识类×0.5）",
        "",
    ]

    # ── 一、总分排名表 ──
    lines.append("## 一、总分排名\n")
    lines.append("| 排名 | 模型 | 总均分 | 平均延迟 | Token 消耗 | 错误数 |")
    lines.append("|------|------|--------|---------|-----------|--------|")

    sorted_reports = sorted(
        reports,
        key=lambda r: _weighted_avg(r.dimension_scores),
        reverse=True,
    )
    for rank, r in enumerate(sorted_reports, 1):
        avg = _weighted_avg(r.dimension_scores)
        # 汇总该模型所有题目的 token 消耗
        total_in = sum(tr.input_tokens for tr in r.test_results)
        total_out = sum(tr.output_tokens for tr in r.test_results)
        token_str = f"{total_in + total_out:,}" if (total_in + total_out) > 0 else "-"
        lines.append(
            f"| {rank} | {r.model_id} | {avg:.1f} | {r.avg_latency_ms}ms | {token_str} | {r.error_count} |"
        )

    # ── 二、性价比排名（如果有配置） ──
    has_value_index = False
    if config:
        from benchmark.analysis.value_index import compute_all_value_indices

        value_indices = compute_all_value_indices(sorted_reports, config)
        if value_indices:
            has_value_index = True
            lines.append("\n## 二、性价比排名\n")
            lines.append("| 排名 | 模型 | 性价比指数 | 均分 |")
            lines.append("|------|------|-----------|------|")

            sorted_vi = sorted(value_indices.items(), key=lambda x: x[1], reverse=True)
            for rank, (model_id, vi) in enumerate(sorted_vi, 1):
                r = next((r for r in sorted_reports if r.model_id == model_id), None)
                avg = (
                    _weighted_avg(r.dimension_scores)
                    if r
                    else 0
                )
                lines.append(f"| {rank} | {model_id} | {vi:.2f} | {avg:.1f} |")

    # ── 三（或二）、维度得分对比表 ──
    # 维度中文标签映射
    dim_labels = {
        "coding": "代码能力",
        "math_reasoning": "数学推理",
        "logic": "形式逻辑",
        "instruction_following": "指令遵循",
        "long_context": "长文本",
        "agent_tool_use": "工具调用",
        "chinese_writing": "中文写作",
        "reasoning": "综合推理",
        "knowledge_tech": "技术知识",
        "knowledge_business": "商业知识",
        "knowledge_legal": "法律知识",
        "knowledge_medical": "医学知识",
    }

    section_num = "三" if has_value_index else "二"
    lines.append(f"\n## {section_num}、维度得分对比\n")

    # 只显示实际评测的维度（从 DIMENSIONS 列表中过滤）
    active_dims = []
    for dim in DIMENSIONS:
        if any(dim in r.dimension_scores for r in sorted_reports):
            active_dims.append(dim)

    header = "| 模型 | " + " | ".join(dim_labels.get(d, d) for d in active_dims) + " |"
    sep = "|------|" + "|".join(["-----:" for _ in active_dims]) + "|"
    lines.append(header)
    lines.append(sep)

    for r in sorted_reports:
        cells = []
        for dim in active_dims:
            raw = r.dimension_scores.get(dim, 0)
            grade = r.dimension_grades.get(dim, 0)
            cells.append(f"{raw:.0f} ({grade})")
        lines.append(f"| {r.model_id} | " + " | ".join(cells) + " |")

    lines.append(f"\n> 括号中数字为 1-5 等级（5=优秀, 4=良好, 3=中等, 2=较弱, 1=不足）")

    # ── 四（或三）、详细测试结果 ──
    next_section = "四" if has_value_index else "三"
    lines.append(f"\n## {next_section}、详细测试结果\n")

    for dim in active_dims:
        dim_label = dim_labels.get(dim, dim)
        lines.append(f"### {dim_label}\n")

        # 表头使用短模型名（去掉 provider 前缀）
        model_names = [
            r.model_id.split("/")[1] if "/" in r.model_id else r.model_id
            for r in sorted_reports
        ]
        lines.append("| 题目 | " + " | ".join(model_names) + " |")
        lines.append("|------|" + "|".join(["-----:" for _ in sorted_reports]) + "|")

        # 收集该维度下所有题目 ID（保持出现顺序）
        test_ids: list[str] = []
        for r in sorted_reports:
            for tr in r.test_results:
                if tr.dimension == dim and tr.test_id not in test_ids:
                    test_ids.append(tr.test_id)

        for tid in test_ids:
            cells = []
            for r in sorted_reports:
                tr = next((t for t in r.test_results if t.test_id == tid), None)
                if tr:
                    icon = "✓" if tr.score >= 60 else "△" if tr.score >= 30 else "✗"
                    cells.append(f"{icon} {tr.score}")
                else:
                    cells.append("-")
            lines.append(f"| {tid} | " + " | ".join(cells) + " |")
        lines.append("")

    return "\n".join(lines)
