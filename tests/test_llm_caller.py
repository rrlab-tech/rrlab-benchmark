"""LLM 调用层单元测试

覆盖：
- llm_caller.get_enabled_models — 筛选已启用且有 API Key 的模型
"""

import pytest

from benchmark.llm_caller import get_enabled_models


def _make_config(providers: dict) -> dict:
    return {"providers": providers}


class TestGetEnabledModels:
    def test_enabled_with_key(self):
        """已启用且有 API Key → 模型出现在结果中"""
        config = _make_config({
            "deepseek": {
                "enabled": True,
                "api_key": "sk-abc",
                "models": [{"id": "deepseek-chat"}, {"id": "deepseek-r1"}],
            }
        })
        models = get_enabled_models(config)
        assert "deepseek/deepseek-chat" in models
        assert "deepseek/deepseek-r1" in models

    def test_disabled_provider_excluded(self):
        """enabled=False → 该 provider 所有模型被排除"""
        config = _make_config({
            "deepseek": {
                "enabled": False,
                "api_key": "sk-abc",
                "models": [{"id": "deepseek-chat"}],
            }
        })
        assert get_enabled_models(config) == []

    def test_missing_api_key_excluded(self):
        """api_key 为空字符串 → 该 provider 所有模型被排除"""
        config = _make_config({
            "deepseek": {
                "enabled": True,
                "api_key": "",
                "models": [{"id": "deepseek-chat"}],
            }
        })
        assert get_enabled_models(config) == []

    def test_none_api_key_excluded(self):
        """api_key 为 None → 被排除"""
        config = _make_config({
            "deepseek": {
                "enabled": True,
                "api_key": None,
                "models": [{"id": "deepseek-chat"}],
            }
        })
        assert get_enabled_models(config) == []

    def test_missing_enabled_field_excluded(self):
        """没有 enabled 字段 → 默认 False，被排除"""
        config = _make_config({
            "deepseek": {
                "api_key": "sk-abc",
                "models": [{"id": "deepseek-chat"}],
            }
        })
        assert get_enabled_models(config) == []

    def test_multiple_providers(self):
        """多个 provider 同时启用"""
        config = _make_config({
            "deepseek": {
                "enabled": True,
                "api_key": "sk-ds",
                "models": [{"id": "deepseek-chat"}],
            },
            "qwen": {
                "enabled": True,
                "api_key": "sk-qw",
                "models": [{"id": "qwen-plus"}],
            },
            "kimi": {
                "enabled": False,
                "api_key": "sk-km",
                "models": [{"id": "moonshot-v1"}],
            },
        })
        models = get_enabled_models(config)
        assert "deepseek/deepseek-chat" in models
        assert "qwen/qwen-plus" in models
        assert "kimi/moonshot-v1" not in models

    def test_model_id_format(self):
        """模型 ID 格式为 '{provider_id}/{model_id}'"""
        config = _make_config({
            "anthropic": {
                "enabled": True,
                "api_key": "sk-ant",
                "models": [{"id": "claude-sonnet-4-6"}],
            }
        })
        models = get_enabled_models(config)
        assert models == ["anthropic/claude-sonnet-4-6"]

    def test_empty_providers(self):
        """空 providers 字典 → 空列表"""
        assert get_enabled_models({"providers": {}}) == []

    def test_no_providers_key(self):
        """config 没有 providers 字段 → 空列表"""
        assert get_enabled_models({}) == []

    def test_empty_models_list(self):
        """provider 已启用但无模型 → 空列表"""
        config = _make_config({
            "deepseek": {
                "enabled": True,
                "api_key": "sk-abc",
                "models": [],
            }
        })
        assert get_enabled_models(config) == []

    def test_non_dict_provider_skipped(self):
        """非字典类型的 provider 条目被跳过，不报错"""
        config = _make_config({
            "deepseek": {
                "enabled": True,
                "api_key": "sk-abc",
                "models": [{"id": "deepseek-chat"}],
            },
            "bad_entry": "not a dict",
        })
        models = get_enabled_models(config)
        assert "deepseek/deepseek-chat" in models

    def test_provider_with_single_model(self):
        """单个模型的 provider"""
        config = _make_config({
            "minimax": {
                "enabled": True,
                "api_key": "sk-mm",
                "models": [{"id": "MiniMax-M2.5"}],
            }
        })
        models = get_enabled_models(config)
        assert models == ["minimax/MiniMax-M2.5"]
