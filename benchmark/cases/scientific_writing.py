"""RRLab Benchmark V2 — scientific_writing 维度（15 题）

测试学术综合表达能力：将数学/物理/计算机领域的技术结论
改写为结构严谨、表述准确的学术文本。

难度分布：2 easy + 4 medium + 5 hard + 4 expert
评分方式：全部 rubric（LLM-as-Judge）

设计目标：
- 与校准后其他维度对齐（spread ~30 分，avg ~75-80）
- easy 题基础写作能力（格式+信息完整）
- medium 题需要准确理解技术内容并改写
- hard 题需要跨步推理、综合多源信息
- expert 题需要批判性分析和学术洞察

最后更新：2026-04-14
"""

from benchmark.models import TestCase


SCIENTIFIC_WRITING_TESTS: list[TestCase] = [

    # ══════════════════════════════════════════════════════════
    # EASY（2 题）—— 基础学术写作格式和信息组织
    # 目标分数区间：85-95（弱模型也能拿 75+）
    # ══════════════════════════════════════════════════════════

    TestCase(
        id="sciwrite_01",
        dimension="scientific_writing",
        prompt=(
            "以下是一项实验的关键数据，请将其改写为一段学术论文的 Results 段落（英文，150-200 词）。\n\n"
            "实验数据：\n"
            "- 系统：多模型协同编排系统，使用 7 个独立 LLM 并行执行子任务\n"
            "- 任务：数学猜想探索（Birch and Swinnerton-Dyer conjecture 相关）\n"
            "- Stage 1：8 个 skill，41 次工具调用，耗时 2679 秒\n"
            "- Stage 2：7 个 skill，53 次工具调用，耗时 3260 秒\n"
            "- 总输出：63,222 字符\n"
            "- 发现：6 个独立假设中，H2（loss landscape geometry）和 H4（task topology）获得最强支持\n\n"
            "要求：\n"
            "1. 使用被动语态和学术用语\n"
            "2. 数据用精确数字呈现\n"
            "3. 有一句总结性的 finding statement"
        ),
        scoring_type="rubric",
        rubric=[
            ("使用被动语态和学术用语（如 'was conducted', 'demonstrated', 'yielded'）", 20),
            ("准确引用所有关键数据（7 models, 15 skills, 94 tool calls, 5939s, 63K chars）", 25),
            ("包含清晰的 finding statement 总结 H2/H4 的支持度", 20),
            ("段落结构完整（实验设置→过程→结果→发现）", 20),
            ("词数在 150-200 范围内", 15),
        ],
        difficulty="easy",
    ),

    TestCase(
        id="sciwrite_02",
        dimension="scientific_writing",
        prompt=(
            "请为以下研究写一段 Abstract 的 Method 部分（中文，100-150 字）。\n\n"
            "研究方法：\n"
            "- 使用 Cremona 数据库中 545,784 个椭圆曲线同源类\n"
            "- 对每个同源类计算 Sha（Tate-Shafarevich 群）的阶\n"
            "- 验证同源类内 Sha×D 是否为常数（D 为判别式相关量）\n"
            "- 使用 SageMath 进行数值验证\n"
            "- 零例外：545,784 个同源类全部满足守恒律\n\n"
            "要求：简洁、精确、不展开技术细节，适合论文摘要。"
        ),
        scoring_type="rubric",
        rubric=[
            ("准确提及数据规模（545,784 同源类）和来源（Cremona）", 25),
            ("正确描述验证内容（Sha×D 守恒律）不出现数学错误", 25),
            ("使用学术摘要的紧凑写法，无冗余展开", 20),
            ("提及验证工具（SageMath）和结果（零例外）", 15),
            ("字数在 100-150 范围内", 15),
        ],
        difficulty="easy",
    ),

    # ══════════════════════════════════════════════════════════
    # MEDIUM（4 题）—— 需要理解技术内容并准确转述
    # 目标分数区间：70-85
    # ══════════════════════════════════════════════════════════

    TestCase(
        id="sciwrite_03",
        dimension="scientific_writing",
        prompt=(
            "以下是两个相关但不同的数学发现。请写一段 Related Work 段落（英文，200-250 词），"
            "解释它们之间的关系，并指出它们的局限性。\n\n"
            "发现 1：Sha × D 同源不变性\n"
            "在 545,784 个 Cremona 数据库同源类中，同源类内 Sha(E) × D(E) 为常数，零例外。"
            "这意味着 Sha 的变化被判别式因子精确补偿。\n\n"
            "发现 2：rank ≥ 3 → |Sha| = 1\n"
            "在 Cremona 数据库中所有 6,680 条 rank ≥ 3 的椭圆曲线，|Sha| 恒等于 1。\n\n"
            "已知背景：BSD 猜想预测 L 函数在 s=1 处的零点阶等于 rank。"
            "Selmer 群分解 sr = rank + dim E[p] + dim Sha[p]。\n\n"
            "要求：\n"
            "1. 解释两个发现如何通过 Selmer 群联系起来\n"
            "2. 明确指出这些是数值验证而非证明\n"
            "3. 指出推广到更大 conductor 范围时可能失效"
        ),
        scoring_type="rubric",
        rubric=[
            ("正确解释 Sha×D 不变性和 rank≥3→Sha=1 的含义", 20),
            ("通过 Selmer 群建立两者的逻辑联系（rank 高 → Selmer 饱和 → Sha 被压缩）", 25),
            ("明确区分'数值验证'和'数学证明'，使用恰当措辞（如 'empirically observed' vs 'proven'）", 20),
            ("指出 conductor 范围局限性（Cremona 数据库仅覆盖 conductor ≤ 500,000）", 15),
            ("段落结构合理，引用格式规范，词数在 200-250 范围", 20),
        ],
        difficulty="medium",
    ),

    TestCase(
        id="sciwrite_04",
        dimension="scientific_writing",
        prompt=(
            "你需要在论文的 Discussion 部分解释以下看似矛盾的实验结果。"
            "请写一段 200-250 词的英文段落。\n\n"
            "结果 A：多模型系统中，7 个独立 LLM 在 BSD 猜想探索任务上"
            "产生了高度一致的数学结构（CKA similarity > 0.78）。\n\n"
            "结果 B：同一批模型在 Cremona 数据库分析中，将一个已知的数论性质"
            "（同源类内 Sha×D 守恒）误报为'新发现'，说明模型缺乏对已有文献的感知。\n\n"
            "要求：\n"
            "1. 不回避矛盾，正面解释为什么高一致性不等于高正确性\n"
            "2. 提出合理的解释机制（如共享训练数据偏差、缺乏文献检索能力）\n"
            "3. 讨论这对 AI 辅助数学研究的启示"
        ),
        scoring_type="rubric",
        rubric=[
            ("正面承认矛盾而非回避，清晰陈述'共振≠正确'的核心论点", 25),
            ("提出至少 2 个合理解释（如训练数据偏差、缺乏文献检索、数学直觉 vs 数学知识的区别）", 25),
            ("对 AI 辅助数学研究提出有深度的启示（不是泛泛而谈）", 20),
            ("学术语气恰当，不过度乐观也不过度悲观", 15),
            ("词数在 200-250 范围", 15),
        ],
        difficulty="medium",
    ),

    TestCase(
        id="sciwrite_05",
        dimension="scientific_writing",
        prompt=(
            "请将以下技术数据表格转化为一段论文正文段落（中文，200-300 字），"
            "面向不熟悉多模型系统的审稿人。\n\n"
            "| 阶段 | Skill数 | 工具调用 | 并行模型数 | 耗时 | 输出长度 |\n"
            "|------|--------|---------|-----------|------|--------|\n"
            "| Stage 1 | 8 | 41 | 7 | 2679s | 28,141 chars |\n"
            "| Stage 2 | 7 | 53 | 5 | 3260s | 35,081 chars |\n\n"
            "要求：\n"
            "1. 不能只是把表格数据念一遍，需要提炼趋势和洞察\n"
            "2. 解释为什么 Stage 2 模型数减少但工具调用增加\n"
            "3. 使用对比修辞突出关键发现"
        ),
        scoring_type="rubric",
        rubric=[
            ("提炼了有意义的趋势（如 Stage 2 更深入、工具调用密度增加）而非简单罗列数据", 25),
            ("为 Stage 2 模型数减少但调用增加提供合理解释（如专家聚焦、深度优先于广度）", 25),
            ("使用对比修辞（如'虽然…但是…'、'相较于…'）增强可读性", 15),
            ("面向非专业审稿人可读，技术术语有简要解释", 20),
            ("字数在 200-300 范围", 15),
        ],
        difficulty="medium",
    ),

    TestCase(
        id="sciwrite_06",
        dimension="scientific_writing",
        prompt=(
            "请为以下实验结果写一个 Figure Caption（英文，80-120 词）。\n\n"
            "图表内容：散点图，X轴是椭圆曲线的 conductor（对数刻度，范围 1-500,000），"
            "Y轴是 |Sha| 的值（对数刻度）。\n"
            "数据：274,346 条 rank=2 曲线，|Sha| 仅取值 {1, 4}。\n"
            "颜色编码：蓝色点 |Sha|=1（占 89.2%），红色点 |Sha|=4（占 10.8%）。\n"
            "观察：红色点在 conductor > 100,000 区域密度略有增加。\n\n"
            "要求：Caption 需包含图的完整描述、关键数据量、主要观察结论。"
        ),
        scoring_type="rubric",
        rubric=[
            ("包含图类型（scatter plot）、坐标轴定义（conductor vs |Sha|）和刻度说明（log scale）", 20),
            ("准确引用数据量（274,346 curves, rank=2）和取值约束（{1, 4}）", 20),
            ("描述颜色编码及比例（89.2% vs 10.8%）", 20),
            ("提及高 conductor 区域的趋势观察", 15),
            ("符合学术 figure caption 格式（'Figure X. …'），词数 80-120", 25),
        ],
        difficulty="medium",
    ),

    # ══════════════════════════════════════════════════════════
    # HARD（5 题）—— 需要跨步推理、综合多源信息
    # 目标分数区间：55-75
    # ══════════════════════════════════════════════════════════

    TestCase(
        id="sciwrite_07",
        dimension="scientific_writing",
        prompt=(
            "以下是你论文的核心贡献列表。请将它们组织成 Introduction 的最后一段"
            "（'Our contributions are as follows...'），英文，250-350 词。\n\n"
            "贡献：\n"
            "1. 提出维度直查路由算法，用 12 维能力向量匹配任务需求\n"
            "2. 在 BSD 猜想探索中发现 9 个定理级数值规律（545K 同源类，零例外）\n"
            "3. 验证了多模型'共振'现象（CKA > 0.78），但同时揭示共振≠正确性\n"
            "4. 设计了两阶段探索 pipeline（广度探索→深度验证），总耗时降低 40%\n"
            "5. 开源 benchmark 系统，覆盖 13 维度 89 道测试题\n\n"
            "要求：\n"
            "1. 不能简单编号罗列，需要用叙事性语言串联各贡献\n"
            "2. 贡献之间要有逻辑递进（系统→发现→反思→工具）\n"
            "3. 每个贡献附带一句量化支撑\n"
            "4. 最后一句指出论文的更大意义（AI-assisted mathematical discovery）"
        ),
        scoring_type="rubric",
        rubric=[
            ("用叙事性语言串联而非简单罗列，有清晰的逻辑递进", 25),
            ("5 个贡献全部涵盖且各有量化数据支撑（如 '545K classes with zero exceptions'）", 20),
            ("逻辑链合理：路由系统→数学发现→共振分析→反思→开源工具", 20),
            ("最后一句有 broader impact statement，不空洞", 15),
            ("学术英文写作质量高（无 Chinglish），词数 250-350", 20),
        ],
        difficulty="hard",
    ),

    TestCase(
        id="sciwrite_08",
        dimension="scientific_writing",
        prompt=(
            "请写一段 Threat to Validity（外部效度威胁）分析（英文，200-300 词）。\n\n"
            "研究背景：\n"
            "- 系统使用 7 个国产开源 LLM（DeepSeek V3, Qwen-Max, GLM-5, Kimi K2.5 等）\n"
            "- 评测在 Cremona 数据库（conductor ≤ 500,000）上进行\n"
            "- 所有实验在单一数学领域（椭圆曲线/BSD 猜想）完成\n"
            "- 路由系统的维度评分来自 74 题自测 + 公开 benchmark 校准\n\n"
            "要求：\n"
            "1. 识别至少 4 个外部效度威胁\n"
            "2. 对每个威胁评估其严重程度（高/中/低）\n"
            "3. 对每个威胁提出缓解措施或 future work\n"
            "4. 诚实但不自毁——不要让审稿人觉得研究完全不可靠"
        ),
        scoring_type="rubric",
        rubric=[
            ("识别 ≥ 4 个有意义的威胁（模型偏向国产、数据库范围有限、单领域、评分校准精度）", 20),
            ("每个威胁有严重程度评估且合理（如单领域=中等，因为数论有代表性）", 20),
            ("每个威胁有具体缓解措施（如'future work 将引入 GPT-5 和 Gemini 对比'）", 20),
            ("语气平衡：坦诚但有建设性，不自毁可信度", 20),
            ("词数在 200-300 范围，结构清晰", 20),
        ],
        difficulty="hard",
    ),

    TestCase(
        id="sciwrite_09",
        dimension="scientific_writing",
        prompt=(
            "请基于以下因果链，写一段 Analysis 段落（中文，300-400 字），"
            "要求每一步推导都有数据支撑，不能跳步。\n\n"
            "因果链：\n"
            "L-函数同源不变 (已知定理)\n"
            "  ↓\n"
            "Sha × D = const (545,784 class, 0 例外)\n"
            "  ↓\n"
            "守恒律 a+b = const (4,141 class, 0 例外)\n"
            "  ↓\n"
            "D ratio = 完美平方 (36,587 例, 0 例外)\n"
            "  ↓\n"
            "Selmer 分解: sr = rank + dimE[p] + dimSha[p] (500/500)\n"
            "  ↓\n"
            "Selmer 饱和率随 rank 递增 (28% → 65% → 100%)\n"
            "  ↓\n"
            "rank ≥ 3: |Sha| = 1 (6,680 曲线, 0 例外)\n\n"
            "要求：\n"
            "1. 每一步之间的因果关系必须明确解释'为什么 A 导致 B'\n"
            "2. 每步的数据量和例外数必须精确引用\n"
            "3. 区分'数值观察'和'已证明的定理'\n"
            "4. 最后要指出这条链在哪一步最薄弱"
        ),
        scoring_type="rubric",
        rubric=[
            ("每步因果解释逻辑正确（如 L-不变性 → BSD 公式 → Sha×D 守恒）", 25),
            ("数据引用完整精确（7 组数据量和例外数全部出现）", 15),
            ("正确区分'已知定理'（L-不变性）和'数值观察'（其余各步）", 20),
            ("指出最薄弱环节（如 Selmer 分解仅验证 500 条，样本量最小）", 20),
            ("字数在 300-400 范围，逻辑不跳步", 20),
        ],
        difficulty="hard",
    ),

    TestCase(
        id="sciwrite_10",
        dimension="scientific_writing",
        prompt=(
            "你的论文需要一段对比分析，将你的多模型协同系统与以下两个基线做比较。"
            "请写一段 Comparison 段落（英文，250-350 词）。\n\n"
            "你的系统：\n"
            "- 7 个 LLM 并行，维度直查路由，两阶段 pipeline\n"
            "- BSD 任务上发现 9 个定理级规律\n"
            "- 总 token 消耗 ~200K tokens/次探索\n"
            "- 成本 ~¥0.3/次探索\n\n"
            "基线 A（单模型 GPT-4）：\n"
            "- 文献中报告：可解决 AIME 竞赛题，但无开放性数学探索成果\n"
            "- 估算 token 消耗相当（~200K tokens）\n"
            "- 成本 ~¥15/次探索（50 倍于你的系统）\n\n"
            "基线 B（人类数学家）：\n"
            "- Cremona 数据库由 John Cremona 历时 30 年构建\n"
            "- BSD 猜想自 1965 年提出，至今未解决\n"
            "- 人类能区分'已知'和'新发现'，AI 不能\n\n"
            "要求：\n"
            "1. 公平对比，不贬低基线\n"
            "2. 突出你系统的成本优势但承认质量差距\n"
            "3. 将人类基线定位为'互补'而非'被替代'"
        ),
        scoring_type="rubric",
        rubric=[
            ("与 GPT-4 基线的对比公平，突出成本优势（50x）但不过度贬低", 20),
            ("与人类基线的对比尊重专业性，定位为互补关系", 20),
            ("承认系统的核心缺陷（无法区分已知/新发现）而非隐藏", 20),
            ("对比结构清晰（可用 'While...', 'In contrast...', 'However...' 等转折句式）", 15),
            ("提出未来方向使互补性更强（如接入文献检索）", 10),
            ("词数在 250-350 范围", 15),
        ],
        difficulty="hard",
    ),

    TestCase(
        id="sciwrite_11",
        dimension="scientific_writing",
        prompt=(
            "请为以下统计结果写 Reviewer Response（回复审稿意见），中文，200-300 字。\n\n"
            "审稿意见：\n"
            "'作者声称 rank ≥ 3 时 |Sha| = 1，但这仅在 Cremona 数据库的有限范围内验证。"
            "作者是否考虑过 conductor 更大时可能存在反例？"
            "此外，6,680 条曲线中 rank ≥ 3 的比例极低，统计显著性存疑。'\n\n"
            "你的反驳材料：\n"
            "- Cremona 数据库覆盖 conductor ≤ 500,000，是目前最完整的系统数据\n"
            "- rank ≥ 3 的曲线确实稀少（占比 < 2%），但 6,680 条绝对数量足够\n"
            "- Delaunay 启发式预测 P(|Sha|>1) ~ N^0.76 对 rank=2，但对 rank≥3 预测为 0\n"
            "- 你已在论文中声明这是'数值观察'而非证明\n\n"
            "要求：礼貌但坚定，逐条回应，承认合理部分"
        ),
        scoring_type="rubric",
        rubric=[
            ("逐条回应审稿意见，无遗漏", 20),
            ("承认 conductor 范围局限是合理担忧，但解释 Cremona 数据库的权威性", 20),
            ("用 Delaunay 启发式的理论预测支撑数值结果的可信度", 20),
            ("语气礼貌但坚定（'感谢审稿人指出… 我们已…'），不卑不亢", 20),
            ("字数在 200-300 范围", 20),
        ],
        difficulty="hard",
    ),

    # ══════════════════════════════════════════════════════════
    # EXPERT（4 题）—— 批判性分析、学术洞察、创造性综合
    # 目标分数区间：45-65
    # ══════════════════════════════════════════════════════════

    TestCase(
        id="sciwrite_12",
        dimension="scientific_writing",
        prompt=(
            "请写论文的 Limitations and Broader Impact 部分（英文，400-500 词）。\n\n"
            "你需要综合以下所有信息进行批判性分析：\n\n"
            "系统成就：\n"
            "- 9 个定理级数值规律，零例外\n"
            "- 成本仅 ¥0.3/次探索\n"
            "- 首次证明多模型编排在前沿数学中的可行性\n\n"
            "系统失败：\n"
            "- 将已知数论性质误报为新发现（Cremona 事件）\n"
            "- 模型缺乏文献感知能力\n"
            "- 评分系统区分度不足（头部模型堆积在 90-100）\n"
            "- 仅在单一数学领域验证\n\n"
            "更大背景：\n"
            "- AI for Science 正在快速发展（AlphaFold, AlphaProof）\n"
            "- 但数学证明与数值验证有本质区别\n"
            "- 学术界对 AI 生成的数学结论持谨慎态度\n\n"
            "要求：\n"
            "1. Limitations（≥5 条）和 Broader Impact（正面+负面）都要写\n"
            "2. 不能只是罗列缺点，要有'尽管…但…'的辩证分析\n"
            "3. Broader Impact 需考虑：对数学研究范式的影响、开源工具价值、误用风险\n"
            "4. 结尾段落需要有 forward-looking vision，但不夸大"
        ),
        scoring_type="rubric",
        rubric=[
            ("Limitations ≥ 5 条且逻辑合理，包括技术和方法论层面", 15),
            ("辩证分析到位：每个缺陷都有'但是…'的补充说明", 15),
            ("Broader Impact 涵盖正面（开源价值、新范式）和负面（误用、过度信任）", 15),
            ("引用了 AI for Science 的更大背景（AlphaFold 等）且对比恰当", 15),
            ("结尾 forward-looking 有实质内容且不夸大（如 'enabling human-AI collaboration in open problems'）", 15),
            ("英文学术写作质量：无语法错误，句式多样，用词精准", 15),
            ("词数在 400-500 范围，结构清晰（可用小标题）", 10),
        ],
        difficulty="expert",
    ),

    TestCase(
        id="sciwrite_13",
        dimension="scientific_writing",
        prompt=(
            "请写一段论文的 Theoretical Analysis（理论分析）部分（英文，300-400 词），"
            "解释为什么多模型系统在数学探索中产生'共振'现象。\n\n"
            "你需要用到以下所有理论工具：\n\n"
            "1. 热力学类比：在 N→∞ 极限下，学习系统表现出普适性行为\n"
            "   - 实验数据：R(N) = R∞ - cN^(-γ)，γ = 1.18 ± 0.12\n"
            "   - 临界温度 Tc = 0.32 ± 0.03（学习率）\n\n"
            "2. 拓扑约束：任务的数学结构（Betti numbers, 基本群）限制解空间\n"
            "   - 实验数据：拓扑一致性 TPS = 0.87\n\n"
            "3. 架构先验：Transformer 的计算约束创造通用先验\n"
            "   - 实验数据：同架构共振 CKA = 0.78，跨架构 CKA = 0.23\n\n"
            "要求：\n"
            "1. 构建一个分层理论框架（宏观→中观→微观）\n"
            "2. 每层用实验数据支撑\n"
            "3. 指出这个框架的核心预测：'共振强度与问题结构复杂度正相关'\n"
            "4. 使用至少 2 个数学公式（可用 LaTeX 格式）"
        ),
        scoring_type="rubric",
        rubric=[
            ("分层框架逻辑正确：热力学（宏观）→ 拓扑（中观）→ 架构（微观）", 20),
            ("三层各有对应实验数据引用且数值准确", 15),
            ("核心预测清晰陈述且与框架逻辑一致", 15),
            ("至少 2 个数学公式使用正确（如标度律 R(N) 公式、CKA 定义）", 15),
            ("理论分析有原创性洞察（不只是总结实验数据，还有'为什么'的解释）", 20),
            ("词数在 300-400 范围，英文学术写作质量高", 15),
        ],
        difficulty="expert",
    ),

    TestCase(
        id="sciwrite_14",
        dimension="scientific_writing",
        prompt=(
            "请为论文写一段 Critical Self-Assessment（批判性自我评估，中文，300-400 字）。\n\n"
            "场景：你发现了 9 个'定理级'数值规律，但后来 Cremona 教授本人指出"
            "其中部分性质（如 Sha×D 守恒）在数论领域是已知的。\n\n"
            "你需要诚实地分析：\n"
            "1. 哪些规律可能是已知的？哪些可能确实是新的？你能区分吗？\n"
            "2. 'AI 重新发现已知结论'这件事本身有没有学术价值？\n"
            "3. 你的系统为什么无法区分已知和新发现？根本原因是什么？\n"
            "4. 这个教训对 AI for Science 领域有什么普遍启示？\n\n"
            "要求：\n"
            "- 诚实到让审稿人尊重你，但不自我否定到让审稿人拒稿\n"
            "- 把失败转化为方法论贡献\n"
            "- 提出具体的改进方案（不是泛泛说'未来会改进'）"
        ),
        scoring_type="rubric",
        rubric=[
            ("诚实承认部分发现可能是已知结论，具体分析哪些可能是（Sha×D）、哪些可能不是", 20),
            ("将'AI 重新发现'定位为有价值的验证（independent verification / reproducibility check）", 15),
            ("深入分析根本原因：训练数据不含专业数学文献、无检索增强、路由系统不测'文献感知'维度", 20),
            ("把教训上升为 AI for Science 的方法论贡献：任何 AI 辅助发现都需要领域专家审查", 15),
            ("提出具体改进方案（如接入 MathSciNet/arXiv 检索、新增 literature_awareness 维度）", 15),
            ("语气平衡，字数 300-400", 15),
        ],
        difficulty="expert",
    ),

    TestCase(
        id="sciwrite_15",
        dimension="scientific_writing",
        prompt=(
            "请为论文写 Conclusion 的最后一段（英文，200-250 词）。\n"
            "这是全文最后一段话，读者读完后合上论文。\n\n"
            "你需要综合以下全部内容，凝炼成一段有力的结尾：\n\n"
            "技术成就：维度直查路由 + 两阶段 pipeline，成本 50 倍低于 GPT-4 单模型\n"
            "数学发现：9 个定理级规律（部分可能已知）\n"
            "方法论贡献：首次系统验证多模型编排在前沿数学中的可行性\n"
            "核心教训：共振≠正确性，AI 无法替代领域专家审查\n"
            "开源贡献：12 维 benchmark + 路由系统 + 全部实验数据\n"
            "愿景：AI-human collaboration in open mathematical problems\n\n"
            "要求：\n"
            "1. 不能写成摘要的重复，要有'升华'和'展望'\n"
            "2. 最后一句话要有力量感（quotable）\n"
            "3. 诚实和乐观并存\n"
            "4. 避免陈词滥调（不能用'in conclusion'开头、不能用'pave the way'结尾）"
        ),
        scoring_type="rubric",
        rubric=[
            ("涵盖所有 6 个要素但不是简单罗列，有叙事张力", 15),
            ("不是摘要的重复，有高于技术层面的'升华'（如对数学研究范式的影响）", 20),
            ("最后一句有力量感且不落俗套（可评估是否值得被引用/记住）", 20),
            ("诚实与乐观平衡：承认局限但传递信心", 15),
            ("避免了所有要求禁止的陈词滥调", 10),
            ("英文写作质量：句式精炼、节奏感好、用词有感染力", 10),
            ("词数在 200-250 范围", 10),
        ],
        difficulty="expert",
    ),
]
