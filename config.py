import json
from pathlib import Path
from typing import Any


CONFIG_PATH = Path("config.json")


class ConfigError(RuntimeError):
    """Raised when local configuration is missing or incomplete."""


def load_config() -> dict[str, Any]:
    if not CONFIG_PATH.exists():
        raise ConfigError(
            "Missing config.json. Copy config.template.json to config.json and fill in your keys."
        )

    try:
        with CONFIG_PATH.open("r", encoding="utf-8") as file:
            config = json.load(file)
    except json.JSONDecodeError as exc:
        raise ConfigError(f"config.json is not valid JSON: {exc}") from exc

    return config


def require_config_value(config: dict[str, Any], *path: str) -> str:
    current: Any = config
    for key in path:
        if not isinstance(current, dict) or key not in current:
            dotted_path = ".".join(path)
            raise ConfigError(f"Missing required config value: {dotted_path}")
        current = current[key]

    if not isinstance(current, str) or not current.strip():
        dotted_path = ".".join(path)
        raise ConfigError(f"Config value must be a non-empty string: {dotted_path}")

    if current.startswith("your_"):
        dotted_path = ".".join(path)
        raise ConfigError(f"Replace placeholder config value: {dotted_path}")

    return current.strip()


def get_github_repo(config: dict[str, Any]) -> tuple[str, str]:
    repo_url = config.get("github", {}).get("repo_url")
    if isinstance(repo_url, str) and repo_url.strip() and not repo_url.startswith("your_"):
        from urllib.parse import urlparse

        parsed_url = urlparse(repo_url.strip())
        parts = [part for part in parsed_url.path.split("/") if part]
        if len(parts) >= 2:
            return parts[0], parts[1].removesuffix(".git")

    owner = require_config_value(config, "github", "repo_owner")
    repo = require_config_value(config, "github", "repo_name")
    return owner, repo.removesuffix(".git")

