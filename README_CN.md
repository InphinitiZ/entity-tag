# Entity Tag

一个 Python 命令行工具，输入一段文本，使用大模型识别其中涉及的金融实体（个股、行业等）。

核心是一个 ReAct 智能体，通过通识 + 可选 Skill 进行实体识别，不确定时可调用 Brave Search 搜索辅助判断。

## 快速开始

```bash
# 安装依赖
pip install pyyaml requests
# 或
pip install -e .

# 初始化配置文件（在当前目录生成 config.yaml，带详细注释）
entity-tag init
# 编辑 config.yaml，填入 API key

# 运行
entity-tag "贵州茅台2024年营收突破1500亿" --type 个股
```

## 用法

```bash
# 指定实体类型
entity-tag "光伏行业迎来拐点" --type 行业

# 使用 skill 提升识别效果（skill 目录在 SKILL/ 下）
entity-tag "贵州茅台营收突破1500亿" --type 个股:stock_expert

# 多个类型，逗号分隔或多次 --type
entity-tag "贵州茅台带动白酒板块大涨" --type 个股:stock_expert,行业
entity-tag "..." --type 个股:stock_expert --type 行业

# 从文件或 stdin 读入
entity-tag --file input.txt --type 个股
echo "宁德时代发布固态电池" | entity-tag --type 个股

# 指定模型
entity-tag "..." --type 个股 --model gpt-4o

# verbose 模式（在 stderr 输出每轮完整的 LLM 交互）
entity-tag "..." --type 个股 -v
```

## 输出格式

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

- `code` 字段可选，仅当 skill 或模型能确定时才会提供
- JSON 结果输出到 stdout，日志输出到 stderr，可以放心 pipe

## 配置

运行 `entity-tag init` 在当前目录生成 `config.yaml`：

```yaml
llm:
  provider: openai          # openai | anthropic
  api_key: ""               # 必填
  endpoint: https://api.openai.com/v1  # 可替换为任何 OpenAI 兼容接口
  model: gpt-4o

brave:
  api_key: ""               # https://brave.com/search/api/

agent:
  max_rounds: 5             # ReAct 最大推理轮数
```

支持任何 OpenAI 兼容接口（Azure、公司内网代理等），修改 `endpoint` 即可。

## Skill 机制

Skill 是帮助大模型识别特定类型实体的领域知识。每个 skill 是 `SKILL/` 下的一个目录：

```
SKILL/
└── stock_expert/
    ├── SKILL.md          # 识别规则说明
    └── stock_list.csv    # 辅助数据（agent 通过 read_file 工具按需读取）
```

- `SKILL.md` 描述识别规则、数据格式、以及有哪些辅助文件可用
- 辅助文件不会预加载，agent 运行时通过 `read_file` 工具按需读取
- 通过 `--type <类型>:<skill目录名>` 将 skill 绑定到实体类型

## 架构

```
CLI (argparse)
 → Config (config.yaml)
 → Prompt (system prompt + skills)
 → Agent (ReAct 循环)
    ├── LLM (OpenAI / Anthropic 协议，requests 直调)
    └── Tools
        ├── read_file    — 读取 skill 辅助文件
        └── brave_search — 搜索互联网辅助判断
 → JSON 输出
```

## License

MIT
