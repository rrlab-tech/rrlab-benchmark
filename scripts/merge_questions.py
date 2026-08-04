#!/usr/bin/env python3
"""合并 R1 和 Kimi 生成的题库，去重后输出为 Python cases 文件

去重规则（8 对）：
1. 保留 Kimi math_02，淘汰 R1 math_01
2. 保留 R1 logic_01，淘汰 Kimi logic_01
3. 保留 Kimi if_02，淘汰 R1 ins_02
4. 保留 R1 tool_01，淘汰 Kimi tool_01
5. 保留 Kimi cwri_03，淘汰 R1 chw_02
6. 保留 R1 kbiz_01，淘汰 Kimi kbiz_01
7. 保留 Kimi reas_03，淘汰 R1 rsn_02
8. 保留 Kimi reas_02，淘汰 R1 rsn_01
"""

import re
import yaml
import textwrap
from pathlib import Path
from collections import defaultdict

BASE = Path(__file__).resolve().parent.parent

# ── 淘汰列表 ──
# (source, original_id) → 被淘汰的题
REMOVE_SET = {
    ("r1", "math_01"),
    ("kimi", "logic_01"),
    ("r1", "ins_02"),
    ("kimi", "tool_01"),
    ("r1", "chw_02"),
    ("kimi", "kbiz_01"),
    ("r1", "rsn_02"),
    ("r1", "rsn_01"),
}

# ── 维度 ID 前缀 → 标准维度名 映射 ──
ID_TO_DIM = {
    "coding": "coding",
    "math": "math_reasoning",
    "logic": "logic",
    "if": "instruction_following",
    "ins": "instruction_following",
    "instruct": "instruction_following",
    "ltxt": "long_context",
    "long": "long_context",
    "tool": "agent_tool_use",
    "cwri": "chinese_writing",
    "chw": "chinese_writing",
    "reas": "reasoning",
    "rsn": "reasoning",
    "ktech": "knowledge_tech",
    "kbiz": "knowledge_business",
    "klegal": "knowledge_legal",
    "kleg": "knowledge_legal",
    "kmed": "knowledge_medical",
}

# ── 维度 → Python 变量名 ──
DIM_TO_VAR = {
    "coding": "CODING_TESTS",
    "math_reasoning": "MATH_TESTS",
    "logic": "LOGIC_TESTS",
    "instruction_following": "INSTRUCTION_FOLLOWING_TESTS",
    "long_context": "LONG_CONTEXT_TESTS",
    "agent_tool_use": "TOOL_USE_TESTS",
    "chinese_writing": "WRITING_TESTS",
    "reasoning": "REASONING_TESTS",
    "knowledge_tech": "KNOWLEDGE_TECH_TESTS",
    "knowledge_business": "KNOWLEDGE_BUSINESS_TESTS",
    "knowledge_legal": "KNOWLEDGE_LEGAL_TESTS",
    "knowledge_medical": "KNOWLEDGE_MEDICAL_TESTS",
}

# ── 维度 → Python 文件名 ──
DIM_TO_FILE = {
    "coding": "coding.py",
    "math_reasoning": "math_reasoning.py",
    "logic": "logic.py",
    "instruction_following": "instruction_following.py",
    "long_context": "long_context.py",
    "agent_tool_use": "agent_tool_use.py",
    "chinese_writing": "chinese_writing.py",
    "reasoning": "reasoning.py",
    "knowledge_tech": "knowledge_tech.py",
    "knowledge_business": "knowledge_business.py",
    "knowledge_legal": "knowledge_legal.py",
    "knowledge_medical": "knowledge_medical.py",
}


def parse_yaml_questions(filepath: Path) -> list[dict]:
    """从生成的 YAML 文件中提取所有题目

    文件格式是 Markdown 包裹的 YAML，prompt 内部可能嵌套 ``` 代码块。
    策略：去掉非缩进的 Markdown 标记行，保留缩进内的（属于 prompt 内容）。
    """
    text = filepath.read_text(encoding="utf-8")
    lines = text.split("\n")
    cleaned = []
    for line in lines:
        stripped = line.strip()
        # 跳过非缩进的 Markdown 代码块标记（```yaml 或 ```）
        if stripped in ("```yaml", "```") and not line.startswith("    "):
            continue
        # 跳过批次分隔注释行
        if stripped.startswith("# ── "):
            continue
        cleaned.append(line)

    yaml_text = "\n".join(cleaned)

    try:
        result = yaml.safe_load(yaml_text)
        if isinstance(result, list):
            return result
    except yaml.YAMLError as e:
        print(f"  YAML 解析失败: {e}")

    return []


def get_dimension(q: dict) -> str:
    """从题目的 dimension 或 id 推断标准维度名"""
    # 优先用 dimension 字段
    dim = q.get("dimension", "")
    if dim in DIM_TO_VAR:
        return dim
    # 从 id 推断
    qid = q.get("id", "")
    prefix = qid.split("_")[0]
    return ID_TO_DIM.get(prefix, dim)


def should_remove(source: str, qid: str) -> bool:
    """检查是否在淘汰列表中"""
    return (source, qid) in REMOVE_SET


def escape_string(s: str, keep_newlines: bool = False) -> str:
    """转义字符串中的特殊字符，用于 Python 源码"""
    s = s.replace("\\", "\\\\")
    s = s.replace('"', '\\"')
    if not keep_newlines:
        s = s.replace("\n", "\\n")
        s = s.replace("\r", "\\r")
        s = s.replace("\t", "\\t")
    return s


def format_prompt(prompt: str, indent: int = 8) -> str:
    """格式化 prompt 为 Python 多行字符串"""
    lines = prompt.rstrip().split("\n")
    if len(lines) == 1:
        return f'"{escape_string(lines[0])}"'

    # 使用括号包裹的多行字符串
    parts = []
    for i, line in enumerate(lines):
        escaped = escape_string(line)
        if i < len(lines) - 1:
            parts.append(f'"{escaped}\\n"')
        else:
            parts.append(f'"{escaped}"')

    indent_str = " " * indent
    result = "(\n"
    for part in parts:
        result += f"{indent_str}{part}\n"
    result += " " * (indent - 4) + ")"
    return result


def format_rubric(rubric: list) -> str:
    """格式化 rubric 列表"""
    items = []
    for item in rubric:
        if isinstance(item, list) and len(item) == 2:
            desc, score = item
            items.append(f'            ("{escape_string(str(desc))}", {score}),')
        elif isinstance(item, dict):
            for desc, score in item.items():
                items.append(f'            ("{escape_string(str(desc))}", {score}),')
    return "[\n" + "\n".join(items) + "\n        ]"


def format_keywords(keywords: list) -> str:
    """格式化关键词列表"""
    items = []
    for kw in keywords:
        items.append(f'"{escape_string(str(kw))}"')
    if len(items) <= 3:
        return "[" + ", ".join(items) + "]"
    result = "[\n"
    for item in items:
        result += f"            {item},\n"
    result += "        ]"
    return result


def format_tool_params(params: dict) -> str:
    """格式化工具参数字典"""
    items = []
    for k, v in params.items():
        if isinstance(v, str):
            items.append(f'"{k}": "{escape_string(v)}"')
        elif isinstance(v, list):
            list_items = ", ".join(f'"{escape_string(str(x))}"' if isinstance(x, str) else str(x) for x in v)
            items.append(f'"{k}": [{list_items}]')
        elif isinstance(v, bool):
            items.append(f'"{k}": {str(v)}')
        elif isinstance(v, (int, float)):
            items.append(f'"{k}": {v}')
        else:
            items.append(f'"{k}": "{escape_string(str(v))}"')
    return "{" + ", ".join(items) + "}"


def format_code_test_cases(cases: list) -> str:
    """格式化 code_test_cases"""
    items = []
    for case in cases:
        inp = escape_string(str(case.get("input", "")))
        exp = escape_string(str(case.get("expected", "")))
        items.append(f'            {{"input": "{inp}", "expected": "{exp}"}},')
    return "[\n" + "\n".join(items) + "\n        ]"


def format_format_rules(rules) -> str:
    """格式化 format_rules"""
    if isinstance(rules, list):
        # 转为字典格式
        items = []
        for i, rule in enumerate(rules):
            items.append(f'            "rule_{i+1}": "{escape_string(str(rule))}"')
        return "{\n" + ",\n".join(items) + ",\n        }"
    elif isinstance(rules, dict):
        items = []
        for k, v in rules.items():
            if isinstance(v, bool):
                items.append(f'            "{k}": {str(v)}')
            else:
                items.append(f'            "{k}": "{escape_string(str(v))}"')
        return "{\n" + ",\n".join(items) + ",\n        }"
    return "None"


def question_to_testcase(q: dict, new_id: str, dimension: str) -> str:
    """将一道题转换为 Python TestCase(...) 代码"""
    lines = []
    lines.append("    TestCase(")
    lines.append(f'        id="{new_id}",')
    lines.append(f'        dimension="{dimension}",')

    # prompt
    prompt = q.get("prompt", "")
    lines.append(f"        prompt={format_prompt(prompt)},")

    # scoring_type
    scoring_type = q.get("scoring_type", "rubric")
    lines.append(f'        scoring_type="{scoring_type}",')

    # 根据 scoring_type 添加对应字段
    if scoring_type == "exact":
        answer = q.get("expected_answer", "")
        lines.append(f'        expected_answer="{escape_string(str(answer))}",')

    elif scoring_type == "keyword":
        keywords = q.get("expected_keywords", [])
        lines.append(f"        expected_keywords={format_keywords(keywords)},")

    elif scoring_type == "rubric":
        rubric = q.get("rubric", [])
        lines.append(f"        rubric={format_rubric(rubric)},")

    elif scoring_type == "tool_call":
        tool_name = q.get("expected_tool_name", "")
        tool_params = q.get("expected_tool_params", {})
        lines.append(f'        expected_tool_name="{escape_string(tool_name)}",')
        lines.append(f"        expected_tool_params={format_tool_params(tool_params)},")

    elif scoring_type == "code_test":
        cases = q.get("code_test_cases", [])
        lines.append(f"        code_test_cases={format_code_test_cases(cases)},")

    elif scoring_type == "format_check":
        rules = q.get("format_rules", {})
        lines.append(f"        format_rules={format_format_rules(rules)},")

    # difficulty
    difficulty = q.get("difficulty", "medium")
    lines.append(f'        difficulty="{difficulty}",')

    lines.append("    ),")
    return "\n".join(lines)


def generate_cases_file(dimension: str, var_name: str, questions: list[dict]) -> str:
    """生成一个维度的完整 Python 文件"""
    # 统计难度分布
    diff_counts = defaultdict(int)
    for q in questions:
        diff_counts[q.get("difficulty", "medium")] += 1
    diff_str = " + ".join(f"{c} {d}" for d, c in sorted(diff_counts.items(), key=lambda x: ["easy", "medium", "hard", "expert"].index(x[0])))

    # 统计来源
    sources = defaultdict(int)
    for q in questions:
        sources[q.get("_source", "unknown")] += 1
    source_str = "、".join(f"{s} {c}题" for s, c in sources.items())

    header = f'''"""RRLab Benchmark V2 — {dimension} 维度（{len(questions)} 题）

由 R1 + Kimi 联合出题，去重合并。
难度分布：{diff_str}
来源：{source_str}
"""

from benchmark.models import TestCase


{var_name}: list[TestCase] = [
'''

    # 生成每道题
    test_blocks = []
    for i, q in enumerate(questions):
        source_tag = q.get("_source", "unknown")
        original_id = q.get("id", "")
        new_id = f"{dimension.split('_')[0]}_{i+1:02d}" if "_" not in dimension else f"{'_'.join(w[0] for w in dimension.split('_'))}_{i+1:02d}"

        # 更好的 ID 命名
        dim_prefix_map = {
            "coding": "code",
            "math_reasoning": "math",
            "logic": "logic",
            "instruction_following": "instruct",
            "long_context": "long",
            "agent_tool_use": "tool",
            "chinese_writing": "write",
            "reasoning": "reason",
            "knowledge_tech": "ktech",
            "knowledge_business": "kbiz",
            "knowledge_legal": "klegal",
            "knowledge_medical": "kmed",
        }
        prefix = dim_prefix_map.get(dimension, dimension[:4])
        new_id = f"{prefix}_{i+1:02d}"

        comment = f"    # [{source_tag}] 原始ID: {original_id}"
        block = comment + "\n" + question_to_testcase(q, new_id, dimension)
        test_blocks.append(block)

    body = "\n\n".join(test_blocks)
    footer = "\n]\n"

    return header + body + footer


def main():
    r1_file = BASE / "data" / "generated_questions" / "deepseek_deepseek-reasoner_20260317_190833.yaml"
    kimi_file = BASE / "data" / "generated_questions" / "kimi_kimi-k2-thinking_20260317_195239.yaml"

    print("=== 解析 R1 题库 ===")
    r1_questions = parse_yaml_questions(r1_file)
    print(f"  R1: {len(r1_questions)} 题")

    print("=== 解析 Kimi 题库 ===")
    kimi_questions = parse_yaml_questions(kimi_file)
    print(f"  Kimi: {len(kimi_questions)} 题")

    # 标记来源
    for q in r1_questions:
        q["_source"] = "R1"
    for q in kimi_questions:
        q["_source"] = "Kimi"

    # 去重
    print("\n=== 去重 ===")
    filtered_r1 = []
    for q in r1_questions:
        qid = q.get("id", "")
        if should_remove("r1", qid):
            print(f"  淘汰 R1: {qid}")
        else:
            filtered_r1.append(q)

    filtered_kimi = []
    for q in kimi_questions:
        qid = q.get("id", "")
        if should_remove("kimi", qid):
            print(f"  淘汰 Kimi: {qid}")
        else:
            filtered_kimi.append(q)

    all_questions = filtered_r1 + filtered_kimi
    print(f"\n  去重后总计: {len(all_questions)} 题")

    # 按维度分组
    dim_groups = defaultdict(list)
    for q in all_questions:
        dim = get_dimension(q)
        if not dim:
            print(f"  警告: 无法识别维度 - id={q.get('id')}, dimension={q.get('dimension')}")
            continue
        dim_groups[dim].append(q)

    # 按难度排序（每个维度内）
    difficulty_order = {"easy": 0, "medium": 1, "hard": 2, "expert": 3}
    for dim in dim_groups:
        dim_groups[dim].sort(key=lambda q: (
            difficulty_order.get(q.get("difficulty", "medium"), 1),
            q.get("_source", ""),
            q.get("id", ""),
        ))

    print("\n=== 各维度题数 ===")
    total = 0
    for dim in sorted(dim_groups.keys()):
        count = len(dim_groups[dim])
        total += count
        sources = defaultdict(int)
        for q in dim_groups[dim]:
            sources[q["_source"]] += 1
        src_str = ", ".join(f"{s}:{c}" for s, c in sources.items())
        print(f"  {dim}: {count} 题 ({src_str})")
    print(f"  总计: {total} 题")

    # 生成 Python 文件
    cases_dir = BASE / "benchmark" / "cases"
    print(f"\n=== 生成 Python cases 文件 → {cases_dir} ===")

    generated_dims = []
    for dim, questions in sorted(dim_groups.items()):
        var_name = DIM_TO_VAR.get(dim)
        filename = DIM_TO_FILE.get(dim)
        if not var_name or not filename:
            print(f"  跳过未知维度: {dim}")
            continue

        content = generate_cases_file(dim, var_name, questions)
        filepath = cases_dir / filename
        filepath.write_text(content, encoding="utf-8")
        print(f"  ✓ {filename}: {len(questions)} 题")
        generated_dims.append(dim)

    # 更新 __init__.py
    print("\n=== 更新 __init__.py ===")
    init_imports = []
    all_tests_parts = []
    dimensions_list = []

    # 按固定顺序
    dim_order = [
        "coding", "math_reasoning", "logic", "instruction_following",
        "long_context", "agent_tool_use", "chinese_writing", "reasoning",
        "knowledge_tech", "knowledge_business", "knowledge_legal", "knowledge_medical",
    ]

    for dim in dim_order:
        if dim not in generated_dims:
            continue
        filename = DIM_TO_FILE[dim].replace(".py", "")
        var_name = DIM_TO_VAR[dim]
        init_imports.append(f"from benchmark.cases.{filename} import {var_name}")
        all_tests_parts.append(f"    + {var_name}")
        dimensions_list.append(f'    "{dim}",')

    # 第一个 + 改为空格
    if all_tests_parts:
        all_tests_parts[0] = all_tests_parts[0].replace("+ ", "  ")

    init_content = f'''"""测试用例汇总 — R1 + Kimi 合并题库（{total} 题）"""

{chr(10).join(init_imports)}

ALL_TESTS = (
{chr(10).join(all_tests_parts)}
)

DIMENSIONS = [
{chr(10).join(dimensions_list)}
]
'''

    init_path = cases_dir / "__init__.py"
    init_path.write_text(init_content, encoding="utf-8")
    print(f"  ✓ __init__.py 已更新")

    # 同时输出合并后的 YAML 供参考
    merged_yaml_path = BASE / "data" / "generated_questions" / "merged_68_questions.yaml"
    merged_data = []
    for dim in dim_order:
        if dim not in dim_groups:
            continue
        for q in dim_groups[dim]:
            q_copy = {k: v for k, v in q.items() if not k.startswith("_")}
            q_copy["dimension"] = dim
            merged_data.append(q_copy)

    with open(merged_yaml_path, "w", encoding="utf-8") as f:
        f.write(f"# R1 + Kimi 合并去重题库\n")
        f.write(f"# 总计 {total} 题，{len(generated_dims)} 个维度\n")
        f.write(f"# 生成时间: 2026-03-17\n\n")
        yaml.dump(merged_data, f, allow_unicode=True, default_flow_style=False, sort_keys=False)
    print(f"  ✓ 合并 YAML: {merged_yaml_path.name}")

    print("\n=== 完成 ===")


if __name__ == "__main__":
    main()
