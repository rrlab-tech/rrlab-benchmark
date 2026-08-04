"""测试用例汇总 — R1 + Kimi 合并题库（74 题 + scientific_writing 15 题）"""

from benchmark.cases.coding import CODING_TESTS
from benchmark.cases.math_reasoning import MATH_TESTS
from benchmark.cases.logic import LOGIC_TESTS
from benchmark.cases.instruction_following import INSTRUCTION_FOLLOWING_TESTS
from benchmark.cases.long_context import LONG_CONTEXT_TESTS
from benchmark.cases.agent_tool_use import TOOL_USE_TESTS
from benchmark.cases.chinese_writing import WRITING_TESTS
from benchmark.cases.scientific_writing import SCIENTIFIC_WRITING_TESTS
from benchmark.cases.reasoning import REASONING_TESTS
from benchmark.cases.knowledge_tech import KNOWLEDGE_TECH_TESTS
from benchmark.cases.knowledge_business import KNOWLEDGE_BUSINESS_TESTS
from benchmark.cases.knowledge_legal import KNOWLEDGE_LEGAL_TESTS
from benchmark.cases.knowledge_medical import KNOWLEDGE_MEDICAL_TESTS

ALL_TESTS = (
      CODING_TESTS
    + MATH_TESTS
    + LOGIC_TESTS
    + INSTRUCTION_FOLLOWING_TESTS
    + LONG_CONTEXT_TESTS
    + TOOL_USE_TESTS
    + WRITING_TESTS
    + SCIENTIFIC_WRITING_TESTS
    + REASONING_TESTS
    + KNOWLEDGE_TECH_TESTS
    + KNOWLEDGE_BUSINESS_TESTS
    + KNOWLEDGE_LEGAL_TESTS
    + KNOWLEDGE_MEDICAL_TESTS
)

DIMENSIONS = [
    "coding",
    "math_reasoning",
    "logic",
    "instruction_following",
    "long_context",
    "agent_tool_use",
    "chinese_writing",
    "scientific_writing",
    "reasoning",
    "knowledge_tech",
    "knowledge_business",
    "knowledge_legal",
    "knowledge_medical",
]
