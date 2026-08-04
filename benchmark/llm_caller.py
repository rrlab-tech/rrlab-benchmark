"""RRLab Benchmark V2 — LLM 调用封装

提供配置加载和模型调用功能：
- load_providers_config(): 加载 providers.yaml
- load_benchmark_config(): 加载 benchmark.yaml
- load_config(): 合并加载两个配置
- get_enabled_models(): 获取已启用且有 API Key 的模型列表
- call_model(): 异步调用指定模型
"""

import json
import time
from pathlib import Path
from types import SimpleNamespace

import httpx
import litellm
import yaml

# 关闭 LiteLLM 内部的 verbose 输出（retry 日志、错误堆栈等）
litellm.suppress_debug_info = True
litellm.set_verbose = False


def load_providers_config(config_path: str = "config/providers.yaml") -> dict:
    """加载 providers.yaml 配置

    按以下顺序查找配置文件：
    1. 直接使用传入的路径
    2. 在项目根目录（benchmark 包的上一级）下查找

    Args:
        config_path: 配置文件路径，默认 "config/providers.yaml"

    Returns:
        解析后的配置字典

    Raises:
        FileNotFoundError: 配置文件不存在
    """
    path = Path(config_path)
    if not path.exists():
        # 尝试在项目根目录下找
        alt_path = Path(__file__).resolve().parent.parent / config_path
        if alt_path.exists():
            path = alt_path
        else:
            raise FileNotFoundError(f"配置文件不存在: {config_path}")

    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_benchmark_config(config_path: str = "config/benchmark.yaml") -> dict:
    """加载 benchmark.yaml 配置

    查找逻辑与 load_providers_config 相同。

    Args:
        config_path: 配置文件路径，默认 "config/benchmark.yaml"

    Returns:
        解析后的配置字典

    Raises:
        FileNotFoundError: 配置文件不存在
    """
    path = Path(config_path)
    if not path.exists():
        alt_path = Path(__file__).resolve().parent.parent / config_path
        if alt_path.exists():
            path = alt_path
        else:
            raise FileNotFoundError(f"配置文件不存在: {config_path}")

    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_config(
    providers_path: str = "config/providers.yaml",
    local_path: str = "config/providers.local.yaml",
) -> dict:
    """加载合并配置（providers + local 覆盖 + benchmark）

    加载顺序：
    1. 加载 providers.yaml（官方配置）
    2. 加载 providers.local.yaml（本地覆盖，不入 git）—— 不存在时跳过
    3. 将本地配置深度合并到官方配置（本地优先级更高）
    4. 加载 benchmark.yaml 并合并

    Args:
        providers_path: 官方 providers 配置文件路径
        local_path: 本地覆盖配置文件路径（默认 config/providers.local.yaml）

    Returns:
        合并后的配置字典，包含 providers、litellm_prefixes、benchmark、dimensions 等
    """
    from benchmark.config_manager import merge_provider_configs, _load_yaml, _resolve_path

    providers_config = load_providers_config(providers_path)

    # 尝试加载本地覆盖配置（文件不存在时静默跳过）
    local_p = _resolve_path(local_path)
    if local_p.exists():
        local_config = _load_yaml(local_p)
        if local_config:
            providers_config = merge_provider_configs(providers_config, local_config)

    benchmark_config = load_benchmark_config()
    config = {**providers_config, **benchmark_config}
    return config


def get_enabled_models(config: dict) -> list[str]:
    """获取所有已启用且有 API Key 的模型列表

    遍历 config["providers"]，筛选条件：
    1. provider 的 enabled 为 True
    2. provider 的 api_key 非空
    3. 返回该 provider 下所有 models 的 id

    Args:
        config: 合并后的配置字典（来自 load_config()）

    Returns:
        模型 ID 列表，格式: ["deepseek/deepseek-chat", "qwen/qwen-plus", ...]
    """
    providers = config.get("providers", {})
    enabled = []

    for provider_id, provider_config in providers.items():
        if provider_id in ("litellm_prefixes",):  # 跳过非 provider 字段
            continue
        if not isinstance(provider_config, dict):
            continue
        if not provider_config.get("enabled", False):
            continue
        if not provider_config.get("api_key"):
            continue

        for model_def in provider_config.get("models", []):
            model_id = f"{provider_id}/{model_def['id']}"
            enabled.append(model_id)

    return enabled


async def _call_openrouter(
    base_url: str,
    api_key: str,
    model_name: str,
    messages: list[dict],
    temperature: float,
    timeout: int,
    tools: list[dict] | None = None,
) -> SimpleNamespace:
    """通过 httpx 直接调用 OpenRouter API，绕过 litellm 的 aiohttp 传输层。

    litellm 使用 aiohttp 作为异步 HTTP 传输，在部分网络环境下与 OpenRouter 的
    Cloudflare 防护存在兼容性问题，导致间歇性 403。直接用 httpx 可稳定通过。
    """
    url = f"{base_url}/chat/completions"
    headers = {
        "HTTP-Referer": "https://github.com/RRLab-Benchmark",
        "X-Title": "RRLab-Benchmark",
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    body = {
        "model": model_name,
        "messages": messages,
        "temperature": temperature,
    }
    if tools:
        body["tools"] = tools
        body["tool_choice"] = "auto"

    async with httpx.AsyncClient(timeout=httpx.Timeout(timeout)) as client:
        resp = await client.post(url, headers=headers, json=body)

    if resp.status_code != 200:
        raise RuntimeError(
            f"OpenRouter API 返回 {resp.status_code}: {resp.text[:500]}"
        )

    data = resp.json()

    if "error" in data:
        raise RuntimeError(
            f"OpenRouter API 错误: {data['error'].get('message', str(data['error']))}"
        )

    choice = data["choices"][0]
    usage = data.get("usage", {})

    message = SimpleNamespace(
        content=choice["message"].get("content") or "",
        tool_calls=None,
    )

    if choice["message"].get("tool_calls"):
        raw_calls = choice["message"]["tool_calls"]
        message.tool_calls = [
            SimpleNamespace(
                id=tc["id"],
                type=tc["type"],
                function=SimpleNamespace(
                    name=tc["function"]["name"],
                    arguments=tc["function"]["arguments"],
                ),
            )
            for tc in raw_calls
        ]

    usage_obj = SimpleNamespace(
        prompt_tokens=usage.get("prompt_tokens", 0),
        completion_tokens=usage.get("completion_tokens", 0),
    )

    return SimpleNamespace(
        choices=[SimpleNamespace(message=message)],
        usage=usage_obj,
    )


async def call_model(
    model_id: str,
    config: dict,
    prompt: str,
    system_prompt: str = "",
    tools: list[dict] | None = None,
) -> tuple[str, list | None, int, int, int]:
    """调用指定模型，返回 (response_text, tool_calls, latency_ms, input_tokens, output_tokens)

    通过 LiteLLM 统一调用不同 Provider 的模型。

    Args:
        model_id: 模型标识，格式 "provider_id/model_name"，如 "deepseek/deepseek-chat"
        config: 合并后的配置字典（来自 load_config()）
        prompt: 用户消息内容
        system_prompt: 可选的系统提示
        tools: 可选的工具定义列表

    Returns:
        五元组 (response_text, tool_calls, latency_ms, input_tokens, output_tokens)
        - response_text: 模型返回的文本内容
        - tool_calls: 模型返回的工具调用列表（可能为 None）
        - latency_ms: 调用耗时（毫秒）
        - input_tokens: 本次调用消耗的输入 token 数
        - output_tokens: 本次调用消耗的输出 token 数

    Raises:
        RuntimeError: LLM 调用失败时抛出，包含模型 ID 和原始错误信息
    """
    provider_id, model_name = model_id.split("/", 1)
    providers = config.get("providers", {})
    provider_config = providers.get(provider_id, {})

    api_key = provider_config.get("api_key", "")
    base_url = provider_config.get("base_url", "")

    # 获取 litellm 路由前缀
    prefixes = config.get("litellm_prefixes", {})
    prefix = prefixes.get(provider_id, "openai")
    litellm_model = f"{prefix}/{model_name}"

    # 检查模型是否有固定温度（如 Kimi 要求 fixed_temperature: 1.0）
    temperature = config.get("benchmark", {}).get("temperature", 0.0)
    for model_def in provider_config.get("models", []):
        if model_def.get("id") == model_name:
            if "fixed_temperature" in model_def:
                temperature = model_def["fixed_temperature"]
            break

    # 构建消息列表
    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})

    # 构建 LiteLLM 调用参数
    kwargs = {
        "model": litellm_model,
        "messages": messages,
        "api_key": api_key,
        "base_url": base_url,
        "temperature": temperature,
        "timeout": config.get("benchmark", {}).get("timeout_seconds", 120),
    }
    if tools:
        kwargs["tools"] = tools
        kwargs["tool_choice"] = "auto"

    # OpenRouter 使用 httpx 直接调用，绕过 litellm（litellm 的 aiohttp 传输层
    # 与此机房的 Cloudflare 存在兼容性问题，导致间歇性 403）
    use_openrouter_direct = provider_id.startswith("openrouter_")

    # 执行异步调用并计时
    start = time.monotonic()
    try:
        if use_openrouter_direct:
            response = await _call_openrouter(
                base_url=base_url,
                api_key=api_key,
                model_name=model_name,
                messages=messages,
                temperature=temperature,
                timeout=kwargs["timeout"],
                tools=tools,
            )
        else:
            response = await litellm.acompletion(**kwargs)
    except Exception as e:
        elapsed = int((time.monotonic() - start) * 1000)
        error_str = str(e)
        # 百川 M3-Plus 等医学模型对非医学问题返回 refuse_answer，LiteLLM 不认识此值
        if "refuse_answer" in error_str:
            return "[模型拒绝回答]", None, elapsed, 0, 0
        # 脱敏：避免 API Key 出现在异常信息中
        if api_key and api_key in error_str:
            error_str = error_str.replace(api_key, "***")
        raise RuntimeError(f"LLM 调用失败 ({model_id}): {error_str}") from e

    elapsed = int((time.monotonic() - start) * 1000)
    choice = response.choices[0]
    text = choice.message.content or ""
    tool_calls_raw = getattr(choice.message, "tool_calls", None)

    # 提取 token 用量（LiteLLM 统一返回 usage 字段）
    usage = getattr(response, "usage", None)
    input_tokens = getattr(usage, "prompt_tokens", 0) or 0
    output_tokens = getattr(usage, "completion_tokens", 0) or 0

    return text, tool_calls_raw, elapsed, input_tokens, output_tokens
