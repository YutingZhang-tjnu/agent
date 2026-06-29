import base64

import requests
from langchain_core.tools import tool

from config import get_github_repo, load_config, require_config_value


IGNORED_PATH_PARTS = {".venv", "venv", "__pycache__", ".git", "build", "dist"}


def get_files_list_github(token: str, owner: str, repo: str, branch: str) -> list[str]:
    """Get a recursive list of files from a GitHub repository."""
    url = f"https://api.github.com/repos/{owner}/{repo}/git/trees/{branch}?recursive=true"
    headers = {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github.v3+json",
    }

    response = requests.get(url, headers=headers, timeout=30)
    response.raise_for_status()

    files = response.json().get("tree", [])
    return [item["path"] for item in files if item.get("type") == "blob"]


def get_repo_content_github(token: str, owner: str, repo: str, file_path: str, branch: str) -> str | None:
    """Get one file's decoded content from GitHub."""
    url = f"https://api.github.com/repos/{owner}/{repo}/contents/{file_path}?ref={branch}"
    headers = {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github.v3+json",
    }

    response = requests.get(url, headers=headers, timeout=30)
    if response.status_code != 200:
        print(f"Failed to fetch {file_path}: {response.status_code}")
        return None

    content = response.json().get("content", "")
    return base64.b64decode(content).decode("utf-8")


def should_include_python_file(file_path: str) -> bool:
    path_parts = set(file_path.split("/"))
    return (
        file_path.endswith(".py")
        and not file_path.startswith("test_")
        and "/test_" not in file_path
        and not path_parts.intersection(IGNORED_PATH_PARTS)
    )


@tool
def implementation() -> dict[str, str]:
    """
    Return Python source files from the configured GitHub repository.

    The UnitTest agent uses this source snapshot to generate tests.
    """
    config = load_config()
    token = require_config_value(config, "github", "token")
    owner, repo = get_github_repo(config)
    branch = config.get("github", {}).get("default_branch", "main")

    try:
        all_files = get_files_list_github(token, owner, repo, branch)
        python_files = [file_path for file_path in all_files if should_include_python_file(file_path)]

        print(f"Found {len(python_files)} Python files: {python_files}")

        all_content = {}
        for file_path in python_files:
            content = get_repo_content_github(token, owner, repo, file_path, branch)
            if content:
                all_content[file_path] = content
                print(f"Fetched content for {file_path}")

        return all_content
    except Exception as exc:
        print(f"Error in implementation: {exc}")
        return {"error": str(exc)}

