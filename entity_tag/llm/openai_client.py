import json
import requests

from entity_tag.llm.base import BaseLLM, LLMResponse, ToolCall


class OpenAIClient(BaseLLM):
    def __init__(self, api_key: str, endpoint: str, model: str):
        self.api_key = api_key
        self.endpoint = endpoint.rstrip("/")
        self.model = model

    def _convert_tools(self, tools: list[dict]) -> list[dict]:
        """Convert generic tool defs to OpenAI function calling format."""
        return [
            {
                "type": "function",
                "function": {
                    "name": t["name"],
                    "description": t["description"],
                    "parameters": t["parameters"],
                },
            }
            for t in tools
        ]

    def chat(self, messages: list[dict], tools: list[dict] | None = None) -> LLMResponse:
        url = f"{self.endpoint}/chat/completions"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }
        body: dict = {
            "model": self.model,
            "messages": messages,
        }
        if tools:
            body["tools"] = self._convert_tools(tools)

        resp = requests.post(url, headers=headers, json=body, timeout=120)
        resp.raise_for_status()
        data = resp.json()

        choice = data["choices"][0]["message"]
        content = choice.get("content")
        tool_calls = []

        for tc in choice.get("tool_calls") or []:
            func = tc["function"]
            args = func.get("arguments", "{}")
            if isinstance(args, str):
                args = json.loads(args)
            tool_calls.append(ToolCall(
                id=tc["id"],
                name=func["name"],
                arguments=args,
            ))

        return LLMResponse(content=content, tool_calls=tool_calls)

    def format_tool_result(self, tool_call_id: str, result: str) -> dict:
        """Format a tool result message for OpenAI protocol."""
        return {
            "role": "tool",
            "tool_call_id": tool_call_id,
            "content": result,
        }

    def format_assistant_tool_calls(self, response: LLMResponse) -> dict:
        """Format an assistant message that contains tool calls (OpenAI protocol)."""
        msg: dict = {"role": "assistant"}
        if response.content:
            msg["content"] = response.content
        if response.tool_calls:
            msg["tool_calls"] = [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {
                        "name": tc.name,
                        "arguments": json.dumps(tc.arguments, ensure_ascii=False),
                    },
                }
                for tc in response.tool_calls
            ]
        return msg
