import json
import re
from urllib.parse import urlparse

import requests
from langchain_core.tools import tool

from config import load_config, require_config_value


def parse_github_pr_url(pr_url: str) -> tuple[str, str, int]:
    parsed_url = urlparse(pr_url)
    parts = [part for part in parsed_url.path.split("/") if part]
    if parsed_url.netloc.lower() != "github.com" or len(parts) < 4 or parts[2] != "pull":
        raise ValueError("Expected GitHub PR URL format: https://github.com/{owner}/{repo}/pull/{number}")
    return parts[0], parts[1].removesuffix(".git"), int(parts[3])


def parse_patch_lines(diff_content: str) -> tuple[list[tuple[int, str]], list[tuple[int, str]]]:
    added_lines = []
    removed_lines = []
    new_line_number = 0
    old_line_number = 0

    for line in diff_content.split("\n"):
        if line.startswith("@@"):
            match = re.search(r"@@ -(\d+),?\d* \+(\d+),?\d* @@", line)
            if match:
                old_line_number = int(match.group(1))
                new_line_number = int(match.group(2))
        elif line.startswith("+") and not line.startswith("+++"):
            added_lines.append((new_line_number, line[1:]))
            new_line_number += 1
        elif line.startswith("-") and not line.startswith("---"):
            removed_lines.append((old_line_number, line[1:]))
            old_line_number += 1
        elif line.startswith(" "):
            old_line_number += 1
            new_line_number += 1

    return added_lines, removed_lines


@tool
def get_pr(pr_url: str, acc_tok: str = "") -> str:
    """
    Return structured GitHub pull request data for code review.

    The result includes PR metadata plus each changed file's additions,
    deletions, and parsed added/removed lines.
    """
    config = load_config()
    github_token = acc_tok.strip() if acc_tok else require_config_value(config, "github", "token")
    repo_owner, repo_name, pull_request_id = parse_github_pr_url(pr_url)

    headers = {
        "Authorization": f"token {github_token}",
        "Accept": "application/vnd.github.v3+json",
    }

    pull_request_url = f"https://api.github.com/repos/{repo_owner}/{repo_name}/pulls/{pull_request_id}"
    pull_request_response = requests.get(pull_request_url, headers=headers, timeout=30)
    pull_request_response.raise_for_status()
    pull_request = pull_request_response.json()

    pull_request_details = {
        "title": pull_request["title"],
        "author": pull_request["user"]["login"],
        "state": pull_request["state"],
        "created_at": pull_request["created_at"],
        "body": pull_request.get("body", ""),
        "files": [],
    }

    changes_url = f"https://api.github.com/repos/{repo_owner}/{repo_name}/pulls/{pull_request_id}/files"
    changes_response = requests.get(changes_url, headers=headers, timeout=30)
    changes_response.raise_for_status()

    for change in changes_response.json():
        added_lines, removed_lines = parse_patch_lines(change.get("patch", ""))
        pull_request_details["files"].append(
            {
                "filename": change["filename"],
                "status": change["status"],
                "additions": change["additions"],
                "deletions": change["deletions"],
                "changes": change["changes"],
                "added_lines": added_lines,
                "removed_lines": removed_lines,
            }
        )

    pull_request_json = json.dumps(pull_request_details, indent=4)
    print(pull_request_json)
    return pull_request_json

