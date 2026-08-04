"""执行器单元测试

覆盖：
- runner.compute_test_hash  — 题目哈希计算
- runner._compute_dimension_scores — 加权评分与等级映射
"""

import pytest

from benchmark.models import TestCase, TestResult, ModelReport
from benchmark.runner import compute_test_hash, _compute_dimension_scores


# ─────────────────────────────────────────
#  compute_test_hash
# ─────────────────────────────────────────

def _make_test(id_: str, prompt: str = "prompt", answer: str | None = None, keywords: list | None = None) -> TestCase:
    return TestCase(
        id=id_,
        dimension="coding",
        prompt=prompt,
        expected_answer=answer,
        expected_keywords=keywords or [],
    )


class TestComputeTestHash:
    def test_deterministic(self):
        """相同题目集产生相同哈希"""
        tests = [_make_test("t1", "问题1"), _make_test("t2", "问题2")]
        assert compute_test_hash(tests) == compute_test_hash(tests)

    def test_order_independent(self):
        """哈希与题目顺序无关（按 id 排序）"""
        tests_a = [_make_test("t1"), _make_test("t2")]
        tests_b = [_make_test("t2"), _make_test("t1")]
        assert compute_test_hash(tests_a) == compute_test_hash(tests_b)

    def test_different_prompts(self):
        """不同 prompt 产生不同哈希"""
        tests_a = [_make_test("t1", "问题A")]
        tests_b = [_make_test("t1", "问题B")]
        assert compute_test_hash(tests_a) != compute_test_hash(tests_b)

    def test_different_answers(self):
        """不同期望答案产生不同哈希"""
        tests_a = [_make_test("t1", answer="42")]
        tests_b = [_make_test("t1", answer="43")]
        assert compute_test_hash(tests_a) != compute_test_hash(tests_b)

    def test_different_keywords(self):
        """不同关键词产生不同哈希"""
        tests_a = [_make_test("t1", keywords=["TCP"])]
        tests_b = [_make_test("t1", keywords=["UDP"])]
        assert compute_test_hash(tests_a) != compute_test_hash(tests_b)

    def test_hash_length(self):
        """哈希长度为 16 位十六进制"""
        tests = [_make_test("t1")]
        h = compute_test_hash(tests)
        assert len(h) == 16
        assert all(c in "0123456789abcdef" for c in h)

    def test_single_test(self):
        """单题也能正常计算"""
        tests = [_make_test("t1", "单题测试")]
        h = compute_test_hash(tests)
        assert len(h) == 16

    def test_with_answer_and_keywords(self):
        """同时包含 answer 和 keywords 时不影响确定性"""
        tests = [_make_test("t1", "问题", answer="42", keywords=["关键词"])]
        assert compute_test_hash(tests) == compute_test_hash(tests)


# ─────────────────────────────────────────
#  _compute_dimension_scores
# ─────────────────────────────────────────

def _make_result(test_id: str, dim: str, score: int, difficulty: str = "medium") -> TestResult:
    return TestResult(
        test_id=test_id,
        dimension=dim,
        model_id="test_model",
        score=score,
        max_score=100,
        response="",
        tool_calls=None,
        latency_ms=500,
        difficulty=difficulty,
    )


class TestComputeDimensionScores:
    def test_equal_weight_medium(self):
        """全 medium 题：加权均分 = 算术均分"""
        report = ModelReport(model_id="m")
        report.test_results = [
            _make_result("t1", "coding", 80, "medium"),
            _make_result("t2", "coding", 60, "medium"),
        ]
        _compute_dimension_scores(report, {"coding"})
        assert report.dimension_scores["coding"] == 70.0

    def test_weighted_scoring(self):
        """加权评分：expert 题权重高于 easy 题"""
        report = ModelReport(model_id="m")
        # easy(0.5): 100, expert(2.0): 0
        # weighted = (100*0.5 + 0*2.0) / (0.5 + 2.0) = 50/2.5 = 20.0
        report.test_results = [
            _make_result("t1", "coding", 100, "easy"),
            _make_result("t2", "coding", 0, "expert"),
        ]
        _compute_dimension_scores(report, {"coding"})
        assert report.dimension_scores["coding"] == 20.0

    def test_grade_5(self):
        """>=85 分 → 等级 5"""
        report = ModelReport(model_id="m")
        report.test_results = [_make_result("t1", "coding", 90, "medium")]
        _compute_dimension_scores(report, {"coding"})
        assert report.dimension_grades["coding"] == 5

    def test_grade_4(self):
        """>=65 且 <85 → 等级 4"""
        report = ModelReport(model_id="m")
        report.test_results = [_make_result("t1", "coding", 70, "medium")]
        _compute_dimension_scores(report, {"coding"})
        assert report.dimension_grades["coding"] == 4

    def test_grade_3(self):
        """>=45 且 <65 → 等级 3"""
        report = ModelReport(model_id="m")
        report.test_results = [_make_result("t1", "coding", 55, "medium")]
        _compute_dimension_scores(report, {"coding"})
        assert report.dimension_grades["coding"] == 3

    def test_grade_2(self):
        """>=25 且 <45 → 等级 2"""
        report = ModelReport(model_id="m")
        report.test_results = [_make_result("t1", "coding", 30, "medium")]
        _compute_dimension_scores(report, {"coding"})
        assert report.dimension_grades["coding"] == 2

    def test_grade_1(self):
        """<25 → 等级 1"""
        report = ModelReport(model_id="m")
        report.test_results = [_make_result("t1", "coding", 10, "medium")]
        _compute_dimension_scores(report, {"coding"})
        assert report.dimension_grades["coding"] == 1

    def test_grade_boundary_85(self):
        """边界值：恰好 85 → 等级 5"""
        report = ModelReport(model_id="m")
        report.test_results = [_make_result("t1", "coding", 85, "medium")]
        _compute_dimension_scores(report, {"coding"})
        assert report.dimension_grades["coding"] == 5

    def test_grade_boundary_65(self):
        """边界值：恰好 65 → 等级 4"""
        report = ModelReport(model_id="m")
        report.test_results = [_make_result("t1", "coding", 65, "medium")]
        _compute_dimension_scores(report, {"coding"})
        assert report.dimension_grades["coding"] == 4

    def test_unknown_difficulty_defaults_to_medium(self):
        """未知难度值默认使用 medium 权重(1.0)"""
        report = ModelReport(model_id="m")
        report.test_results = [_make_result("t1", "coding", 80, "unknown")]
        _compute_dimension_scores(report, {"coding"})
        assert report.dimension_scores["coding"] == 80.0

    def test_multiple_dimensions(self):
        """多个维度独立计算"""
        report = ModelReport(model_id="m")
        report.test_results = [
            _make_result("c1", "coding", 90, "medium"),
            _make_result("m1", "math", 50, "medium"),
        ]
        _compute_dimension_scores(report, {"coding", "math"})
        assert report.dimension_scores["coding"] == 90.0
        assert report.dimension_scores["math"] == 50.0

    def test_empty_dimension_skipped(self):
        """空维度不写入结果"""
        report = ModelReport(model_id="m")
        report.test_results = [_make_result("t1", "coding", 80)]
        _compute_dimension_scores(report, {"coding", "empty_dim"})
        assert "empty_dim" not in report.dimension_scores

    def test_avg_latency_calculation(self):
        """排除 latency=0 的失败记录后计算平均延迟"""
        report = ModelReport(model_id="m")
        report.test_results = [
            TestResult("t1", "coding", "m", 80, 100, "", None, 1000),
            TestResult("t2", "coding", "m", 0, 100, "", None, 0, error="timeout"),  # 失败
            TestResult("t3", "coding", "m", 90, 100, "", None, 500),
        ]
        _compute_dimension_scores(report, {"coding"})
        assert report.avg_latency_ms == 750  # (1000 + 500) / 2

    def test_error_count(self):
        """统计有 error 字段的记录数"""
        report = ModelReport(model_id="m")
        report.test_results = [
            TestResult("t1", "coding", "m", 80, 100, "", None, 500),
            TestResult("t2", "coding", "m", 0, 100, "", None, 0, error="failed"),
            TestResult("t3", "coding", "m", 0, 100, "", None, 0, error="timeout"),
        ]
        _compute_dimension_scores(report, {"coding"})
        assert report.error_count == 2

    def test_all_difficulty_weights(self):
        """验证四种难度权重：easy=0.5, medium=1.0, hard=1.5, expert=2.0"""
        report = ModelReport(model_id="m")
        # 每种难度得 100 分 → 加权均分仍为 100
        report.test_results = [
            _make_result("t1", "coding", 100, "easy"),
            _make_result("t2", "coding", 100, "medium"),
            _make_result("t3", "coding", 100, "hard"),
            _make_result("t4", "coding", 100, "expert"),
        ]
        _compute_dimension_scores(report, {"coding"})
        assert report.dimension_scores["coding"] == 100.0

    def test_weighted_formula_correctness(self):
        """验证加权公式：Σ(score×weight)/Σ(weight)

        2 easy(score=80) + 1 hard(score=50)
        = (80*0.5 + 80*0.5 + 50*1.5) / (0.5 + 0.5 + 1.5)
        = (40 + 40 + 75) / 2.5
        = 155 / 2.5
        = 62.0
        """
        report = ModelReport(model_id="m")
        report.test_results = [
            _make_result("t1", "coding", 80, "easy"),
            _make_result("t2", "coding", 80, "easy"),
            _make_result("t3", "coding", 50, "hard"),
        ]
        _compute_dimension_scores(report, {"coding"})
        assert report.dimension_scores["coding"] == 62.0
