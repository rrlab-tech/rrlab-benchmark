"""CLI 入口 — argparse 命令行接口

子命令：
    python -m benchmark run                          交互向导（无参数时）
    python -m benchmark run --models M --quick       直接运行（跳过向导）
    python -m benchmark config list                  列出所有可用模型
    python -m benchmark config set-key PROVIDER KEY  设置 API Key
    python -m benchmark config set-price P/M --input X --output Y  更新价格
    python -m benchmark config add-model --provider P --id M ...   添加新模型
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import sys
from pathlib import Path


# ─── 主入口 ──────────────────────────────────────────────────────────────────

def main():
    """CLI 主入口"""
    parser = argparse.ArgumentParser(
        description="RRLab Benchmark V2 — LLM 模型能力评测",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--verbose", action="store_true", help="详细日志输出")

    subparsers = parser.add_subparsers(dest="command", metavar="<命令>")

    # ── run 子命令 ──
    run_p = subparsers.add_parser("run", help="运行评测（无参数时进入交互向导）")
    run_p.add_argument("--models", type=str, default="",
                       help="测试模型，逗号分隔（如 deepseek/deepseek-chat,openai/gpt-4o）")
    run_p.add_argument("--dimensions", type=str, default="",
                       help="测试维度，逗号分隔（默认全部）")
    run_p.add_argument("--quick", action="store_true",
                       help="快速模式：每维度 5 题，运行 1 次")
    run_p.add_argument("--runs", type=int, default=0, metavar="N",
                       help="每题运行次数（覆盖配置文件；默认 0 表示使用 benchmark.yaml 的值）")
    run_p.add_argument("--config", type=str, default="",
                       help="官方 Provider 配置文件路径（默认 config/providers.yaml）")
    run_p.add_argument("--local-config", type=str, default="",
                       help="本地覆盖配置文件路径（默认 config/providers.local.yaml）")
    run_p.add_argument("--output", type=str, default="data/reports/benchmark_report.md",
                       help="报告输出路径")
    run_p.add_argument("--save-db", action="store_true",
                       help="将评分结果保存到 SQLite")

    # ── config 子命令 ──
    config_p = subparsers.add_parser("config", help="管理 Provider 配置（Key / 价格 / 模型）")
    config_sub = config_p.add_subparsers(dest="config_cmd", metavar="<操作>")

    # config list
    config_sub.add_parser("list", help="列出所有已知模型及价格")

    # config set-key <provider> <api_key>
    sk = config_sub.add_parser("set-key", help="设置 Provider API Key")
    sk.add_argument("provider", help="Provider ID（如 openai、kimi）")
    sk.add_argument("api_key", help="API Key")

    # config set-price <provider/model> --input X --output Y
    sp = config_sub.add_parser("set-price", help="更新模型价格（写入本地配置）")
    sp.add_argument("model", help="provider/model_id（如 openai/gpt-4o）")
    sp.add_argument("--input", type=float, required=True, dest="cost_input",
                    metavar="¥/M", help="输入价格（元/百万 token）")
    sp.add_argument("--output", type=float, required=True, dest="cost_output",
                    metavar="¥/M", help="输出价格（元/百万 token）")

    # config add-model
    am = config_sub.add_parser("add-model", help="添加新模型到本地配置")
    am.add_argument("--provider", required=True, help="Provider ID")
    am.add_argument("--id", required=True, dest="model_id", help="模型 API ID")
    am.add_argument("--name", required=True, help="显示名称")
    am.add_argument("--input", type=float, required=True, dest="cost_input",
                    metavar="¥/M", help="输入价格（元/百万 token）")
    am.add_argument("--output", type=float, required=True, dest="cost_output",
                    metavar="¥/M", help="输出价格（元/百万 token）")
    am.add_argument("--context", type=int, default=128, metavar="K",
                    help="上下文窗口大小（单位 K，默认 128）")

    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.WARNING,
        format="%(asctime)s [%(name)s] %(levelname)s %(message)s",
    )
    # 压制 LiteLLM / httpx 的日志噪音，避免冲乱进度条
    if not args.verbose:
        for noisy in ("LiteLLM", "litellm", "httpx", "httpcore", "openai"):
            logging.getLogger(noisy).setLevel(logging.WARNING)

    if args.command == "config":
        _cmd_config(args)
    elif args.command == "run" or args.command is None:
        _cmd_run(args)
    else:
        parser.print_help()


# ─── run 命令 ────────────────────────────────────────────────────────────────

def _cmd_run(args):
    """执行评测：有 --models 时直接运行，否则进入交互向导"""
    from benchmark.llm_caller import load_config

    kwargs = {}
    if hasattr(args, "config") and args.config:
        kwargs["providers_path"] = args.config
    if hasattr(args, "local_config") and args.local_config:
        kwargs["local_path"] = args.local_config

    config = load_config(**kwargs)

    # 有 --models 参数：直接运行，跳过向导
    if hasattr(args, "models") and args.models:
        model_ids = [m.strip() for m in args.models.split(",") if m.strip()]
        dimensions = (
            [d.strip() for d in args.dimensions.split(",") if d.strip()]
            if hasattr(args, "dimensions") and args.dimensions else None
        )
        quick = getattr(args, "quick", False)
        runs = getattr(args, "runs", 0)
        _run_benchmark(
            config=config,
            model_ids=model_ids,
            dimensions=dimensions,
            quick=quick,
            runs=runs,
            output=getattr(args, "output", "data/reports/benchmark_report.md"),
            save_db=getattr(args, "save_db", False),
        )
        return

    # 无 --models：进入交互向导
    # --dimensions 参数在向导模式下同样生效（可提前指定只跑哪些维度）
    dimensions_from_args = (
        [d.strip() for d in args.dimensions.split(",") if d.strip()]
        if hasattr(args, "dimensions") and args.dimensions else None
    )
    result = _interactive_run_wizard(config, preset_dimensions=dimensions_from_args)
    if result is None:
        return
    model_ids, quick, runs_override, selected_dimensions = result
    _run_benchmark(
        config=config,
        model_ids=model_ids,
        dimensions=selected_dimensions,
        quick=quick,
        runs=runs_override or getattr(args, "runs", 0),
        output=getattr(args, "output", "data/reports/benchmark_report.md"),
        save_db=getattr(args, "save_db", False),
    )


def _save_responses_json(partial_dir: Path, report) -> None:
    """将单个模型的完整 response 保存为 JSON（用于后续换裁判重新评分）"""
    import json
    safe = report.model_id.replace("/", "__")
    data = []
    for tr in report.test_results:
        data.append({
            "test_id": tr.test_id,
            "dimension": tr.dimension,
            "model_id": tr.model_id,
            "score": tr.score,
            "run_scores": tr.run_scores,
            "response": tr.response,
            "tool_calls": tr.tool_calls,
            "latency_ms": tr.latency_ms,
            "input_tokens": tr.input_tokens,
            "output_tokens": tr.output_tokens,
            "error": tr.error,
            "scoring_detail": tr.scoring_detail,
            "difficulty": tr.difficulty,
        })
    out = partial_dir / f"{safe}_responses.json"
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _run_benchmark(config, model_ids, dimensions, quick, runs, output, save_db):
    """执行评测主流程（向导完成后调用）"""
    from benchmark.runner import run_benchmark
    from benchmark.analysis.report import generate_report
    from datetime import datetime
    from tqdm import tqdm

    if quick:
        mode_str = "快速（每维度 5 题，运行 1 次）"
    elif runs > 0:
        mode_str = f"完整（每维度 15 题，运行 {runs} 次）"
    else:
        mode_str = "完整（每题 3 次取中位数）"

    print("\n" + "=" * 60)
    print("  RRLab Benchmark V2")
    print("=" * 60)
    print(f"  模型: {model_ids}")
    print(f"  维度: {dimensions or '全部维度'}")
    print(f"  模式: {mode_str}")
    print("=" * 60 + "\n")

    # ── 创建本次运行的专属目录，随跑随存 ──
    run_ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    partial_dir = Path("data/reports") / f"run_{run_ts}"
    partial_dir.mkdir(parents=True, exist_ok=True)

    completed: list = []

    def _on_model_complete(report):
        completed.append(report)
        safe = report.model_id.replace("/", "__")
        try:
            single_md = generate_report([report], config=config, quick=quick)
            (partial_dir / f"{safe}.md").write_text(single_md, encoding="utf-8")
            summary_md = generate_report(completed, config=config, quick=quick)
            (partial_dir / "_summary.md").write_text(summary_md, encoding="utf-8")
            # 自动保存完整 response 到 JSON（用于后续重新评分）
            _save_responses_json(partial_dir, report)
            tqdm.write(f"  [已保存] {safe}.md + responses  ({len(completed)}/{len(model_ids)} 模型完成)")
        except Exception as e:
            tqdm.write(f"  [保存失败] {safe}: {e}")

    reports = asyncio.run(run_benchmark(
        config=config,
        model_ids=model_ids,
        dimensions=dimensions,
        quick=quick,
        runs_override=runs,
        on_model_complete=_on_model_complete,
    ))

    # 同时保存完整汇总报告到原始路径（兼容旧行为）
    report_md = generate_report(reports, config=config, quick=quick)
    output_path = Path(output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(report_md, encoding="utf-8")
    print(f"\n完整报告: {output_path}")
    print(f"分模型报告目录: {partial_dir}/")

    _print_summary(reports)

    # 默认保存到 SQLite（完整 response，支持后续重新评分）
    try:
        from benchmark.store import create_run, finish_run, save_per_case_results
        run_id = create_run(
            model_ids=[r.model_id for r in reports],
            dimensions=list(reports[0].dimension_scores.keys()) if reports else [],
        )
        finish_run(run_id, reports)
        save_per_case_results(run_id, reports)
        print(f"已保存到数据库: {run_id}")
    except Exception as e:
        print(f"数据库保存失败（不影响报告）: {e}")


# ─── 交互向导 ─────────────────────────────────────────────────────────────────

def _interactive_run_wizard(config: dict, preset_dimensions: list[str] | None = None) -> tuple[list[str], bool] | None:
    """交互式评测向导

    引导用户选择 Provider / 填写 API Key / 选择模型 / 选择模式 / 确认费用。

    Args:
        config: 合并后的配置字典
        preset_dimensions: 通过 --dimensions 预设的维度列表，None 表示全部维度

    Returns:
        (selected_model_ids, quick, runs_override) 或 None（用户取消时）
    """
    try:
        import questionary
    except ImportError:
        print(
            "\n交互向导需要 questionary 库。\n"
            "请执行：pip install questionary\n"
            "或直接使用：python -m benchmark run --models <model_id> [--quick]\n"
        )
        return None

    from benchmark.config_manager import ConfigManager

    providers = config.get("providers", {})
    mgr = ConfigManager()

    # ── 步骤 1：选择 Provider ──
    available = [
        (pid, pconf)
        for pid, pconf in providers.items()
        if isinstance(pconf, dict) and pconf.get("models")
    ]
    if not available:
        print("providers.yaml 中没有可用的 Provider，请检查配置。")
        return None

    choices = [
        questionary.Choice(
            title=f"{pid:<12s}  {'✓ 已配置 API Key' if pconf.get('api_key') else '⚠  未填 API Key'}",
            value=pid,
            checked=bool(pconf.get("api_key") and pconf.get("enabled")),
        )
        for pid, pconf in available
    ]

    selected_providers = questionary.checkbox(
        "选择要测试的 Provider（空格选择，↑↓移动，回车确认）：",
        choices=choices,
    ).ask()

    if not selected_providers:
        print("未选择任何 Provider，退出。")
        return None

    # ── 步骤 2：补充缺失的 API Key ──
    for pid in selected_providers:
        pconf = providers.get(pid, {})
        if not pconf.get("api_key"):
            key = questionary.password(f"请输入 {pid} 的 API Key：").ask()
            if key:
                mgr.set_api_key(pid, key)
                providers[pid]["api_key"] = key  # 内存中同步更新

    # ── 步骤 3：选择模型 ──
    selected_models: list[str] = []
    for pid in selected_providers:
        pconf = providers.get(pid, {})
        if not pconf.get("api_key"):
            print(f"  跳过 {pid}（无 API Key）")
            continue

        models = pconf.get("models", [])
        if not models:
            continue

        model_choices = []
        for m in models:
            cost_in = m.get("cost_input_per_m", 0)
            cost_out = m.get("cost_output_per_m", 0)
            ctx = m.get("max_context_k", 128)
            warn = " ⚠️ 输出贵" if cost_out >= 50 else ""
            free = " 🆓" if cost_in == 0 and cost_out == 0 else ""
            title = (
                f"{m['id']:<40s}"
                f" ¥{cost_in:.1f}/¥{cost_out:.1f} per M"
                f"  {ctx}K ctx"
                f"{warn}{free}"
            )
            model_choices.append(
                questionary.Choice(title=title, value=f"{pid}/{m['id']}")
            )

        chosen = questionary.checkbox(
            f"选择 {pid} 下要测试的模型：",
            choices=model_choices,
        ).ask()

        if chosen:
            selected_models.extend(chosen)

    if not selected_models:
        print("未选择任何模型，退出。")
        return None

    # ── 步骤 4：选择维度（preset_dimensions 已指定时跳过）──
    if preset_dimensions:
        selected_dimensions = preset_dimensions
        print(f"\n  维度（已由 --dimensions 参数指定）：{selected_dimensions}")
    else:
        from benchmark.cases import DIMENSIONS as ALL_DIMS
        dim_labels = {
            "coding":               "coding               代码生成与工程能力",
            "math_reasoning":       "math_reasoning       数学推理",
            "logic":                "logic                形式逻辑",
            "reasoning":            "reasoning            深度推理",
            "instruction_following":"instruction_following 指令遵循",
            "long_context":         "long_context         长文本理解",
            "agent_tool_use":       "agent_tool_use       工具调用 ⭐",
            "scientific_writing":   "scientific_writing   学术综合表达 ⭐",
            "knowledge_tech":       "knowledge_tech       技术知识",
            "knowledge_business":   "knowledge_business   商业知识",
            "knowledge_legal":      "knowledge_legal      法律知识",
            "knowledge_medical":    "knowledge_medical    医学知识",
        }
        dim_choices = [
            questionary.Choice(
                title=dim_labels.get(d, d),
                value=d,
                checked=(d in ("agent_tool_use", "scientific_writing")),
            )
            for d in ALL_DIMS
            if d != "chinese_writing"   # 已被 scientific_writing 取代
        ]
        selected_dimensions = questionary.checkbox(
            "选择要测试的维度（默认勾选 agent_tool_use + scientific_writing）：",
            choices=dim_choices,
        ).ask()

        if not selected_dimensions:
            print("未选择任何维度，退出。")
            return None

    # ── 步骤 5：选择模式 ──
    mode = questionary.select(
        "选择评测模式：",
        choices=[
            questionary.Choice("快速模式  每维度 5 题 × 1 次（节省费用，适合快速对比）", value="quick"),
            questionary.Choice("完整模式  全部题目 × 1 次（推荐，兼顾覆盖和成本）", value="full_once"),
            questionary.Choice("精确模式  全部题目 × 3 次取中位数（结果最准确，费用×3）", value="full"),
        ],
    ).ask()

    if mode is None:
        return None

    quick = mode == "quick"
    runs_override = 1 if mode == "full_once" else 0

    # ── 步骤 6：费用预估 + 确认 ──
    estimated = _estimate_cost(selected_models, providers, quick, runs_override,
                               n_dimensions=len(selected_dimensions))
    n_q = 5 if quick else 15
    n_r = 1 if mode in ("quick", "full_once") else 3
    print(
        f"\n  维度  : {selected_dimensions}"
        f"\n  预估费用：¥{estimated:.2f}"
        f"（{len(selected_models)} 个模型 × {n_q} 题/维度 × {n_r} 次 × {len(selected_dimensions)} 维度，"
        f"按均 500 输入 + 800 输出 token/题 估算，实际以账单为准）"
    )

    confirmed = questionary.confirm("确认开始评测？", default=True).ask()
    if not confirmed:
        print("已取消。")
        return None

    return selected_models, quick, runs_override, selected_dimensions


def _estimate_cost(model_ids: list[str], providers: dict, quick: bool,
                   runs_override: int = 0, n_dimensions: int = 12) -> float:
    """粗略估算评测费用（元）"""
    n_questions = 5 if quick else 15
    n_runs = runs_override if runs_override > 0 else (1 if quick else 3)
    avg_input_tokens = 500
    avg_output_tokens = 800
    total = 0.0
    for mid in model_ids:
        pid, model_name = mid.split("/", 1)
        for m in providers.get(pid, {}).get("models", []):
            if m["id"] == model_name:
                cost_in = m.get("cost_input_per_m", 0)
                cost_out = m.get("cost_output_per_m", 0)
                cost_per_q = (avg_input_tokens * cost_in + avg_output_tokens * cost_out) / 1_000_000
                total += cost_per_q * n_questions * n_runs * n_dimensions
                break
    return total


# ─── config 命令 ──────────────────────────────────────────────────────────────

def _cmd_config(args):
    """处理 config 子命令"""
    if not hasattr(args, "config_cmd") or args.config_cmd is None:
        print("用法：python -m benchmark config <list|set-key|set-price|add-model>")
        print("      python -m benchmark config --help")
        return

    from benchmark.config_manager import ConfigManager
    mgr = ConfigManager()

    if args.config_cmd == "list":
        _cmd_config_list()

    elif args.config_cmd == "set-key":
        mgr.set_api_key(args.provider, args.api_key)
        print(f"已设置 {args.provider} 的 API Key（写入 {mgr.local_path}）")

    elif args.config_cmd == "set-price":
        if "/" not in args.model:
            print("格式错误，应为 provider/model_id，例如：openai/gpt-4o")
            sys.exit(1)
        provider_id, model_id = args.model.split("/", 1)
        mgr.set_model_price(provider_id, model_id, args.cost_input, args.cost_output)
        print(
            f"已更新 {args.model} 价格："
            f"输入 ¥{args.cost_input}/M，输出 ¥{args.cost_output}/M"
            f"（写入 {mgr.local_path}）"
        )

    elif args.config_cmd == "add-model":
        mgr.add_model(
            provider_id=args.provider,
            model_id=args.model_id,
            display_name=args.name,
            cost_input=args.cost_input,
            cost_output=args.cost_output,
            max_context_k=args.context,
        )
        print(
            f"已添加模型 {args.provider}/{args.model_id}："
            f"{args.name}，¥{args.cost_input}/¥{args.cost_output} per M，{args.context}K ctx"
            f"（写入 {mgr.local_path}）"
        )


def _cmd_config_list():
    """列出所有已知模型（官方 + 本地合并），按 Provider 分组显示"""
    from benchmark.llm_caller import load_config

    config = load_config()
    providers = config.get("providers", {})

    print("\n" + "=" * 72)
    print(f"  {'Provider':<12} {'模型 ID':<40} {'输入':>8} {'输出':>8} {'Context':>8}")
    print("=" * 72)

    for pid, pconf in providers.items():
        if not isinstance(pconf, dict):
            continue
        models = pconf.get("models", [])
        if not models:
            continue

        has_key = bool(pconf.get("api_key"))
        enabled = pconf.get("enabled", False)
        status = "✓" if (has_key and enabled) else ("⚠" if has_key else "○")

        for i, m in enumerate(models):
            prefix = f"  {status} {pid:<10}" if i == 0 else f"    {' ' * 11}"
            cost_in = m.get("cost_input_per_m", 0)
            cost_out = m.get("cost_output_per_m", 0)
            ctx = m.get("max_context_k", 128)
            cost_in_str = "免费" if cost_in == 0 and cost_out == 0 else f"¥{cost_in:.1f}"
            cost_out_str = "" if cost_in == 0 and cost_out == 0 else f"¥{cost_out:.1f}"
            print(
                f"{prefix}{m['id']:<40}"
                f" {cost_in_str:>8} {cost_out_str:>8} {ctx:>6}K"
            )

    print("=" * 72)
    print("  ✓ 已配置   ⚠ 有 Key 但未启用   ○ 无 Key（运行向导时可填入）")
    print()


# ─── 结果摘要 ─────────────────────────────────────────────────────────────────

def _print_summary(reports: list) -> None:
    """终端打印评测摘要"""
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

    print("\n" + "=" * 60)
    print("  测试结果摘要")
    print("=" * 60)

    for r in sorted(reports, key=lambda x: sum(x.dimension_scores.values()), reverse=True):
        avg = sum(r.dimension_scores.values()) / max(len(r.dimension_scores), 1)
        print(f"\n  {r.model_id} (均分: {avg:.1f}, 延迟: {r.avg_latency_ms}ms)")
        for dim in sorted(r.dimension_scores.keys()):
            raw = r.dimension_scores.get(dim, 0)
            grade = r.dimension_grades.get(dim, 0)
            bar = "█" * grade + "░" * (5 - grade)
            label = dim_labels.get(dim, dim)
            print(f"    {label:8s} {bar} {grade}/5 ({raw:.0f})")

    print()


if __name__ == "__main__":
    main()
