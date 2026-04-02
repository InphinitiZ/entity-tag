from entity_tag.llm.base import BaseLLM, LLMResponse, ToolCall, TOOLS
from entity_tag.llm.openai_client import OpenAIClient
from entity_tag.llm.anthropic_client import AnthropicClient


def create_llm(llm_config: dict) -> BaseLLM:
    provider = llm_config.get("provider", "openai")
    if provider == "openai":
        return OpenAIClient(
            api_key=llm_config["api_key"],
            endpoint=llm_config.get("endpoint", "https://api.openai.com/v1"),
            model=llm_config.get("model", "gpt-4o"),
        )
    elif provider == "anthropic":
        return AnthropicClient(
            api_key=llm_config["api_key"],
            endpoint=llm_config.get("endpoint", "https://api.anthropic.com"),
            model=llm_config.get("model", "claude-sonnet-4-20250514"),
        )
    else:
        raise ValueError(f"Unknown LLM provider: {provider}")
