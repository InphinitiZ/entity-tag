from dataclasses import dataclass, field
from abc import ABC, abstractmethod


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict


@dataclass
class LLMResponse:
    content: str | None = None
    tool_calls: list[ToolCall] = field(default_factory=list)


# Tool definitions in a provider-agnostic format.
# Each provider client converts these to its own wire format.
TOOLS = [
    {
        "name": "read_file",
        "description": "读取指定路径的文件内容。用于读取 skill 目录下的辅助文件（如实体列表、映射表等）。",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "文件路径，相对于 skill 目录或绝对路径",
                }
            },
            "required": ["path"],
        },
    },
    {
        "name": "brave_search",
        "description": "使用 Brave Search 搜索互联网，获取关于金融实体的信息。当你对某个实体非常不确定时使用。",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "搜索关键词",
                }
            },
            "required": ["query"],
        },
    },
]


class BaseLLM(ABC):
    @abstractmethod
    def chat(self, messages: list[dict], tools: list[dict] | None = None) -> LLMResponse:
        """Send messages to the LLM and return a response."""
        ...
