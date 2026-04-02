import json
import requests

from entity_tag.llm.base import BaseLLM, LLMResponse, ToolCall


class AnthropicClient(BaseLLM):
    def __init__(self, api_key: str, endpoint: str, model: str):
        self.api_key = api_key
        self.endpoint = endpoint.rstrip("/")
        self.model = model

    def _convert_tools(self, tools: list[dict]) -> list[dict]:
        """Convert generic tool defs to Anthropic tool_use format."""
        return [
            {
                "name": t["name"],
                "description": t["description"],
                "input_schema": t["parameters"],
            }
            for t in tools
        ]

    def _extract_system(self, messages: list[dict]) -> tuple[str, list[dict]]:
        """Extract system message from messages list (Anthropic uses a separate field)."""
        system = ""
        filtered = []
        for msg in messages:
            if msg["role"] == "system":
                system = msg["content"]
            else:
                filtered.append(msg)
        return system, filtered

    def chat(self, messages: list[dict], tools: list[dict] | None = None) -> LLMResponse:
        url = f"{self.endpoint}/v1/messages"
        headers = {
            "Content-Type": "application/json",
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
        }

        system, filtered_messages = self._extract_system(messages)

        body: dict = {
            "model": self.model,
            "max_tokens": 4096,
            "messages": filtered_messages,
        }
        if system:
            body["system"] = system
        if tools:
            body["tools"] = self._convert_tools(tools)

        resp = requests.post(url, headers=headers, json=body, timeout=120)
        resp.raise_for_status()
        data = resp.json()

        content = None
        tool_calls = []

        for block in data.get("content", []):
            if block["type"] == "text":
                content = (content or "") + block["text"]
            elif block["type"] == "tool_use":
                tool_calls.append(ToolCall(
                    id=block["id"],
                    name=block["name"],
                    arguments=block.get("input", {}),
                ))

        return LLMResponse(content=content, tool_calls=tool_calls)

    def format_messages_with_tool_results(self, response: LLMResponse, results: list[str]) -> list[dict]:
        """Format assistant + tool result messages for Anthropic protocol."""
        # Build assistant content blocks
        assistant_content = []
        if response.content:
            assistant_content.append({"type": "text", "text": response.content})
        for tc in response.tool_calls:
            assistant_content.append({
                "type": "tool_use",
                "id": tc.id,
                "name": tc.name,
                "input": tc.arguments,
            })

        # Build user message with tool_result blocks
        tool_result_content = []
        for tc, result in zip(response.tool_calls, results):
            tool_result_content.append({
                "type": "tool_result",
                "tool_use_id": tc.id,
                "content": result,
            })

        return [
            {"role": "assistant", "content": assistant_content},
            {"role": "user", "content": tool_result_content},
        ]
