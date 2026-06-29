import base64
from datetime import datetime

import requests
from langchain_core.tools import Tool

from config import get_github_repo, load_config, require_config_value
from parseresponse import parse_unit_test_response
from shared import get_unit_test_response


def get_github_headers(token: str) -> dict[str, str]:
    return {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github.v3+json",
    }


def get_commit_sha(token: str, owner: str, repo: str, branch: str) -> str | None:
    url = f"https://api.github.com/repos/{owner}/{repo}/branches/{branch}"
    response = requests.get(url, headers=get_github_headers(token), timeout=30)
    if response.status_code == 200:
        return response.json()["commit"]["sha"]
    print(f"Failed to get SHA for branch {branch}: {response.status_code}")
    print(response.text)
    return None


def branch_exists(token: str, owner: str, repo: str, branch_name: str) -> bool:
    url = f"https://api.github.com/repos/{owner}/{repo}/branches/{branch_name}"
    response = requests.get(url, headers=get_github_headers(token), timeout=30)
    return response.status_code == 200


def create_branch_github(
    token: str,
    owner: str,
    repo: str,
    new_branch_name: str,
    source_branch_name: str,
) -> bool:
    if branch_exists(token, owner, repo, new_branch_name):
        print(f"Branch already exists: {new_branch_name}")
        return True

    source_sha = get_commit_sha(token, owner, repo, source_branch_name)
    if not source_sha:
        return False

    url = f"https://api.github.com/repos/{owner}/{repo}/git/refs"
    payload = {
        "ref": f"refs/heads/{new_branch_name}",
        "sha": source_sha,
    }

    response = requests.post(url, json=payload, headers=get_github_headers(token), timeout=30)
    if response.status_code == 201:
        print("Branch created successfully on GitHub.")
        return True

    print(f"Failed to create branch: {response.status_code}")
    print(response.text)
    return False


def create_file_in_github(
    token: str,
    owner: str,
    repo: str,
    branch_name: str,
    file_path: str,
    file_content: str,
    commit_message: str,
) -> bool:
    url = f"https://api.github.com/repos/{owner}/{repo}/contents/{file_path}"
    headers = get_github_headers(token)
    existing_response = requests.get(url, headers=headers, params={"ref": branch_name}, timeout=30)

    payload = {
        "message": commit_message,
        "content": base64.b64encode(file_content.encode("utf-8")).decode("ascii"),
        "branch": branch_name,
    }

    if existing_response.status_code == 200:
        payload["sha"] = existing_response.json()["sha"]

    response = requests.put(url, json=payload, headers=headers, timeout=30)
    if response.status_code in [200, 201]:
        print(f"File {file_path} created/updated successfully in branch {branch_name}.")
        return True

    print(f"Failed to create/update file {file_path}: {response.status_code}")
    print(response.text)
    return False


def create_pull_request_github(
    token: str,
    owner: str,
    repo: str,
    from_branch: str,
    to_branch: str,
    title: str,
    description: str,
) -> dict | None:
    url = f"https://api.github.com/repos/{owner}/{repo}/pulls"
    payload = {
        "title": title,
        "body": description,
        "head": from_branch,
        "base": to_branch,
    }

    response = requests.post(url, json=payload, headers=get_github_headers(token), timeout=30)
    if response.status_code == 201:
        print("Pull request created successfully on GitHub.")
        return response.json()

    print(f"Failed to create pull request: {response.status_code}")
    print(response.text)
    return None


def build_test_file_path(file_name: str) -> str:
    safe_name = file_name.replace("\\", "/").split("/")[-1]
    return f"tests/{safe_name}"


async def send_pr(*args):
    """Create a branch, upload parsed unit test files, and open a GitHub PR."""
    config = load_config()
    token = require_config_value(config, "github", "token")
    repo_owner, repo_name = get_github_repo(config)
    source_branch_name = config.get("github", {}).get("default_branch", "main")
    formatted_now = datetime.now().strftime("%Y-%m-%d-%H-%M-%S")
    new_branch_name = f"unit-tests-{formatted_now}"

    print("Waiting for unit test response...")
    unit_test_response = await get_unit_test_response()
    test_files = parse_unit_test_response(unit_test_response)

    if not test_files:
        print("No test files could be parsed from the unit test response.")
        return None

    branch_created = create_branch_github(token, repo_owner, repo_name, new_branch_name, source_branch_name)
    if not branch_created:
        print("Branch creation failed. Exiting...")
        return None

    created_files = []
    for file_name, content in test_files.items():
        file_path = build_test_file_path(file_name)
        commit_message = f"Add unit tests in {file_name}"
        print(f"Creating file {file_path}")
        if create_file_in_github(token, repo_owner, repo_name, new_branch_name, file_path, content, commit_message):
            created_files.append(file_path)

    if not created_files:
        print("No files were created. Pull request will not be opened.")
        return None

    return create_pull_request_github(
        token=token,
        owner=repo_owner,
        repo=repo_name,
        from_branch=new_branch_name,
        to_branch=source_branch_name,
        title=f"Add Unit Tests - {formatted_now}",
        description="This PR adds AI-generated unit tests for the codebase.",
    )


async def send_pr_wrapper(*args):
    return await send_pr(*args)


pr_tool = Tool(
    name="create_unit_test_pr",
    func=send_pr_wrapper,
    description="Create a GitHub branch, upload generated unit test files, and open a pull request.",
)


if __name__ == "__main__":
    import asyncio

    asyncio.run(send_pr_wrapper())

