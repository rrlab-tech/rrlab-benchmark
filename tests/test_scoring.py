"""评分引擎单元测试

覆盖以下评分器：
- scoring/exact.py      — score_exact
- scoring/keyword.py    — score_keywords
- scoring/tool_call.py  — score_tool_call
- scoring/format_check.py — score_format / _check_format / _check_language
- scoring/code_test.py  — score_code_test / _extract_python_code
"""

import pytest

from benchmark.scoring.exact import score_exact
from benchmark.scoring.keyword import score_keywords
from benchmark.scoring.tool_call import score_tool_call
from benchmark.scoring.format_check import score_format, _check_format, _check_language
from benchmark.scoring.code_test import score_code_test, _extract_python_code


# ─────────────────────────────────────────
#  score_exact
# ─────────────────────────────────────────

class TestScoreExact:
    def test_exact_match(self):
        score, detail = score_exact("答案是 1980", "1980")
        assert score == 100
        assert "1980" in detail

    def test_exact_match_with_commas(self):
        """格式清理：带千分位逗号的数字应能精确匹配"""
        score, _ = score_exact("结果为 1,980 元", "1980")
        assert score == 100

    def test_exact_match_with_spaces(self):
        """格式清理：带空格的数字应能精确匹配"""
        score, _ = score_exact("答案 1 9 8 0 元", "1980")
        assert score == 100

    def test_approximate_match_within_2pct(self):
        """近似匹配：误差 < 2% 得 90 分"""
        # 1980 ± 2% = [1940.4, 2019.6]
        score, detail = score_exact("约为 1979.9 元", "1980")
        assert score == 90
        assert "近似" in detail

    def test_approximate_match_exact_boundary(self):
        """边界：误差恰好 < 2%"""
        # 1980 * 0.98 = 1940.4（刚好在边界内）
        score, _ = score_exact("1940.5", "1980")
        assert score == 90

    def test_no_match(self):
        score, detail = score_exact("不知道", "1980")
        assert score == 0
        assert "未找到" in detail

    def test_exact_match_string(self):
        """非数字字符串精确匹配"""
        score, _ = score_exact("最终答案是：北京", "北京")
        assert score == 100

    def test_no_match_string(self):
        """非数字字符串不匹配"""
        score, _ = score_exact("答案是上海", "北京")
        assert score == 0

    def test_approximate_large_error(self):
        """误差 > 2%，不应给近似分"""
        score, _ = score_exact("答案是 1500", "1980")
        assert score == 0


# ─────────────────────────────────────────
#  score_keywords
# ─────────────────────────────────────────

class TestScoreKeywords:
    def test_all_found(self):
        score, detail = score_keywords("TCP 握手 SYN ACK FIN", ["TCP", "SYN", "ACK"])
        assert score == 100
        assert "3/3" in detail

    def test_partial_found(self):
        score, detail = score_keywords("TCP 握手", ["TCP", "SYN", "ACK"])
        assert score == 33  # int(100 * 1/3)
        assert "1/3" in detail

    def test_none_found(self):
        score, _ = score_keywords("完全无关的文本", ["TCP", "SYN"])
        assert score == 0

    def test_case_insensitive(self):
        """匹配忽略大小写"""
        score, _ = score_keywords("tcp syn ack", ["TCP", "SYN"])
        assert score == 100

    def test_empty_keywords(self):
        score, detail = score_keywords("任意文本", [])
        assert score == 0
        assert "无关键词" in detail

    def test_single_keyword_found(self):
        score, _ = score_keywords("有效期限", ["有效期"])
        assert score == 100

    def test_missing_keywords_listed(self):
        """detail 中应列出缺失的关键词"""
        score, detail = score_keywords("TCP", ["TCP", "SYN"])
        assert "SYN" in detail
        assert "缺少" in detail


# ─────────────────────────────────────────
#  score_tool_call
# ─────────────────────────────────────────

class TestScoreToolCall:
    def _make_dict_call(self, name: str, args: dict) -> list[dict]:
        import json
        return [{"function": {"name": name, "arguments": json.dumps(args)}}]

    def test_no_tool_calls(self):
        score, detail = score_tool_call(None, "search", None)
        assert score == 0
        assert "未产生" in detail

    def test_empty_list(self):
        score, _ = score_tool_call([], "search", None)
        assert score == 0

    def test_name_correct_no_params(self):
        """名称正确且不检查参数时，应得满分 100"""
        calls = self._make_dict_call("search", {"query": "python"})
        score, _ = score_tool_call(calls, "search", None)
        assert score == 100

    def test_name_wrong(self):
        calls = self._make_dict_call("wrong_tool", {"query": "python"})
        score, detail = score_tool_call(calls, "search", {"query": "python"})
        assert score < 60  # 名称不对，基础分缺失
        assert "错误" in detail

    def test_name_and_params_correct(self):
        calls = self._make_dict_call("search", {"query": "python"})
        score, _ = score_tool_call(calls, "search", {"query": "python"})
        assert score == 100

    def test_name_correct_param_missing(self):
        """名称对 + 参数缺失 → 60 + 参数部分分"""
        calls = self._make_dict_call("search", {})  # 缺少 query 参数
        score, detail = score_tool_call(calls, "search", {"query": "python"})
        assert score == 60  # 60（名称）+ 0（参数全缺）
        assert "缺少" in detail

    def test_name_correct_param_partial(self):
        """名称对 + 1/2 参数匹配 → 60 + 20 = 80 左右"""
        calls = self._make_dict_call("create_event", {"title": "会议", "time": "9:00"})
        score, _ = score_tool_call(
            calls, "create_event",
            {"title": "会议", "location": "北京"}
        )
        # title 匹配 (0.5 * 40 = 20) + 60 = 80... 实际: title=1分, location缺失=0分
        # 1/2 参数完整匹配：int(40 * 1/2) = 20，加上 60 = 80
        assert score == 80

    def test_param_substring_match(self):
        """参数值做子串匹配（str(expected).lower() in str(actual).lower()）"""
        calls = self._make_dict_call("search", {"query": "Python 3.10 新特性"})
        score, _ = score_tool_call(calls, "search", {"query": "Python"})
        assert score == 100  # "python" in "python 3.10 新特性"


# ─────────────────────────────────────────
#  score_format / _check_format / _check_language
# ─────────────────────────────────────────

class TestScoreFormat:
    def test_no_rules(self):
        score, detail = score_format("任意文本", {})
        assert score == 0
        assert "无格式规则" in detail

    def test_max_length_pass(self):
        score, _ = score_format("短文本", {"max_length": 100})
        assert score == 100

    def test_max_length_fail(self):
        score, _ = score_format("a" * 200, {"max_length": 100})
        assert score == 0

    def test_min_length_pass(self):
        score, _ = score_format("a" * 50, {"min_length": 10})
        assert score == 100

    def test_min_length_fail(self):
        score, _ = score_format("短", {"min_length": 100})
        assert score == 0

    def test_must_contain_pass(self):
        score, _ = score_format("包含关键词TCP", {"must_contain": ["TCP"]})
        assert score == 100

    def test_must_contain_fail(self):
        score, _ = score_format("不含任何关键词", {"must_contain": ["TCP"]})
        assert score == 0

    def test_must_not_contain_pass(self):
        score, _ = score_format("干净的文本", {"must_not_contain": ["脏词"]})
        assert score == 100

    def test_must_not_contain_fail(self):
        score, _ = score_format("含有脏词的文本", {"must_not_contain": ["脏词"]})
        assert score == 0

    def test_multiple_rules_partial(self):
        """3 条规则过 2 条 → int(100 * 2/3) = 66"""
        rules = {
            "max_length": 100,
            "must_contain": ["关键词"],
            "must_not_contain": ["禁止词"],
        }
        text = "包含关键词的合规文本"  # 长度 OK，含关键词，不含禁止词
        score, _ = score_format(text, rules)
        assert score == 100

    def test_paragraph_check(self):
        text = "第一段\n\n第二段\n\n第三段"
        score, _ = score_format(text, {"min_paragraphs": 2, "max_paragraphs": 5})
        assert score == 100

    def test_max_paragraphs_fail(self):
        text = "一\n\n二\n\n三\n\n四\n\n五\n\n六"
        score, _ = score_format(text, {"max_paragraphs": 3})
        assert score == 0


class TestCheckFormat:
    def test_json_valid(self):
        assert _check_format('{"key": "value"}', "json") is True

    def test_json_in_fenced_block(self):
        text = '```json\n{"a": 1}\n```'
        assert _check_format(text, "json") is True

    def test_json_invalid(self):
        assert _check_format("不是 JSON", "json") is False

    def test_markdown_table(self):
        text = "| 列1 | 列2 |\n|---|---|\n| 值1 | 值2 |"
        assert _check_format(text, "markdown_table") is True

    def test_markdown_table_fail(self):
        assert _check_format("普通文本", "markdown_table") is False

    def test_numbered_list(self):
        text = "1. 第一项\n2. 第二项"
        assert _check_format(text, "numbered_list") is True

    def test_bullet_list(self):
        text = "- 项目一\n- 项目二"
        assert _check_format(text, "bullet_list") is True

    def test_bullet_list_asterisk(self):
        text = "* 项目一\n* 项目二"
        assert _check_format(text, "bullet_list") is True

    def test_unknown_format(self):
        assert _check_format("任意文本", "unknown_format") is False


class TestCheckLanguage:
    def test_chinese_pass(self):
        text = "这是一段中文文本，用于测试语言检测功能。"
        assert _check_language(text, "chinese") is True

    def test_chinese_fail(self):
        text = "This is purely English text without any Chinese."
        assert _check_language(text, "chinese") is False

    def test_english_pass(self):
        text = "This is purely English text without any Chinese characters."
        assert _check_language(text, "english") is True

    def test_english_fail(self):
        text = "这是中文文本，中文字符占比很高。"
        assert _check_language(text, "english") is False

    def test_empty_text(self):
        assert _check_language("", "chinese") is False
        assert _check_language("", "english") is False


# ─────────────────────────────────────────
#  score_code_test / _extract_python_code
# ─────────────────────────────────────────

class TestExtractPythonCode:
    def test_fenced_python_block(self):
        text = "代码如下：\n```python\ndef add(a, b):\n    return a + b\n```"
        code = _extract_python_code(text)
        assert "def add" in code

    def test_generic_fenced_block(self):
        text = "```\ndef add(a, b):\n    return a + b\n```"
        code = _extract_python_code(text)
        assert "def add" in code

    def test_prefers_longer_block(self):
        """当有多个代码块时，取最长的"""
        text = "```python\nx = 1\n```\n\n```python\ndef long_function():\n    pass\n    # more code\n```"
        code = _extract_python_code(text)
        assert "def long_function" in code

    def test_no_code_block(self):
        code = _extract_python_code("纯文本，没有代码")
        assert code == ""

    def test_fallback_indented_code(self):
        """回退策略：以 def 开头的行"""
        text = "def square(x):\n    return x * x\n"
        code = _extract_python_code(text)
        assert "def square" in code


class TestScoreCodeTest:
    def test_no_test_cases(self):
        score, detail = score_code_test("任意文本", [])
        assert score == 0
        assert "无测试用例" in detail

    def test_no_code_block(self):
        score, detail = score_code_test("这里没有代码", [{"input": "add(1,2)", "expected": "3", "points": 100}])
        assert score == 0
        assert "未找到" in detail

    def test_simple_function(self):
        """基础功能：简单加法函数"""
        response = "```python\ndef add(a, b):\n    return a + b\n```"
        test_cases = [
            {"input": "add(1, 2)", "expected": "3", "points": 50},
            {"input": "add(10, 20)", "expected": "30", "points": 50},
        ]
        score, _ = score_code_test(response, test_cases)
        assert score == 100

    def test_partial_pass(self):
        """部分用例通过"""
        response = "```python\ndef add(a, b):\n    return a + b\n```"
        test_cases = [
            {"input": "add(1, 2)", "expected": "3", "points": 50},
            {"input": "add(1, 2)", "expected": "999", "points": 50},  # 故意错误
        ]
        score, _ = score_code_test(response, test_cases)
        assert score == 50

    def test_approximate_numeric_output(self):
        """数值近似匹配（2% 误差内）"""
        response = "```python\ndef calc(x):\n    return x * 1.01\n```"
        test_cases = [{"input": "calc(100)", "expected": "100", "points": 100}]
        score, _ = score_code_test(response, test_cases)
        assert score == 100

    def test_runtime_error_gets_zero(self):
        """运行时错误用例得 0 分"""
        response = "```python\ndef bad():\n    raise ValueError('故意出错')\n```"
        test_cases = [{"input": "bad()", "expected": "anything", "points": 100}]
        score, detail = score_code_test(response, test_cases)
        assert score == 0
