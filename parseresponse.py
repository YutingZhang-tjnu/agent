import asyncio
import re

from langchain_core.tools import Tool

from shared import get_unit_test_response


LANGUAGE_EXTENSIONS = {
    "python": ".py",
    "py": ".py",
    "java": ".java",
    "javascript": ".js",
    "js": ".js",
    "typescript": ".ts",
    "ts": ".ts",
    "c": ".c",
    "cpp": ".cpp",
    "csharp": ".cs",
    "go": ".go",
    "ruby": ".rb",
    "php": ".php",
}


def normalize_test_filename(file_name: str, language: str = "python") -> str:
    cleaned_name = file_name.strip().strip("`").replace("\\", "/").split("/")[-1]
    extension = LANGUAGE_EXTENSIONS.get((language or "python").lower(), ".txt")

    if "." not in cleaned_name:
        cleaned_name = f"{cleaned_name}{extension}"

    if not cleaned_name.startswith("test_"):
        cleaned_name = f"test_{cleaned_name}"

    return cleaned_name


def parse_unit_test_response(unit_test_response: str) -> dict[str, str]:
    """
    Extract runnable test files from a Markdown response.

    Preferred format:

    #### File: `calculator.py`
    ```python
    ...
    ```
    """
    filtered_response = {}

    file_heading_pattern = re.compile(
        r"#{3,4}\s*(?:File:\s*)?`?([^`\n]+?)`?\s*\n```(\w+)?\n(.*?)```",
        re.DOTALL,
    )
    for match in file_heading_pattern.finditer(unit_test_response):
        file_name = match.group(1).strip()
        language = match.group(2) or "python"
        code = match.group(3).strip()
        if code:
            filtered_response[normalize_test_filename(file_name, language)] = code

    if filtered_response:
        return filtered_response

    code_block_pattern = re.compile(r"```(\w+)?\n(.*?)```", re.DOTALL)
    for index, match in enumerate(code_block_pattern.finditer(unit_test_response), start=1):
        language = match.group(1) or "python"
        code = match.group(2).strip()
        extension = LANGUAGE_EXTENSIONS.get(language.lower(), ".txt")
        if code:
            filtered_response[f"test_generated_{index}{extension}"] = code

    return filtered_response


async def parse_res(*args) -> dict[str, str]:
    try:
        unit_test_response = await get_unit_test_response()
        print("Unit test response received:", unit_test_response)
        filtered_response = parse_unit_test_response(unit_test_response)
        print(f"Number of files parsed: {len(filtered_response)}")
        for file_name, code in filtered_response.items():
            print(f"\n{file_name} -> \n{code}\n{'=' * 50}")
        return filtered_response
    except Exception as exc:
        print(f"An error occurred while parsing the unit test response: {exc}")
        return {}


async def send_wrapper(*args):
    return await parse_res(*args)


prs_tool = Tool(
    name="parse_unit_test_response",
    func=send_wrapper,
    description="Parse generated unit tests from Markdown into a dictionary of file names and code.",
)


if __name__ == "__main__":
    asyncio.run(send_wrapper())

