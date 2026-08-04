"""RRLab Benchmark V2 — coding 维度（8 题）

由 R1 + Kimi 联合出题，去重合并。
难度分布：2 easy + 2 medium + 2 hard + 2 expert
来源：Kimi 4题、R1 4题
"""

from benchmark.models import TestCase


CODING_TESTS: list[TestCase] = [
    # [Kimi] 原始ID: coding_01
    TestCase(
        id="code_01",
        dimension="coding",
        prompt=(
        "你是一个数据库开发者。请编写一个 SQL 查询，从以下两个表中找出所有订单金额超过 500 美元的客户姓名和订单日期。\n"
        "\n"
        "表结构：\n"
        "customers (customer_id INT PRIMARY KEY, name VARCHAR(100))\n"
        "orders (order_id INT PRIMARY KEY, customer_id INT, order_date DATE, amount DECIMAL(10,2))\n"
        "\n"
        "要求：输出结果按订单日期降序排列。"
    ),
        scoring_type="rubric",
        rubric=[
            ("使用 JOIN 或逗号连接正确关联 customers 和 orders 表（通过 customer_id）", 30),
            ("WHERE 条件正确过滤 amount > 500", 25),
            ("SELECT 包含客户姓名(name)和订单日期(order_date)", 25),
            ("ORDER BY order_date DESC 实现降序排列", 20),
        ],
        difficulty="easy",
    ),

    # [R1] 原始ID: coding_01
    TestCase(
        id="code_02",
        dimension="coding",
        prompt=(
        "请编写一个Python函数 `find_missing_number`，接收一个包含从 1 到 n（其中有一个数字缺失）的整数列表，列表长度为 n-1，返回缺失的那个数字。例如，输入 [1, 2, 3, 5]，返回 4。\n"
        "请只输出函数定义。"
    ),
        scoring_type="code_test",
        code_test_cases=[
            {"input": "print(find_missing_number([1, 2, 3, 5]))", "expected": "4"},
            {"input": "print(find_missing_number([2, 3, 4, 5]))", "expected": "1"},
            {"input": "print(find_missing_number([1]))", "expected": "2"},
        ],
        difficulty="easy",
    ),

    # [Kimi] 原始ID: coding_02
    TestCase(
        id="code_03",
        dimension="coding",
        prompt=(
        "你是一名Python开发工程师。下面的函数旨在计算一个列表中所有偶数的平方和，但存在一个逻辑错误导致结果不正确。请找出错误并修复它。\n"
        "\n"
        "```python\n"
        "def sum_even_squares(numbers):\n"
        "    total = 0\n"
        "    for num in numbers:\n"
        "        if num % 2 == 0:\n"
        "            total += num  # 这行有问题\n"
        "    return total\n"
        "```\n"
        "\n"
        "要求：\n"
        "1. 指出错误所在行及原因\n"
        "2. 提供修复后的完整函数\n"
        "3. 用 [2, 3, 4, 5, 6] 验证，正确结果应该是 56 (4 + 16 + 36)"
    ),
        scoring_type="rubric",
        rubric=[
            ("准确指出错误：缺少平方运算", 30),
            ("提供语法正确的修复代码", 30),
            ("修复后的函数能正确计算偶数平方和", 30),
            ("包含验证逻辑或说明", 10),
        ],
        difficulty="medium",
    ),

    # [R1] 原始ID: coding_02
    TestCase(
        id="code_04",
        dimension="coding",
        prompt=(
        "你正在为一个电商平台的后台编写一个订单处理模块的辅助函数。给定一个订单信息字典 `order`，其中可能包含 `items` (商品列表，每个商品有 `price` 和 `quantity`)、`discount_code` (折扣码，可能为None)、`shipping_address` (配送地址字典，包含 `country` 和 `city`)。请编写一个Python函数 `calculate_total`，计算订单总额。\n"
        "规则：\n"
        "1. 总额 = 商品总价 - 折扣 + 运费。\n"
        "2. 商品总价 = Σ(item['price'] * item['quantity'])。\n"
        "3. 折扣规则：如果 `discount_code` 是 `'SAVE10'`，则打9折（乘以0.9）；如果是 `'FREESHIP'`，则免运费；否则无折扣。\n"
        "4. 运费规则：如果配送国家 (`country`) 是 `'US'` 且城市 (`city`) 不是 `'New York'`，运费为10；否则运费为5。\n"
        "请只输出函数定义。假设所有输入数据格式正确。"
    ),
        scoring_type="code_test",
        code_test_cases=[
            {"input": "print(calculate_total({'items': [{'price': 20, 'quantity': 2}], 'discount_code': None, 'shipping_address': {'country': 'US', 'city': 'Boston'}}))", "expected": "50"},
            {"input": "print(calculate_total({'items': [{'price': 15, 'quantity': 1}, {'price': 30, 'quantity': 1}], 'discount_code': 'SAVE10', 'shipping_address': {'country': 'US', 'city': 'New York'}}))", "expected": "45.5"},
            {"input": "print(calculate_total({'items': [{'price': 100, 'quantity': 1}], 'discount_code': 'FREESHIP', 'shipping_address': {'country': 'CN', 'city': 'Beijing'}}))", "expected": "100"},
        ],
        difficulty="medium",
    ),

    # [Kimi] 原始ID: coding_03
    TestCase(
        id="code_05",
        dimension="coding",
        prompt=(
        "你是一个性能优化专家。有一个函数用于处理大量文本数据，但运行速度慢。请优化它。\n"
        "\n"
        "```python\n"
        "def find_duplicates(text_list):\n"
        "    duplicates = []\n"
        "    for i in range(len(text_list)):\n"
        "        for j in range(len(text_list)):\n"
        "            if i != j and text_list[i] == text_list[j]:\n"
        "                if text_list[i] not in duplicates:\n"
        "                    duplicates.append(text_list[i])\n"
        "    return duplicates\n"
        "```\n"
        "\n"
        "输入列表可能包含 10万 个字符串，平均长度 50 字符。要求：\n"
        "1. 分析时间复杂度问题\n"
        "2. 提供优化后的实现（时间复杂度应优于 O(n²)）\n"
        "3. 新实现应保持原有功能：返回所有至少出现两次的字符串（每个重复项只返回一次）"
    ),
        scoring_type="rubric",
        rubric=[
            ("准确识别 O(n²) 复杂度问题和使用嵌套循环的低效", 20),
            ("使用哈希表/集合将复杂度降至 O(n) 或 O(n log n)", 30),
            ("代码正确处理重复项且每个重复值只返回一次", 30),
            ("考虑了内存使用和大数据量场景", 10),
            ("提供复杂度分析和优化说明", 10),
        ],
        difficulty="hard",
    ),

    # [R1] 原始ID: coding_03
    TestCase(
        id="code_06",
        dimension="coding",
        prompt=(
        "请重构以下这个功能正常但代码质量较差的Python函数。原始函数从一个包含用户交易记录的字典列表中，过滤出特定类型(`type`)和日期范围(`start_date`, `end_date`)内的记录，并计算总金额。请保持功能不变，但提升代码的可读性、可维护性和性能（例如，避免不必要的循环）。\n"
        "原始函数：\n"
        "```python\n"
        "def get_sum(transactions, t_type, start_date, end_date):\n"
        "    total = 0\n"
        "    filtered = []\n"
        "    for t in transactions:\n"
        "        if t['type'] == t_type:\n"
        "            if t['date'] >= start_date and t['date'] <= end_date:\n"
        "                filtered.append(t)\n"
        "    for t in filtered:\n"
        "        total += t['amount']\n"
        "    return total, filtered\n"
        "```\n"
        "假设 `date` 是字符串格式 `‘YYYY-MM-DD’`，可以直接比较。\n"
        "你的任务是：1. 直接输出重构后的完整函数代码。2. 用注释简要说明你的改进点（不超过三行）。"
    ),
        scoring_type="rubric",
        rubric=[
            ("正确使用列表推导式或生成器表达式一次性完成过滤", 30),
            ("使用 `sum()` 函数进行高效求和", 30),
            ("改进变量命名，使其更具描述性", 20),
            ("代码结构清晰，注释准确点明了关键改进", 20),
        ],
        difficulty="hard",
    ),

    # [Kimi] 原始ID: coding_04
    TestCase(
        id="code_07",
        dimension="coding",
        prompt=(
        "你是系统架构师。团队正在开发一个电商促销系统，需要实现一个价格计算器，但需求经常变化。当前代码如下：\n"
        "\n"
        "```python\n"
        "class PriceCalculator:\n"
        "    def calculate(self, base_price, user_type, promotion_type):\n"
        "        if user_type == \"VIP\":\n"
        "            price = base_price * 0.85\n"
        "        elif user_type == \"NEW_USER\":\n"
        "            price = base_price * 0.9\n"
        "        else:\n"
        "            price = base_price\n"
        "        \n"
        "        if promotion_type == \"FLASH_SALE\":\n"
        "            price *= 0.8\n"
        "        elif promotion_type == \"COUPON\":\n"
        "            price -= 50\n"
        "        \n"
        "        return max(price, 0)\n"
        "```\n"
        "\n"
        "问题：每新增促销规则或用户类型都要修改这个类，导致频繁发布。请使用设计模式重构，使得：\n"
        "1. 添加新规则无需修改现有代码（开闭原则）\n"
        "2. 支持规则组合和优先级控制\n"
        "3. 提供可运行的重构方案\n"
        "4. 简要说明如何应对\"规则冲突\"和\"互斥规则\"等复杂情况"
    ),
        scoring_type="rubric",
        rubric=[
            ("选择合适的设计模式（策略模式、责任链模式或规则引擎模式）", 25),
            ("实现支持扩展而无需修改现有代码的架构", 25),
            ("代码正确实现规则组合和优先级机制", 20),
            ("提供可运行的完整代码示例", 15),
            ("对规则冲突和互斥提出合理解决方案", 15),
        ],
        difficulty="expert",
    ),

    # [R1] 原始ID: coding_04
    TestCase(
        id="code_08",
        dimension="coding",
        prompt=(
        "设计一个小型内存缓存系统类 `LRUCache`，实现 LRU (最近最少使用) 驱逐策略。要求：\n"
        "1. 类初始化 `__init__(self, capacity: int)`。\n"
        "2. `get(self, key: int) -> int`: 如果关键字 `key` 存在于缓存中，则返回其值，并将其标记为最近使用；否则返回 -1。\n"
        "3. `put(self, key: int, value: int) -> None`: 如果关键字已经存在，则变更其值并标记为最近使用。如果不存在，则插入该组键值。当缓存容量达到上限时，在写入新数据之前，应该先移除最久未使用的键值对。\n"
        "4. `get` 和 `put` 操作的平均时间复杂度必须是 O(1)。\n"
        "请直接输出完整的类定义。"
    ),
        scoring_type="code_test",
        code_test_cases=[
            {"input": "cache = LRUCache(2); cache.put(1, 1); cache.put(2, 2); print(cache.get(1)); cache.put(3, 3); print(cache.get(2)); cache.put(4, 4); print(cache.get(1)); print(cache.get(3)); print(cache.get(4))", "expected": "1\n-1\n-1\n3\n4"},
            {"input": "cache = LRUCache(1); cache.put(1, 10); print(cache.get(1)); cache.put(2, 20); print(cache.get(1)); print(cache.get(2))", "expected": "10\n-1\n20"},
        ],
        difficulty="expert",
    ),
]
