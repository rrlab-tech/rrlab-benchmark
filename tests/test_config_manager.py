"""配置管理器单元测试

覆盖：
- config_manager.merge_provider_configs — 深度合并逻辑
- config_manager.ConfigManager — set_api_key / set_model_price / add_model
"""

import pytest
import tempfile
from pathlib import Path

import yaml

from benchmark.config_manager import merge_provider_configs, ConfigManager


# ─────────────────────────────────────────
#  merge_provider_configs
# ─────────────────────────────────────────

class TestMergeProviderConfigs:
    def _base(self):
        return {
            "providers": {
                "deepseek": {
                    "api_key": "",
                    "enabled": False,
                    "base_url": "https://api.deepseek.com/v1",
                    "models": [
                        {"id": "deepseek-chat", "display_name": "DeepSeek V3", "cost_input_per_m": 1.0, "cost_output_per_m": 3.0}
                    ],
                }
            },
            "litellm_prefixes": {"deepseek": "openai"},
        }

    def test_empty_local_returns_official(self):
        official = self._base()
        result = merge_provider_configs(official, {})
        assert result == official

    def test_api_key_override(self):
        official = self._base()
        local = {"providers": {"deepseek": {"api_key": "sk-abc123", "enabled": True}}}
        result = merge_provider_configs(official, local)
        assert result["providers"]["deepseek"]["api_key"] == "sk-abc123"
        assert result["providers"]["deepseek"]["enabled"] is True

    def test_base_url_preserved(self):
        """local 覆盖 api_key 时，official 的 base_url 应保留"""
        official = self._base()
        local = {"providers": {"deepseek": {"api_key": "sk-abc"}}}
        result = merge_provider_configs(official, local)
        assert result["providers"]["deepseek"]["base_url"] == "https://api.deepseek.com/v1"

    def test_model_price_override(self):
        """local 中同 id 的模型覆盖 official"""
        official = self._base()
        local = {
            "providers": {
                "deepseek": {
                    "models": [{"id": "deepseek-chat", "cost_input_per_m": 2.0, "cost_output_per_m": 6.0}]
                }
            }
        }
        result = merge_provider_configs(official, local)
        models = {m["id"]: m for m in result["providers"]["deepseek"]["models"]}
        assert models["deepseek-chat"]["cost_input_per_m"] == 2.0

    def test_new_model_appended(self):
        """local 中新 id 的模型追加到 official"""
        official = self._base()
        local = {
            "providers": {
                "deepseek": {
                    "models": [{"id": "deepseek-r2", "display_name": "DeepSeek R2"}]
                }
            }
        }
        result = merge_provider_configs(official, local)
        model_ids = [m["id"] for m in result["providers"]["deepseek"]["models"]]
        assert "deepseek-chat" in model_ids
        assert "deepseek-r2" in model_ids

    def test_new_provider_added(self):
        """local 中全新 provider 整体追加"""
        official = self._base()
        local = {
            "providers": {
                "newprovider": {
                    "api_key": "sk-new",
                    "enabled": True,
                    "models": [{"id": "model-x"}],
                }
            }
        }
        result = merge_provider_configs(official, local)
        assert "newprovider" in result["providers"]
        assert result["providers"]["newprovider"]["api_key"] == "sk-new"

    def test_official_provider_unchanged(self):
        """未被 local 涉及的 provider 保持不变"""
        official = self._base()
        local = {"providers": {"newprovider": {"api_key": "sk-new"}}}
        result = merge_provider_configs(official, local)
        assert "deepseek" in result["providers"]

    def test_litellm_prefixes_merged(self):
        """litellm_prefixes 被合并（local 追加/覆盖）"""
        official = self._base()
        local = {"litellm_prefixes": {"newprovider": "openai", "deepseek": "custom"}}
        result = merge_provider_configs(official, local)
        assert result["litellm_prefixes"]["newprovider"] == "openai"
        assert result["litellm_prefixes"]["deepseek"] == "custom"

    def test_no_litellm_in_local(self):
        """local 没有 litellm_prefixes 时，official 的保持不变"""
        official = self._base()
        local = {"providers": {"deepseek": {"api_key": "sk-x"}}}
        result = merge_provider_configs(official, local)
        assert result["litellm_prefixes"] == {"deepseek": "openai"}


# ─────────────────────────────────────────
#  ConfigManager
# ─────────────────────────────────────────

@pytest.fixture
def tmp_config(tmp_path):
    """返回一个临时 ConfigManager，使用 tmp_path 下的 local.yaml"""
    local_path = tmp_path / "providers.local.yaml"
    return ConfigManager(local_path=local_path)


class TestConfigManagerSetApiKey:
    def test_creates_file_on_first_write(self, tmp_config):
        tmp_config.set_api_key("deepseek", "sk-test-key")
        assert tmp_config.local_path.exists()

    def test_api_key_written(self, tmp_config):
        tmp_config.set_api_key("deepseek", "sk-test-key")
        data = yaml.safe_load(tmp_config.local_path.read_text())
        assert data["providers"]["deepseek"]["api_key"] == "sk-test-key"

    def test_enabled_set_true(self, tmp_config):
        tmp_config.set_api_key("deepseek", "sk-test-key")
        data = yaml.safe_load(tmp_config.local_path.read_text())
        assert data["providers"]["deepseek"]["enabled"] is True

    def test_overwrite_existing_key(self, tmp_config):
        tmp_config.set_api_key("deepseek", "sk-old")
        tmp_config.set_api_key("deepseek", "sk-new")
        data = yaml.safe_load(tmp_config.local_path.read_text())
        assert data["providers"]["deepseek"]["api_key"] == "sk-new"

    def test_multiple_providers(self, tmp_config):
        tmp_config.set_api_key("deepseek", "sk-ds")
        tmp_config.set_api_key("qwen", "sk-qw")
        data = yaml.safe_load(tmp_config.local_path.read_text())
        assert data["providers"]["deepseek"]["api_key"] == "sk-ds"
        assert data["providers"]["qwen"]["api_key"] == "sk-qw"


class TestConfigManagerSetModelPrice:
    def test_new_model_entry_created(self, tmp_config):
        tmp_config.set_model_price("deepseek", "deepseek-chat", 2.0, 6.0)
        data = yaml.safe_load(tmp_config.local_path.read_text())
        models = data["providers"]["deepseek"]["models"]
        m = next((m for m in models if m["id"] == "deepseek-chat"), None)
        assert m is not None
        assert m["cost_input_per_m"] == 2.0
        assert m["cost_output_per_m"] == 6.0

    def test_existing_model_price_updated(self, tmp_config):
        tmp_config.set_model_price("deepseek", "deepseek-chat", 1.0, 3.0)
        tmp_config.set_model_price("deepseek", "deepseek-chat", 2.0, 6.0)
        data = yaml.safe_load(tmp_config.local_path.read_text())
        models = data["providers"]["deepseek"]["models"]
        m = next(m for m in models if m["id"] == "deepseek-chat")
        assert m["cost_input_per_m"] == 2.0
        # 只有一条记录（不重复追加）
        chat_entries = [m for m in models if m["id"] == "deepseek-chat"]
        assert len(chat_entries) == 1

    def test_different_models_not_overwritten(self, tmp_config):
        tmp_config.set_model_price("deepseek", "deepseek-chat", 1.0, 3.0)
        tmp_config.set_model_price("deepseek", "deepseek-r1", 4.0, 16.0)
        data = yaml.safe_load(tmp_config.local_path.read_text())
        model_ids = [m["id"] for m in data["providers"]["deepseek"]["models"]]
        assert "deepseek-chat" in model_ids
        assert "deepseek-r1" in model_ids


class TestConfigManagerAddModel:
    def test_add_new_model(self, tmp_config):
        tmp_config.add_model("openai", "gpt-5", "GPT-5", 36.0, 144.0, 256)
        data = yaml.safe_load(tmp_config.local_path.read_text())
        models = data["providers"]["openai"]["models"]
        m = next(m for m in models if m["id"] == "gpt-5")
        assert m["display_name"] == "GPT-5"
        assert m["cost_input_per_m"] == 36.0
        assert m["cost_output_per_m"] == 144.0
        assert m["max_context_k"] == 256

    def test_update_existing_model(self, tmp_config):
        tmp_config.add_model("openai", "gpt-5", "GPT-5 Old", 36.0, 144.0, 256)
        tmp_config.add_model("openai", "gpt-5", "GPT-5 New", 40.0, 160.0, 512)
        data = yaml.safe_load(tmp_config.local_path.read_text())
        models = data["providers"]["openai"]["models"]
        m = next(m for m in models if m["id"] == "gpt-5")
        assert m["display_name"] == "GPT-5 New"
        assert m["cost_input_per_m"] == 40.0
        # 不重复追加
        assert len([x for x in models if x["id"] == "gpt-5"]) == 1

    def test_default_context_128k(self, tmp_config):
        tmp_config.add_model("openai", "gpt-x", "GPT-X", 10.0, 40.0)
        data = yaml.safe_load(tmp_config.local_path.read_text())
        m = next(m for m in data["providers"]["openai"]["models"] if m["id"] == "gpt-x")
        assert m["max_context_k"] == 128
