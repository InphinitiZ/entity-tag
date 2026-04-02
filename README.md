# Entity Tag

[中文文档](README_CN.md)

A Python CLI tool that identifies financial entities (stocks, industries, etc.) in text using LLMs.

It runs a ReAct agent that combines general knowledge with optional Skills to recognize entities, and can search the web via Brave Search when uncertain.

## Quick Start

```bash
# Install
pip install pyyaml requests
# or
pip install -e .

# Initialize config (creates config.yaml with comments)
entity-tag init
# Edit config.yaml to fill in your API keys

# Run
entity-tag "贵州茅台2024年营收突破1500亿" --type 个股
```

## Usage

```bash
# Specify entity type
entity-tag "光伏行业迎来拐点" --type 行业

# Use a skill for better recognition (skill dir under SKILL/)
entity-tag "贵州茅台营收突破1500亿" --type 个股:stock_expert

# Multiple types, comma-separated or multiple --type flags
entity-tag "贵州茅台带动白酒板块大涨" --type 个股:stock_expert,行业
entity-tag "..." --type 个股:stock_expert --type 行业

# Read from file or stdin
entity-tag --file input.txt --type 个股
echo "宁德时代发布固态电池" | entity-tag --type 个股

# Override model
entity-tag "..." --type 个股 --model gpt-4o

# Verbose mode (print full LLM interaction to stderr)
entity-tag "..." --type 个股 -v
```

## Output

```json
{
  "entities": [
    {
      "name": "贵州茅台",
      "type": "个股",
      "code": "600519.SH",
      "reason": "文本直接提到'贵州茅台'，为A股上市公司"
    }
  ]
}
```

- `code` field is optional, only present when the skill or model can determine it
- Output goes to stdout, logs go to stderr (safe to pipe)

## Config

Run `entity-tag init` to generate a `config.yaml` in the current directory:

```yaml
llm:
  provider: openai          # openai | anthropic
  api_key: ""               # required
  endpoint: https://api.openai.com/v1  # any OpenAI-compatible endpoint
  model: gpt-4o

brave:
  api_key: ""               # https://brave.com/search/api/

agent:
  max_rounds: 5             # max ReAct reasoning rounds
```

Supports any OpenAI-compatible API (Azure, local proxies, etc.) by changing the `endpoint`.

## Skills

Skills are domain-specific instructions that help the LLM recognize certain entity types. Each skill is a directory under `SKILL/`:

```
SKILL/
└── stock_expert/
    ├── SKILL.md          # Instructions for the LLM
    └── stock_list.csv    # Auxiliary data (loaded on demand via read_file tool)
```

- `SKILL.md` describes the recognition rules, data format, and what auxiliary files are available
- Auxiliary files are not pre-loaded; the agent reads them on demand using the `read_file` tool
- Bind a skill to a type with `--type <type>:<skill_dir_name>`

## Architecture

```
CLI (argparse)
 → Config (config.yaml)
 → Prompt (system prompt + skills)
 → Agent (ReAct loop)
    ├── LLM (OpenAI / Anthropic protocol via requests)
    └── Tools
        ├── read_file    — read skill auxiliary files
        └── brave_search — web search for uncertain entities
 → JSON output
```

## License

MIT
