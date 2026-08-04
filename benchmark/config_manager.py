"""配置管理器 — 管理 providers.local.yaml 的读写与合并

提供功能：
- merge_provider_configs(): 将 local 配置深度合并到 official 配置
- ConfigManager: 读写 providers.local.yaml（设置 Key、更新价格、添加模型）

合并规则（providers.local.yaml 优先级更高）：
- 同名 Provider：local 的 api_key / enabled / base_url 覆盖官方
- models 列表：local 中同 id 的模型覆盖官方，新 id 追加
- litellm_prefixes：local 追加 / 覆盖官方
- providers.local.yaml 只需写差异，不存在时直接使用官方配置
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

# 项目根目录（benchmark/ 包的上一级）
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
_LOCAL_CONFIG_PATH = _PROJECT_ROOT / "config" / "providers.local.yaml"


def _resolve_path(path: str) -> Path:
    """解析配置文件路径：优先使用原始路径，找不到则在项目根目录下查找"""
    p = Path(path)
    if p.exists():
        return p
    alt = _PROJECT_ROOT / path
    if alt.exists():
        return alt
    return p  # 返回原始路径（写入时使用）


def _load_yaml(path: Path) -> dict:
    """安全加载 YAML 文件，文件不存在时返回空字典"""
    if not path.exists():
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def _save_yaml(path: Path, data: dict) -> None:
    """将字典写入 YAML 文件，自动创建父目录"""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        yaml.dump(data, f, allow_unicode=True, default_flow_style=False, sort_keys=False)


def _merge_providers(base: dict, local: dict) -> dict:
    """将 local providers 深度合并到 base providers

    合并规则：
    - local 的 api_key / enabled / base_url 等字段覆盖 base
    - models 按 id 合并：local 中同 id 的条目覆盖 base，新 id 追加
    - base 中未被 local 涉及的 provider 保持不变
    """
    result: dict[str, Any] = {}
    for pid, pconf in base.items():
        result[pid] = dict(pconf) if isinstance(pconf, dict) else pconf

    for pid, local_pconf in local.items():
        if not isinstance(local_pconf, dict):
            result[pid] = local_pconf
            continue

        if pid not in result:
            result[pid] = local_pconf
            continue

        merged = dict(result[pid])

        # 覆盖非 models 字段（api_key, enabled, base_url 等）
        for field, val in local_pconf.items():
            if field != "models":
                merged[field] = val

        # 合并 models 列表：以 id 为 key，local 覆盖 base，新增追加
        if "models" in local_pconf:
            base_models: dict[str, dict] = {
                m["id"]: dict(m) for m in merged.get("models", [])
            }
            for lm in local_pconf["models"]:
                base_models[lm["id"]] = lm
            merged["models"] = list(base_models.values())

        result[pid] = merged

    return result


def merge_provider_configs(official: dict, local: dict) -> dict:
    """将 local 配置深度合并到 official 配置，local 优先级更高

    Args:
        official: 来自 providers.yaml 的配置字典
        local: 来自 providers.local.yaml 的配置字典（可为空字典）

    Returns:
        合并后的配置字典
    """
    if not local:
        return official

    result = dict(official)

    if "providers" in local:
        result["providers"] = _merge_providers(
            official.get("providers", {}),
            local.get("providers", {}),
        )

    if "litellm_prefixes" in local:
        merged_prefixes = dict(official.get("litellm_prefixes", {}))
        merged_prefixes.update(local["litellm_prefixes"])
        result["litellm_prefixes"] = merged_prefixes

    return result


class ConfigManager:
    """providers.local.yaml 的读写管理器

    所有写操作只修改 providers.local.yaml，不触碰官方 providers.yaml。
    """

    def __init__(self, local_path: Path | None = None):
        self._path: Path = local_path or _LOCAL_CONFIG_PATH

    @property
    def local_path(self) -> Path:
        return self._path

    def _load(self) -> dict:
        return _load_yaml(self._path)

    def _save(self, data: dict) -> None:
        _save_yaml(self._path, data)

    def set_api_key(self, provider_id: str, api_key: str) -> None:
        """设置指定 Provider 的 API Key，同时将 enabled 设为 true"""
        data = self._load()
        providers = data.setdefault("providers", {})
        providers.setdefault(provider_id, {})["api_key"] = api_key
        providers[provider_id]["enabled"] = True
        self._save(data)

    def set_model_price(
        self,
        provider_id: str,
        model_id: str,
        cost_input: float,
        cost_output: float,
    ) -> None:
        """更新模型价格（写入 local，覆盖官方价格）"""
        data = self._load()
        providers = data.setdefault("providers", {})
        provider = providers.setdefault(provider_id, {})
        models = provider.setdefault("models", [])

        for m in models:
            if m["id"] == model_id:
                m["cost_input_per_m"] = cost_input
                m["cost_output_per_m"] = cost_output
                self._save(data)
                return

        # local 中没有此模型，新增最小覆盖条目
        models.append({
            "id": model_id,
            "cost_input_per_m": cost_input,
            "cost_output_per_m": cost_output,
        })
        self._save(data)

    def add_model(
        self,
        provider_id: str,
        model_id: str,
        display_name: str,
        cost_input: float,
        cost_output: float,
        max_context_k: int = 128,
    ) -> None:
        """添加新模型到 local 配置（若 id 已存在则更新）"""
        data = self._load()
        providers = data.setdefault("providers", {})
        provider = providers.setdefault(provider_id, {})
        models = provider.setdefault("models", [])

        for m in models:
            if m["id"] == model_id:
                m.update({
                    "display_name": display_name,
                    "cost_input_per_m": cost_input,
                    "cost_output_per_m": cost_output,
                    "max_context_k": max_context_k,
                })
                self._save(data)
                return

        models.append({
            "id": model_id,
            "display_name": display_name,
            "cost_input_per_m": cost_input,
            "cost_output_per_m": cost_output,
            "max_context_k": max_context_k,
        })
        self._save(data)
