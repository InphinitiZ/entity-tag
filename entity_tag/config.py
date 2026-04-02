import os
import yaml


DEFAULT_CONFIG_PATHS = [
    "config.yaml",
    os.path.expanduser("~/.entity-tag/config.yaml"),
]


def load_config(config_path: str | None = None) -> dict:
    """Load config from yaml file. Returns empty sections if no config found."""
    cfg = {
        "llm": {
            "provider": "openai",
            "api_key": "",
            "endpoint": "https://api.openai.com/v1",
            "model": "gpt-4o",
        },
        "brave": {"api_key": ""},
        "agent": {"max_rounds": 3},
    }

    paths = [config_path] if config_path else DEFAULT_CONFIG_PATHS
    for p in paths:
        if p and os.path.isfile(p):
            with open(p) as f:
                loaded = yaml.safe_load(f) or {}
            for section in cfg:
                if section in loaded:
                    cfg[section].update(loaded[section])
            break

    return cfg
