import argparse
import json
import os
import sys

from entity_tag.config import load_config
from entity_tag.prompt import load_skill, build_system_prompt
from entity_tag.agent import Agent
from entity_tag.llm import create_llm

SKILL_BASE_DIR = "SKILL"
DEFAULT_CONFIG_PATH = "config.yaml"

CONFIG_TEMPLATE = """\
# ============================================================
# Entity Tag 配置文件
# ============================================================

# LLM 配置
llm:
  # 接口协议：openai 或 anthropic
  provider: openai

  # API Key（必填）
  api_key: ""

  # API 端点（可替换为任何 OpenAI 兼容接口，如公司内网代理、Azure 等）
  endpoint: https://api.openai.com/v1

  # 默认模型（可通过 --model 参数覆盖）
  model: gpt-4o

# Brave Search 配置（用于 ReAct 模式下的互联网搜索）
# 申请地址：https://brave.com/search/api/
brave:
  api_key: ""

# 智能体配置
agent:
  # ReAct 最大推理轮数（每轮可调用一次工具）
  max_rounds: 5
"""


def cmd_init():
    """Initialize a config.yaml in the current directory if it doesn't exist."""
    if os.path.isfile(DEFAULT_CONFIG_PATH):
        print(f"config.yaml already exists at: {os.path.abspath(DEFAULT_CONFIG_PATH)}")
        return
    with open(DEFAULT_CONFIG_PATH, "w") as f:
        f.write(CONFIG_TEMPLATE)
    print(f"Created config.yaml at: {os.path.abspath(DEFAULT_CONFIG_PATH)}")
    print("Please edit it to fill in your API keys.")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="entity-tag",
        description="Identify financial entities in text using LLMs.",
    )
    parser.add_argument("text", nargs="?", help="Text to analyze (omit to read from --file or stdin)")
    parser.add_argument("--file", "-f", help="Read input text from a file")
    parser.add_argument("--model", "-m", help="Override LLM model name")
    parser.add_argument(
        "--type", "-t", action="append", default=[],
        help="Entity type, optionally with skill: '股票:stock_expert' or 'industry' (repeatable, or comma-separated)",
    )
    parser.add_argument("--config", "-c", help="Path to config.yaml")
    parser.add_argument("--verbose", "-v", action="store_true", help="Print full LLM interaction for each round")
    return parser.parse_args(argv)


def parse_types(type_args: list[str]) -> list[dict]:
    """Parse --type arguments into a list of {type, skill_name, skill_dir}.

    Formats:
      --type stock                       → type "stock", no skill
      --type 股票:stock_expert           → type "股票", skill "SKILL/stock_expert"
      --type 股票:stock_expert,行业      → two entries
    """
    entries = []
    for arg in type_args:
        for part in arg.split(","):
            part = part.strip()
            if not part:
                continue
            if ":" in part:
                type_name, skill_name = part.split(":", 1)
                skill_dir = os.path.join(SKILL_BASE_DIR, skill_name.strip())
                entries.append({"type": type_name.strip(), "skill_name": skill_name.strip(), "skill_dir": skill_dir})
            else:
                entries.append({"type": part, "skill_name": None, "skill_dir": None})
    return entries


def get_input_text(args: argparse.Namespace) -> str:
    if args.text:
        return args.text
    if args.file:
        with open(args.file) as f:
            return f.read().strip()
    if not sys.stdin.isatty():
        return sys.stdin.read().strip()
    print("Error: no input text provided. Pass text as argument, --file, or pipe via stdin.", file=sys.stderr)
    sys.exit(1)


def main(argv: list[str] | None = None):
    args = parse_args(argv)

    # Handle "init" command
    if args.text == "init":
        cmd_init()
        return

    cfg = load_config(args.config)

    if args.model:
        cfg["llm"]["model"] = args.model

    type_entries = parse_types(args.type) if args.type else [{"type": "stock", "skill_name": None, "skill_dir": None}]

    # Load skills for types that have them
    skills = []
    skill_dirs = []
    for entry in type_entries:
        if entry["skill_dir"]:
            skill = load_skill(entry["skill_dir"], entry["type"])
            skills.append(skill)
            skill_dirs.append(entry["skill_dir"])

    entity_types = [e["type"] for e in type_entries]
    system_prompt = build_system_prompt(entity_types, skills)
    input_text = get_input_text(args)

    llm = create_llm(cfg["llm"])
    agent = Agent(
        llm=llm,
        system_prompt=system_prompt,
        skill_dirs=skill_dirs,
        brave_api_key=cfg["brave"].get("api_key", ""),
        max_rounds=cfg["agent"].get("max_rounds", 3),
        verbose=args.verbose,
    )
    result = agent.run(input_text)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
