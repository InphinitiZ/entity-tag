# Entity Tag - 金融实体识别 CLI 工具

## 项目概述

一个 Python 命令行工具，输入一段文本，使用大模型判断文本涉及哪些金融实体（个股、行业等）。核心是一个 ReAct 智能体，通过通识 + 可选 Skill 进行实体识别，不确定时可调用 Brave Search 搜索辅助判断。

## 架构

```
entity_tag/              # 源码
├── cli.py               # 入口，argparse 参数解析
├── config.py            # 加载 config.yaml
├── prompt.py            # 读 SKILL.md + 组装 system prompt
├── agent.py             # ReAct 循环 + 工具分发 + JSON 解析
├── llm/
│   ├── base.py          # 统一接口 (BaseLLM, LLMResponse, ToolCall, TOOLS)
│   ├── openai_client.py # OpenAI 兼容协议 (requests 直调, 支持任意兼容 endpoint)
│   └── anthropic_client.py  # Anthropic 协议
└── tools/
    ├── read_file.py     # 读取 skill 目录下辅助文件（有路径安全约束）
    └── brave_search.py  # Brave Search API

SKILL/                   # Skill 目录，每个 skill 一个子目录
└── stock_expert/
    ├── SKILL.md         # skill 说明（如何识别个股）
    └── stock_list.csv   # 辅助数据（agent 通过 read_file 工具按需读取）

config.yaml              # 配置文件（API key, endpoint, 模型, brave key 等）
```

## CLI 用法

```bash
# 初始化配置文件（首次使用时运行，在当前目录生成 config.yaml）
python -m entity_tag.cli init

# 基本用法
python -m entity_tag.cli "贵州茅台营收突破1500亿" --type 个股

# type 和 skill 绑定：冒号前是类型名，冒号后是 SKILL/ 下的目录名
python -m entity_tag.cli "贵州茅台营收突破1500亿" --type 个股:stock_expert,行业

# 多个 --type
python -m entity_tag.cli "..." --type 个股:stock_expert --type 行业

# 从文件读入 / stdin
python -m entity_tag.cli --file input.txt --type 个股
echo "光伏行业迎来拐点" | python -m entity_tag.cli --type 行业

# 指定模型 / 配置文件
python -m entity_tag.cli "..." --model gpt-4o --config config.yaml

# verbose 模式：stderr 输出每轮完整的 LLM 交互（输入 messages + 输出）
python -m entity_tag.cli "..." --type 个股 -v
```

## config.yaml

config.yaml 在 .gitignore 中，不会提交到仓库。首次使用时通过 `entity-tag init` 生成，模板带有详细注释。运行时默认从当前目录加载 config.yaml，也可通过 `--config` 指定路径。

```yaml
llm:
  provider: openai          # openai | anthropic
  api_key: ""
  endpoint: https://api.openai.com/v1
  model: gpt-4o

brave:
  api_key: ""

agent:
  max_rounds: 5
```

## 关键设计决策

1. **--type 参数将实体类型和 skill 绑定**：`--type 个股:stock_expert` 表示识别"个股"类型时使用 `SKILL/stock_expert/` 下的 skill；不带冒号表示纯通识识别
2. **SKILL 目录下的辅助文件不预加载**：agent 通过 read_file 工具按需读取，SKILL.md 里会说明哪些文件可用及用途
3. **LLM 直接用 requests 调 API**，不依赖官方 SDK，方便切换 endpoint（公司代理、Azure 等）
4. **prompt 约束模型只输出 JSON**，不对话不反问；工具说明鼓励"宁可多搜一次也不要猜测"
5. **_parse_output 有鲁棒的 JSON 提取**：扫描所有 `{` 位置逐个尝试解析，应对模型输出混杂 markdown 的情况

## Build & Run

```bash
pip install pyyaml requests
python -m entity_tag.cli "测试文本" --type 个股
```

或安装为命令：
```bash
pip install -e .
entity-tag "测试文本" --type 个股
```

## 待完成 / 后续迭代

- [ ] SKILL 辅助文件支持更多工具类型（命令行执行器、Python 执行器、WebFetch 等）
- [ ] 更多 skill 示例（行业识别、基金识别等）
- [ ] 测试用例
- [ ] 支持批量输入
