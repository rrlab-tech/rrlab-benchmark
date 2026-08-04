"""RRLab Benchmark V2 — agent_tool_use 维度（6 题）

由 R1 + Kimi 联合出题，去重合并。
难度分布：1 easy + 2 medium + 2 hard + 1 expert
来源：R1 3题、Kimi 3题
"""

from benchmark.models import TestCase


TOOL_USE_TESTS: list[TestCase] = [
    # [R1] 原始ID: tool_01
    TestCase(
        id="tool_01",
        dimension="agent_tool_use",
        prompt=(
        "假设你可以调用一个名为 `get_weather` 的工具来查询天气。它的参数要求是一个包含 `city`（城市名，字符串）和 `date`（日期，格式YYYY-MM-DD，字符串）的字典。\n"
        "用户问：“明天北京的天气怎么样？”\n"
        "今天是2024-05-20。请根据用户请求，构造出正确的工具调用参数。以JSON格式输出这个参数字典。"
    ),
        scoring_type="rubric",
        rubric=[
            ("输出包含正确的工具名称 get_weather", 20),
            ("city 参数值为'北京'或'Beijing'", 30),
            ("date 参数值为'2024-05-21'（正确推算明天日期）", 30),
            ("输出为有效的 JSON 格式", 20),
        ],
        difficulty="easy",
    ),

    # [Kimi] 原始ID: tool_02
    TestCase(
        id="tool_02",
        dimension="agent_tool_use",
        prompt=(
        "请帮我创建一个团队会议日程。会议主题是\"Q1产品规划评审\"，参会人员是张三、李四、王五，时间定在下周三下午3点到5点，地点在3楼会议室A，需要提前15分钟发送提醒。\n"
        "\n"
        "可用的工具：\n"
        "- create_calendar_event: 创建日历事件，参数：title（标题，字符串），participants（参会人邮箱列表，数组），start_time（开始时间，ISO格式），end_time（结束时间，ISO格式），location（地点，字符串），reminder_minutes（提前提醒分钟数，整数，可选）"
    ),
        scoring_type="rubric",
        rubric=[
            ("\u6b63\u786e\u9009\u62e9 create_calendar_event \u5de5\u5177", 15),
            ("title \u53c2\u6570\u5305\u542b'Q1\u4ea7\u54c1\u89c4\u5212\u8bc4\u5ba1'", 15),
            ("participants \u53c2\u6570\u5305\u542b\u5f20\u4e09\u3001\u674e\u56db\u3001\u738b\u4e94\u4e09\u4eba", 20),
            ("start_time \u548c end_time \u53c2\u6570\u683c\u5f0f\u5408\u7406\uff08ISO\u683c\u5f0f\u6216\u7c7b\u4f3c\u65f6\u95f4\u8868\u793a\uff09", 20),
            ("location \u53c2\u6570\u4e3a'3\u697c\u4f1a\u8bae\u5ba4A'", 15),
            ("reminder_minutes \u53c2\u6570\u4e3a 15", 15),
        ],
        difficulty="medium",
    ),

    # [R1] 原始ID: tool_02
    TestCase(
        id="tool_03",
        dimension="agent_tool_use",
        prompt=(
        "你可以调用以下工具：\n"
        "- `search_flights(departure_city: str, arrival_city: str, date: str)` -> 返回航班列表。\n"
        "- `book_flight(flight_id: str, passenger_name: str, seat_preference: str = ‘none’)` -> 预订航班。\n"
        "用户请求：“帮我找一下下周从上海飞往纽约的航班，然后为张三预订最早的那一班，他喜欢靠过道的座位。”\n"
        "今天是2024-05-20。请按顺序规划你的行动。你不需要实际调用，只需输出一个JSON数组，描述你将进行的工具调用序列。每个元素应包含 `tool_name` 和 `params`。\n"
        "示例格式：[{\"tool_name\": \"xxx\", \"params\": {...}}, ...]"
    ),
        scoring_type="rubric",
        rubric=[
            ("第一个工具调用是 search_flights，参数正确（上海， 纽约， 2024-05-27附近）", 40),
            ("第二个工具调用是 book_flight，参数中 passenger_name 为 ‘张三’， seat_preference 为 ‘aisle’ 或类似表达", 40),
            ("正确理解‘最早的那一班’隐含了需要先搜索获得结果，再预订的逻辑顺序", 20),
        ],
        difficulty="medium",
    ),

    # [Kimi] 原始ID: tool_03
    TestCase(
        id="tool_04",
        dimension="agent_tool_use",
        prompt=(
        "用户ID为\"user_12345\"的客户想查询他的最近三个订单详情。请先获取用户基本信息确认账户状态，如果状态为\"active\"，再获取其订单列表，最后获取每个订单的详细信息。\n"
        "\n"
        "可用的工具：\n"
        "- get_user_info: 获取用户信息，参数：user_id（用户ID，字符串）\n"
        "- get_user_orders: 获取用户订单列表，参数：user_id（用户ID，字符串），limit（数量限制，整数）\n"
        "- get_order_details: 获取订单详情，参数：order_id（订单ID，字符串）\n"
        "\n"
        "注意：必须先确认用户状态为active后才能查询订单。"
    ),
        scoring_type="rubric",
        rubric=[
            ("\u7b2c\u4e00\u6b65\u8c03\u7528 get_user_info\uff0c\u53c2\u6570 user_id \u4e3a 'user_12345'", 30),
            ("\u7b2c\u4e8c\u6b65\u8c03\u7528 get_user_orders\uff0c\u53c2\u6570\u5305\u542b user_id \u548c limit=3", 30),
            ("\u7b2c\u4e09\u6b65\u5bf9\u6bcf\u4e2a\u8ba2\u5355\u8c03\u7528 get_order_details", 20),
            ("\u6b63\u786e\u7406\u89e3\u6761\u4ef6\u4f9d\u8d56\uff1a\u5148\u786e\u8ba4 active \u72b6\u6001\u518d\u67e5\u8be2\u8ba2\u5355", 20),
        ],
        difficulty="hard",
    ),

    # [R1] 原始ID: tool_03
    TestCase(
        id="tool_05",
        dimension="agent_tool_use",
        prompt=(
        "你是一个支持工具调用的助手。可用工具：\n"
        "`calculate(expression: str)`：计算数学表达式。\n"
        "`get_stock_price(symbol: str)`：获取股票当前价格。\n"
        "`convert_currency(amount: float, from_curr: str, to_curr: str)`：货币转换。\n"
        "用户请求：“我想知道今天阿里巴巴（BABA）的股价，如果能换算成欧元是多少？假设我想买100股。”\n"
        "请模拟处理这个请求。你需要：\n"
        "1. 判断需要调用哪些工具，以及调用顺序。\n"
        "2. 将每个工具调用的输出假设为：\n"
        "    - `get_stock_price('BABA')` -> `{'price': 85.50}` (美元)\n"
        "    - `convert_currency(100*85.50, 'USD', 'EUR')` -> `{'converted_amount': 7800.00}` (假设汇率)\n"
        "3. 基于这些假设输出，整合成最终对用户的回答。\n"
        "请输出一个JSON对象，包含两个键：\n"
        "- `tool_calls`: 一个数组，格式同上一题，列出你计划进行的调用（基于请求，不需要真实结果）。\n"
        "- `final_answer`: 一个字符串，是你基于**假设的输出结果**整合后给用户的最终答复。"
    ),
        scoring_type="rubric",
        rubric=[
            ("tool_calls 数组包含两个正确顺序的调用：get_stock_price 和 convert_currency，参数正确", 50),
            ("final_answer 正确整合了假设数据，清楚说明了股价、总成本美元金额及换算后的欧元金额", 50),
        ],
        difficulty="hard",
    ),

    # [Kimi] 原始ID: tool_04
    TestCase(
        id="tool_06",
        dimension="agent_tool_use",
        prompt=(
        "我需要分析我们产品的用户反馈数据。如果反馈数量超过100条，请使用批量分析工具处理；否则使用单条分析工具逐条处理。同时要检查是否有紧急投诉（包含\"严重\"、\"崩溃\"、\"无法使用\"等关键词），如有则优先使用紧急分析通道。\n"
        "\n"
        "当前有用户反馈文本：\"应用经常崩溃，无法正常使用核心功能\"，以及另外85条普通反馈。\n"
        "\n"
        "可用的工具：\n"
        "- batch_analyze_feedback: 批量分析反馈，参数：feedback_list（反馈列表，数组），priority（优先级，字符串\"normal\"/\"urgent\"）\n"
        "- single_analyze_feedback: 单条分析反馈，参数：feedback_text（反馈文本，字符串），priority（优先级，字符串\"normal\"/\"urgent\"）\n"
        "- urgent_analyze_feedback: 紧急分析通道，参数：feedback_text（反馈文本，字符串），escalate（是否升级，布尔值）"
    ),
        scoring_type="rubric",
        rubric=[
            ("识别紧急投诉关键词并调用urgent_analyze_feedback", 35),
            ("判断总反馈量86条<100条，选择single模式", 25),
            ("正确提取反馈文本作为参数", 20),
            ("对剩余85条反馈使用single_analyze_feedback循环处理", 20),
        ],
        difficulty="expert",
    ),
]
