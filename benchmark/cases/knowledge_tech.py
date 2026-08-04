"""RRLab Benchmark V2 — knowledge_tech 维度（6 题）

由 R1 + Kimi 联合出题，去重合并。
难度分布：1 easy + 2 medium + 2 hard + 1 expert
来源：Kimi 4题、R1 2题
"""

from benchmark.models import TestCase


KNOWLEDGE_TECH_TESTS: list[TestCase] = [
    # [Kimi] 原始ID: ktech_04
    TestCase(
        id="ktech_01",
        dimension="knowledge_tech",
        prompt=(
        "你正在配置Kubernetes部署文件，需要实现：\n"
        "1. 部署一个Nginx容器，版本1.25.3\n"
        "2. 暴露80端口\n"
        "3. 设置CPU请求100m，限制200m\n"
        "4. 设置2个副本\n"
        "5. 添加标签app=frontend\n"
        "\n"
        "请输出完整的YAML配置文件，确保格式正确且符合K8s规范。"
    ),
        scoring_type="rubric",
        rubric=[
            ("YAML 格式正确，包含 apiVersion、kind: Deployment、metadata、spec 等必要字段", 20),
            ("容器镜像为 nginx:1.25.3", 20),
            ("containerPort 设置为 80", 15),
            ("resources.requests.cpu 为 100m，resources.limits.cpu 为 200m", 20),
            ("replicas 设置为 2", 15),
            ("包含标签 app: frontend", 10),
        ],
        difficulty="easy",
    ),

    # [Kimi] 原始ID: ktech_01
    TestCase(
        id="ktech_02",
        dimension="knowledge_tech",
        prompt=(
        "你是一位安全审计工程师。请审查以下Python代码片段，识别所有安全漏洞，并按照严重性排序（高/中/低），说明每个漏洞的原理和利用方式，最后给出修复后的代码。\n"
        "\n"
        "```python\n"
        "from flask import Flask, request\n"
        "import sqlite3\n"
        "\n"
        "app = Flask(__name__)\n"
        "\n"
        "@app.route('/login', methods=['POST'])\n"
        "def login():\n"
        "    username = request.form['username']\n"
        "    password = request.form['password']\n"
        "    \n"
        "    conn = sqlite3.connect('users.db')\n"
        "    cursor = conn.cursor()\n"
        "    query = \"SELECT * FROM users WHERE username = '\" + username + \"' AND password = '\" + password + \"'\"\n"
        "    cursor.execute(query)\n"
        "    result = cursor.fetchone()\n"
        "    \n"
        "    if result:\n"
        "        return \"登录成功！欢迎，\" + username\n"
        "    else:\n"
        "        return \"登录失败！\"\n"
        "\n"
        "@app.route('/profile/<user_id>')\n"
        "def profile(user_id):\n"
        "    return f\"<h1>用户资料</h1><p>ID: {user_id}</p><p>\" + request.args.get('message', '') + \"</p>\"\n"
        "```\n"
        "\n"
        "请严格按照以下JSON格式输出，不要添加任何额外解释：\n"
        "```json\n"
        "{\n"
        "  \"vulnerabilities\": [\n"
        "    {\n"
        "      \"type\": \"漏洞类型\",\n"
        "      \"severity\": \"高/中/低\",\n"
        "      \"location\": \"代码位置\",\n"
        "      \"description\": \"原理说明\",\n"
        "      \"exploitation\": \"利用方式\"\n"
        "    }\n"
        "  ],\n"
        "  \"fixed_code\": \"修复后的完整代码\"\n"
        "}\n"
        "```"
    ),
        scoring_type="rubric",
        rubric=[
            ("识别出SQL注入漏洞并正确解释原理", 20),
            ("识别出XSS反射型漏洞并正确解释原理", 20),
            ("SQL注入漏洞严重性评级正确（高）", 10),
            ("XSS漏洞严重性评级正确（中）", 10),
            ("提供利用方式的准确描述（SQL注入）", 10),
            ("提供利用方式的准确描述（XSS）", 10),
            ("修复代码使用参数化查询防止SQL注入", 10),
            ("修复代码对用户输入进行HTML转义防止XSS", 10),
        ],
        difficulty="medium",
    ),

    # [R1] 原始ID: ktech_01
    TestCase(
        id="ktech_03",
        dimension="knowledge_tech",
        prompt=(
        "在微服务架构中，为什么通常推荐使用“松散耦合”和“高内聚”的设计原则？请结合一个具体的例子（例如“订单服务”和“库存服务”）说明，如果违反这些原则可能会导致什么问题。\n"
        "请分点简要说明。"
    ),
        scoring_type="rubric",
        rubric=[
            ("正确解释‘松散耦合’（服务间依赖少，独立部署）和‘高内聚’（相关功能聚集在一个服务内）的含义", 40),
            ("以订单和库存服务为例，指出若耦合过紧（如直接共享数据库），会导致一方的变更或故障直接影响另一方，难以独立扩展和部署", 40),
            ("提出应通过API或消息队列进行异步通信来实现解耦", 20),
        ],
        difficulty="medium",
    ),

    # [Kimi] 原始ID: ktech_02
    TestCase(
        id="ktech_04",
        dimension="knowledge_tech",
        prompt=(
        "你是一位架构师。公司要构建一个日活千万用户的社交新闻推荐系统，核心需求：\n"
        "1. 用户刷新Feed时需在200ms内返回个性化内容\n"
        "2. 需实时融合用户行为（点赞、阅读时长）更新推荐\n"
        "3. 热点新闻需在5分钟内触达所有相关用户\n"
        "\n"
        "现有两个候选方案：\n"
        "\n"
        "方案A：基于Redis缓存\n"
        "- 预计算每个用户的推荐列表存入Redis\n"
        "- 用户请求时直接从Redis读取\n"
        "- 用户行为触发异步队列更新推荐\n"
        "\n"
        "方案B：基于Elasticsearch\n"
        "- 将内容索引到ES，用户请求时实时查询\n"
        "- 使用Function Score Query动态计算分数\n"
        "- 热点内容单独缓存层\n"
        "\n"
        "请分析两个方案在性能、实时性、可维护性、扩展成本四个维度的优劣，考虑至少3个潜在风险点，并给出你的最终推荐及实施路径（先做什么，后做什么）。\n"
        "\n"
        "请用Markdown表格展示对比，然后列出风险点，最后给出建议。"
    ),
        scoring_type="rubric",
        rubric=[
            ("性能维度分析完整（Redis内存读取vs ES索引查询）", 15),
            ("实时性维度分析准确（预计算延迟vs实时计算）", 15),
            ("可维护性维度考虑合理（数据一致性、监控复杂度）", 15),
            ("扩展成本分析具体（硬件、运维、学习曲线）", 15),
            ("识别至少3个真实风险点（如缓存雪崩、ES分片不均、热点用户问题）", 20),
            ("推荐方案有明确理由（基于业务需求权衡）", 10),
            ("实施路径分阶段合理（如先MVP再优化）", 10),
        ],
        difficulty="hard",
    ),

    # [R1] 原始ID: ktech_02
    TestCase(
        id="ktech_05",
        dimension="knowledge_tech",
        prompt="在一个前后端分离的Web应用中，为了防止跨站请求伪造（CSRF）攻击，常见的防御措施有哪些？请从前后端协作的角度，简述一种主流方案（如Token-based）的实现原理。并说明为什么在现代单页应用（SPA）中，单纯依赖同源策略和CORS配置可能不足以防御CSRF？",
        scoring_type="rubric",
        rubric=[
            ("提到至少一种主流措施，如‘同步器令牌模式’或‘双重Cookie提交’，并简述原理（服务器生成令牌，前端在请求中携带验证）", 50),
            ("指出SPA中，即使有CORS，恶意网站仍可能诱使用户浏览器自动携带用户的认证Cookie（如Session Cookie）发起跨域请求，因此需要服务端额外的验证（如CSRF Token）", 50),
        ],
        difficulty="hard",
    ),

    # [Kimi] 原始ID: ktech_03
    TestCase(
        id="ktech_06",
        dimension="knowledge_tech",
        prompt=(
        "你负责一个遗留的5年旧电商系统，单体架构，SpringBoot + MySQL，代码库50万行。当前问题：\n"
        "- 部署频率：每月1次，每次停机2小时\n"
        "- 数据库单表2亿条数据，查询缓慢\n"
        "- 核心开发人员离职，代码耦合度高\n"
        "- 双十一期间频繁宕机\n"
        "\n"
        "CTO要求：6个月内实现每周部署2次，99.95%可用性，支持横向扩展。\n"
        "\n"
        "但产品经理反对：业务需求积压严重，重构会占用60%开发资源，可能影响Q4业绩。\n"
        "\n"
        "请给出兼顾业务交付和技术重构的详细方案，明确：\n"
        "1. 如何在不停止功能开发的前提下逐步重构？（具体策略）\n"
        "2. 哪些模块必须优先重构？（提供判断标准）\n"
        "3. 如何量化重构收益说服管理层？（哪些指标，如何采集）\n"
        "4. 如果必须在6个月内放弃一个目标，你选哪个？为什么？\n"
        "\n"
        "请用清晰的结构回答，确保方案可执行。"
    ),
        scoring_type="rubric",
        rubric=[
            ("采用绞杀者模式或分支抽象等渐进式重构策略", 20),
            ("明确优先级判断标准（如故障频率、性能瓶颈、耦合度）", 15),
            ("量化指标具体可采集（如MTTR、部署频率、错误率）", 15),
            ("考虑组织协作（特性开关、并行开发）", 15),
            ("能在矛盾目标中做现实取舍（如先保可用性再提升部署频率）", 15),
            ("放弃目标的论证合理（基于业务影响和技术约束）", 10),
            ("识别非技术风险（人员技能、预算、业务周期）", 10),
        ],
        difficulty="expert",
    ),
]
