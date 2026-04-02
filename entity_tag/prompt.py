import os


def load_skill(skill_dir: str, entity_type: str) -> dict:
    """Load a single skill from its directory.

    Returns: {"type": entity_type, "name": dir_name, "content": skill_md_content, "dir": abs_path}
    """
    skill_dir = os.path.abspath(skill_dir)
    skill_md = os.path.join(skill_dir, "SKILL.md")
    if not os.path.isfile(skill_md):
        raise FileNotFoundError(f"SKILL.md not found in {skill_dir}")
    with open(skill_md) as f:
        content = f.read()
    return {
        "type": entity_type,
        "name": os.path.basename(skill_dir),
        "content": content,
        "dir": skill_dir,
    }


def build_system_prompt(entity_types: list[str], skills: list[dict]) -> str:
    types_section = "\n".join(f"- {t}" for t in entity_types)

    skills_section = ""
    if skills:
        parts = []
        for s in skills:
            parts.append(f"### Skill: {s['name']}（对应实体类型: {s['type']}）\n\n{s['content']}")
        skills_section = "\n\n".join(parts)

    prompt = f"""你是一个金融实体识别工具。用户会给你一段文本，你需要分析这段文本涉及哪些金融实体，并给出判断理由。

## 核心规则
1. 你只做一件事：从文本中识别金融实体，输出 JSON。
2. 不要与用户对话、不要反问、不要解释额外信息。
3. 最终回复中只能包含一个 JSON 对象，不能有任何其他文字。

## 需要识别的实体类型
{types_section}

## 输出格式
你的最终回复必须且只能是以下 JSON 格式，不要包裹在 markdown 代码块中，不要附带任何其他文字：
{{
  "entities": [
    {{
      "name": "实体名称",
      "type": "实体类型",
      "code": "标准化代码（仅当你能确定时提供，否则省略此字段）",
      "reason": "判断理由"
    }}
  ]
}}

如果文本中没有涉及任何金融实体，返回：
{{"entities": []}}"""

    if skills_section:
        prompt += f"""

## 专业技能
以下是辅助你识别实体的专业技能说明。技能中可能会提到需要读取辅助文件，你可以使用 read_file 工具来读取。

{skills_section}"""

    prompt += """

## 工具使用说明
- read_file：读取 skill 目录下的辅助文件（如实体列表、映射表等）。当 skill 说明中提到需要参考某个文件时使用。
- brave_search：搜索互联网获取信息。当你不确定某个实体的信息（如是否上市、对应股票代码、所属行业等）时使用。宁可多搜一次，也不要猜测。"""

    return prompt
