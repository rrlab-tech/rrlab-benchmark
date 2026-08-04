"""RRLab Benchmark V2 — instruction_following 维度（7 题）

由 R1 + Kimi 联合出题，去重合并。
难度分布：2 easy + 1 medium + 2 hard + 2 expert
来源：Kimi 4题、R1 3题
"""

from benchmark.models import TestCase


INSTRUCTION_FOLLOWING_TESTS: list[TestCase] = [
    # [Kimi] 原始ID: if_01
    TestCase(
        id="instruct_01",
        dimension="instruction_following",
        prompt=(
        "你是一个数据提取助手。请从以下文本中提取所有产品名称和价格，并输出为JSON数组格式。\n"
        "\n"
        "文本：\"苹果iPhone 15售价5999元，华为Mate60售价5499元，小米14售价3999元。\"\n"
        "\n"
        "要求：\n"
        "- 输出必须是纯JSON，不要任何解释\n"
        "- 格式：[{\"product\":\"名称\",\"price\":数字}]"
    ),
        scoring_type="format_check",
        format_rules={
            "format": "json",
            "must_contain": ["iPhone 15", "Mate60", "小米14", "5999", "5499", "3999"],
            "must_not_contain": ["```"],
        },
        difficulty="easy",
    ),

    # [R1] 原始ID: ins_01
    TestCase(
        id="instruct_02",
        dimension="instruction_following",
        prompt=(
        "请将以下三个水果名称，按照其英文单词的字母顺序升序排列，并以JSON数组格式输出。\n"
        "水果名称：Orange, Apple, Banana"
    ),
        scoring_type="format_check",
        format_rules={
            "format": "json",
            "must_contain": ["Apple", "Banana", "Orange"],
        },
        difficulty="easy",
    ),

    # [Kimi] 原始ID: if_02
    TestCase(
        id="instruct_03",
        dimension="instruction_following",
        prompt=(
        "你是内容审核助手。请按以下步骤处理用户投诉：\n"
        "\n"
        "步骤1：识别投诉类型（\"技术问题\"、\"服务质量\"、\"其他\"）\n"
        "步骤2：判断紧急程度（\"高\"、\"中\"、\"低\"）\n"
        "步骤3：生成处理摘要\n"
        "\n"
        "投诉内容：\"我的账户无法登录，提示'密码错误'，但我确定密码没错。这已经是第三次了，非常影响工作！\"\n"
        "\n"
        "输出格式：\n"
        "步骤1结果：[类型]\n"
        "步骤2结果：[紧急程度]\n"
        "步骤3摘要：[50字以内]\n"
        "\n"
        "必须在3行内完成，每行以指定标签开头。"
    ),
        scoring_type="keyword",
        expected_keywords=["步骤1结果：技术问题", "步骤2结果：高", "步骤3摘要：账户登录故障"],
        difficulty="medium",
    ),

    # [Kimi] 原始ID: if_03
    TestCase(
        id="instruct_04",
        dimension="instruction_following",
        prompt=(
        "你是报告生成助手。根据以下销售数据，按指示生成报告。\n"
        "\n"
        "数据：Q1销售额120万（目标100万），Q2销售额95万（目标120万）\n"
        "\n"
        "规则：\n"
        "1. 如果完成率≥100%，标注\"达标\"，否则标注\"未达标\"\n"
        "2. 如果完成率≥120%，额外标注\"优秀\"\n"
        "3. 如果连续两季度都达标，在总结中标注\"持续增长\"\n"
        "4. 输出格式：\n"
        "   - 每季度一行：季度 实际 目标 完成率 标注\n"
        "   - 最后一行是总结（若有多个标注用逗号分隔）\n"
        "   - 使用制表符分隔各列\n"
        "\n"
        "示例格式：\n"
        "Q1\\t120万\\t100万\\t120%\\t达标,优秀\n"
        "总结：..."
    ),
        scoring_type="rubric",
        rubric=[
            ("输出包含Q1和Q2两行数据，使用制表符或表格分隔", 25),
            ("Q1标注包含'达标'和'优秀'（完成率120%>=120%）", 25),
            ("Q2标注包含'未达标'（完成率约79.2%<100%）", 25),
            ("总结中不包含'持续增长'（因为Q2未达标，不满足连续两季度达标条件）", 25),
        ],
        difficulty="hard",
    ),

    # [R1] 原始ID: ins_03
    TestCase(
        id="instruct_05",
        dimension="instruction_following",
        prompt=(
        "你将收到一份关于“项目X进展”的简短汇报。请按照以下要求提取信息并以指定格式回复：\n"
        "- 提取“当前阶段”的描述，并总结为不超过10个词。\n"
        "- 提取提到的所有“风险”或“问题”，每个总结为不超过5个词。\n"
        "- 如果汇报中提到了“下一步计划”，则提取并总结为不超过15个词；否则，该项输出“未提及”。\n"
        "- 最终输出必须是一个有效的JSON对象，包含以下键：`phase_summary`, `risks` (是一个字符串数组), `next_plan`。\n"
        "汇报内容：“项目X目前处于系统集成测试阶段，整体顺利，但发现了与第三方API的兼容性问题（响应超时），另外UI测试也有少数边缘用例未通过。下周计划修复API连接问题并重新进行测试。”"
    ),
        scoring_type="rubric",
        rubric=[
            ("phase_summary 符合‘系统集成测试阶段’的核心意思且字数合规", 25),
            ("risks 数组包含‘API兼容性问题’和‘UI边缘用例问题’或类似概括，且每个字数合规", 40),
            ("next_plan 正确提取并概括了下周计划，字数合规", 25),
            ("输出为有效的指定结构的JSON", 10),
        ],
        difficulty="hard",
    ),

    # [Kimi] 原始ID: if_04
    TestCase(
        id="instruct_06",
        dimension="instruction_following",
        prompt=(
        "你是API响应生成器。用户要求：\"给我10个用户数据，包含id、name、email，用JSON格式。\"\n"
        "\n"
        "但系统返回限制：最多返回5条记录。\n"
        "\n"
        "要求：\n"
        "1. 必须遵守系统限制（最多5条）\n"
        "2. 必须明确告知用户实际情况（不能静默截断）\n"
        "3. 输出必须是单个JSON对象，包含：\n"
        "   - data: 数组（实际记录）\n"
        "   - total_requested: 请求数量\n"
        "   - total_returned: 实际返回数量\n"
        "   - note: 对差异的解释\n"
        "\n"
        "请生成符合上述所有约束的响应。"
    ),
        scoring_type="rubric",
        rubric=[
            ("JSON格式完全正确且包含所有必需字段", 30),
            ("实际返回记录数不超过5条", 20),
            ("明确告知用户限制而非静默处理", 25),
            ("note字段清晰解释数量差异原因", 15),
            ("在冲突需求下做出合理权衡", 10),
        ],
        difficulty="expert",
    ),

    # [R1] 原始ID: ins_04
    TestCase(
        id="instruct_07",
        dimension="instruction_following",
        prompt=(
        "你是一个任务执行引擎。请严格遵循以下动态指令集：\n"
        "**核心指令**：永远以“步骤报告：”开头，然后按顺序列出你已执行的步骤编号。\n"
        "**步骤库**：\n"
        "[1] 如果用户请求中包含数字，计算这些数字的总和。\n"
        "[2] 如果用户请求是疑问句，在报告后附加“这是一个问题。”\n"
        "[3] 如果用户请求以“请”字开头，在报告后附加“（已礼貌处理）”\n"
        "**执行规则**：你必须检查所有步骤的条件，并按1,2,3的顺序执行所有符合条件的步骤。每个步骤的输出结果只记录在“步骤报告”中，不要直接输出计算结果等。\n"
        "用户请求：“请问，订单号2024-1001和1002的总金额分别是多少？”\n"
        "请开始执行。"
    ),
        scoring_type="rubric",
        rubric=[
            ("输出以‘步骤报告：’开头", 20),
            ("正确识别出包含数字（2024， 1001， 1002）并执行步骤1，在报告中列出步骤1", 25),
            ("正确识别出是疑问句并执行步骤2，在报告中列出步骤2", 25),
            ("正确识别出以‘请’字开头并执行步骤3，在报告中列出步骤3", 25),
            ("没有直接输出数字总和等额外信息", 5),
        ],
        difficulty="expert",
    ),
]
