import json
import sys

from entity_tag.llm.base import BaseLLM, LLMResponse, TOOLS
from entity_tag.tools.read_file import read_file
from entity_tag.tools.brave_search import brave_search

SEPARATOR = "=" * 60


class Agent:
    def __init__(
        self,
        llm: BaseLLM,
        system_prompt: str,
        skill_dirs: list[str],
        brave_api_key: str = "",
        max_rounds: int = 3,
        verbose: bool = False,
    ):
        self.llm = llm
        self.system_prompt = system_prompt
        self.skill_dirs = skill_dirs
        self.brave_api_key = brave_api_key
        self.max_rounds = max_rounds
        self.verbose = verbose

    def _log(self, *args, **kwargs):
        print(*args, **kwargs, file=sys.stderr)

    def _log_messages(self, label: str, messages: list[dict]):
        if not self.verbose:
            return
        self._log(f"\n{SEPARATOR}")
        self._log(f"  {label}")
        self._log(SEPARATOR)
        for msg in messages:
            role = msg.get("role", "?")
            content = msg.get("content")
            self._log(f"\n--- [{role}] ---")
            if isinstance(content, str):
                self._log(content)
            elif isinstance(content, list):
                # Anthropic-style structured content
                for block in content:
                    if isinstance(block, dict):
                        block_type = block.get("type", "")
                        if block_type == "text":
                            self._log(block.get("text", ""))
                        elif block_type == "tool_use":
                            self._log(f"[tool_use] {block.get('name')}({json.dumps(block.get('input', {}), ensure_ascii=False)})")
                        elif block_type == "tool_result":
                            self._log(f"[tool_result] tool_use_id={block.get('tool_use_id')}")
                            self._log(block.get("content", ""))
                        else:
                            self._log(json.dumps(block, ensure_ascii=False, indent=2))
                    else:
                        self._log(str(block))
            elif content is None:
                # May have tool_calls (OpenAI format)
                tool_calls = msg.get("tool_calls")
                if tool_calls:
                    for tc in tool_calls:
                        func = tc.get("function", {})
                        self._log(f"[tool_call] {func.get('name')}({func.get('arguments', '{}')})")
                # May be a tool result message (OpenAI format)
                if "tool_call_id" in msg:
                    self._log(f"[tool_result] tool_call_id={msg['tool_call_id']}")
            # OpenAI tool result with content
            if "tool_call_id" in msg and content:
                pass  # already printed above
            # OpenAI assistant with tool_calls + content
            if role == "assistant" and msg.get("tool_calls") and content:
                pass  # content already printed
        self._log("")

    def _log_response(self, label: str, response: LLMResponse):
        if not self.verbose:
            return
        self._log(f"\n{SEPARATOR}")
        self._log(f"  {label}")
        self._log(SEPARATOR)
        if response.content:
            self._log(f"\n--- [assistant content] ---")
            self._log(response.content)
        if response.tool_calls:
            self._log(f"\n--- [assistant tool_calls] ---")
            for tc in response.tool_calls:
                self._log(f"  {tc.name}({json.dumps(tc.arguments, ensure_ascii=False)})")
        self._log("")

    def _execute_tool(self, name: str, arguments: dict) -> str:
        if name == "read_file":
            return read_file(arguments["path"], self.skill_dirs)
        elif name == "brave_search":
            return brave_search(arguments["query"], self.brave_api_key)
        else:
            return f"Error: unknown tool '{name}'"

    def _build_tool_result_messages(self, response: LLMResponse, results: list[str]) -> list[dict]:
        """Build tool result messages in the correct format for the LLM provider."""
        messages = []
        if hasattr(self.llm, "format_assistant_tool_calls"):
            messages.append(self.llm.format_assistant_tool_calls(response))
            for tc, result in zip(response.tool_calls, results):
                messages.append(self.llm.format_tool_result(tc.id, result))
        elif hasattr(self.llm, "format_messages_with_tool_results"):
            messages.extend(self.llm.format_messages_with_tool_results(response, results))
        return messages

    def run(self, input_text: str) -> dict:
        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": input_text},
        ]

        for round_idx in range(self.max_rounds):
            self._log(f"[Agent] Round {round_idx + 1}/{self.max_rounds}...")
            self._log_messages(f"INPUT → Round {round_idx + 1}", messages)

            response = self.llm.chat(messages, tools=TOOLS)
            self._log_response(f"OUTPUT ← Round {round_idx + 1}", response)

            if not response.tool_calls:
                return self._parse_output(response.content or "")

            # Execute each tool call
            self._log(f"[Agent] Tool calls: {[tc.name for tc in response.tool_calls]}")
            results = []
            for tc in response.tool_calls:
                self._log(f"[Agent]   {tc.name}({json.dumps(tc.arguments, ensure_ascii=False)})")
                result = self._execute_tool(tc.name, tc.arguments)
                if self.verbose:
                    self._log(f"[Agent]   → result ({len(result)} chars):")
                    self._log(result[:500] + ("..." if len(result) > 500 else ""))
                results.append(result)

            # Append tool interactions to message history
            messages.extend(self._build_tool_result_messages(response, results))

        # Max rounds exhausted — force a final answer
        messages.append({"role": "user", "content": "请根据目前已有的信息直接给出最终结果，以 JSON 格式输出。"})
        self._log(f"[Agent] Max rounds exhausted, forcing final answer...")
        self._log_messages(f"INPUT → Final", messages)

        response = self.llm.chat(messages)
        self._log_response(f"OUTPUT ← Final", response)

        return self._parse_output(response.content or "")

    def _parse_output(self, text: str) -> dict:
        """Extract JSON from LLM output text."""
        # Try markdown code fence first
        if "```json" in text:
            start = text.index("```json") + len("```json")
            end = text.index("```", start)
            text = text[start:end].strip()
        elif "```" in text:
            start = text.index("```") + len("```")
            end = text.index("```", start)
            text = text[start:end].strip()

        # Scan for every '{' and try to parse a JSON object from it
        for i, ch in enumerate(text):
            if ch != "{":
                continue
            # Try parsing from this position to end of string
            try:
                obj = json.loads(text[i:])
                if isinstance(obj, dict):
                    return obj
            except json.JSONDecodeError:
                pass
            # Try finding the matching '}' by brace depth
            depth = 0
            for j in range(i, len(text)):
                if text[j] == "{":
                    depth += 1
                elif text[j] == "}":
                    depth -= 1
                    if depth == 0:
                        try:
                            obj = json.loads(text[i:j+1])
                            if isinstance(obj, dict):
                                return obj
                        except json.JSONDecodeError:
                            pass
                        break

        return {"entities": [], "error": "Failed to parse LLM output", "raw": text}
