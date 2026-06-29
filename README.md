# DevFlow Bot

> AI-powered GitHub development assistant for PR code review, unit test generation, and automated test Pull Requests.

DevFlow Bot is a LangChain + LangGraph based agent application for GitHub workflows. It provides an interactive Gradio UI where users can review Pull Requests, generate unit tests from repository source code, preview parsed test files, and optionally create a GitHub Pull Request containing the generated tests.

中文简介：DevFlow Bot 是一个面向 GitHub 开发流程的 AI Agent 项目，支持 PR 代码审查、单元测试生成、测试文件解析，以及自动创建测试 PR。项目已支持 DeepSeek、Kimi、GLM 等 OpenAI-compatible 国内模型接口。

## Highlights

- Code Review Agent: fetches GitHub PR metadata and changed files, then produces structured review feedback.
- Unit Test Agent: fetches Python source files from a configured GitHub repository and generates pytest-style tests.
- Automated PR workflow: creates a branch, uploads generated test files, and opens a GitHub Pull Request.
- LangGraph orchestration: models the workflow as Supervisor, CodeReview, and UnitTest nodes.
- Configurable LLM backend: supports Perplexity and OpenAI-compatible providers such as DeepSeek, Kimi, and GLM.
- Safer demo mode: test generation and GitHub publishing are separated by a UI checkbox.
- Structured parsing: converts LLM Markdown output into concrete test file names and code content.

## Screenshots

Add screenshots after running the app:

```text
docs/images/code-review-demo.png
docs/images/unit-test-demo.png
docs/images/created-pr-demo.png
```

Recommended screenshots:

- Gradio home page with `Code Review` and `Unit Test` mode selection.
- Code Review output for a real GitHub Pull Request.
- Unit Test output with `Parsed test files`.
- GitHub PR created by the app.

## Architecture

```text
User
  -> ui.py                         Gradio interaction layer
  -> graph.py                      LangGraph workflow
      -> supervisor.py             deterministic router + LLM initialization
      -> agent.py                  CodeReview and UnitTest agents
          -> getpr.py              GitHub PR fetch + diff parser
          -> repofetch.py          GitHub repository source fetcher
  -> parseresponse.py              parse generated Markdown tests
  -> raisepr.py                    create branch, upload files, create PR
  -> config.py / llm_factory.py    config validation + model provider factory
```

## Tech Stack

- Python
- Gradio
- LangChain
- LangGraph
- GitHub REST API
- DeepSeek / Kimi / GLM / Perplexity-compatible LLM backends

## Quick Start

### 1. Create Environment

Linux / macOS:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Windows PowerShell:

```powershell
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Conda:

```bash
conda create -n devflow-bot python=3.12
conda activate devflow-bot
pip install -r requirements.txt
```

### 2. Create Config

Linux / macOS:

```bash
cp config.template.json config.json
```

Windows PowerShell:

```powershell
copy config.template.json config.json
```

Then edit `config.json`.

```json
{
  "github": {
    "username": "your_github_username",
    "token": "your_github_token",
    "repo_owner": "your_github_username_or_org",
    "repo_name": "your_actual_repo_name",
    "repo_url": "https://github.com/owner/repo",
    "default_branch": "main"
  },
  "perplexity": {
    "api_key": "your_perplexity_api_key",
    "model": "sonar-pro"
  },
  "llm": {
    "provider": "openai_compatible",
    "api_key": "your_model_api_key",
    "base_url": "https://api.deepseek.com",
    "model": "deepseek-chat",
    "temperature": 0
  },
  "app": {
    "auto_create_pr": false
  }
}
```

Never commit `config.json`. It contains API keys.

### 3. Run

```bash
python ui.py
```

Open the local Gradio URL printed in the terminal, usually:

```text
http://127.0.0.1:7860
```

## LLM Provider Setup

The project supports OpenAI-compatible APIs through `langchain-openai`.

### DeepSeek

```json
"llm": {
  "provider": "openai_compatible",
  "api_key": "your_deepseek_api_key",
  "base_url": "https://api.deepseek.com",
  "model": "deepseek-chat",
  "temperature": 0
}
```

### Kimi / GLM / Other Compatible Providers

Keep:

```json
"provider": "openai_compatible"
```

Then replace:

- `api_key`
- `base_url`
- `model`

with values from the provider's official console or documentation.

The selected model should support tool calling or function calling, because the agents need to invoke GitHub tools.

## GitHub Token Permissions

For public repository read-only demos, a token with basic repository access is usually enough.

For automatic PR creation, the token needs permission to:

- read repository contents
- create branches
- create or update files
- open Pull Requests

For safety, test this first on a personal demo repository.

## Demo Workflows

### Code Review

1. Select `Code Review`.
2. Enter a real GitHub PR URL:

```text
Please review this PR: https://github.com/microsoft/PowerToys/pull/48961
```

3. Click `Run`.

Expected result:

- The app fetches PR metadata and changed files.
- The CodeReview agent generates review comments and suggestions.

### Unit Test Preview

1. Select `Unit Test`.
2. Keep `Create GitHub PR after Unit Test generation` unchecked.
3. Enter:

```text
Generate unit tests for the configured repository.
```

Expected result:

- The app fetches Python files from the configured GitHub repository.
- The UnitTest agent generates tests.
- The parser prints files such as:

```text
Parsed test files:
- tests/test_utils.py
- tests/test_models.py
```

### Unit Test + Automated PR

1. Confirm the configured repository has Python source files.
2. Confirm your GitHub token has write permission.
3. Select `Unit Test`.
4. Check `Create GitHub PR after Unit Test generation`.
5. Run the same prompt:

```text
Generate unit tests for the configured repository.
```

Expected result:

```text
Created PR: https://github.com/<owner>/<repo>/pull/<number>
```

## Main Files

- `ui.py`: Gradio UI, mode selection, transcript rendering, and PR creation switch.
- `graph.py`: LangGraph workflow definition.
- `supervisor.py`: deterministic routing and shared LLM initialization.
- `llm_factory.py`: creates Perplexity or OpenAI-compatible chat models from config.
- `agent.py`: CodeReview and UnitTest LangChain agents.
- `getpr.py`: GitHub PR URL parser, PR fetcher, and patch line parser.
- `repofetch.py`: repository tree fetcher and Python source loader.
- `parseresponse.py`: parses generated Markdown into `{file_name: code}`.
- `raisepr.py`: creates branches, uploads generated tests, and opens PRs.
- `config.py`: config loading, validation, and GitHub repo parsing.
- `shared.py`: simple async handoff for generated unit test output.

## What Was Improved From The Original Prototype

- Added reproducible dependency management.
- Replaced scattered config loading with centralized validation.
- Decoupled model backend from Perplexity and added OpenAI-compatible provider support.
- Replaced fragile keyword-only UI routing with explicit mode selection.
- Separated test generation from GitHub publishing.
- Fixed GitHub Contents API upload by using proper base64 encoding.
- Unified Markdown test parsing before PR creation.
- Added detailed study and interview notes.

## Resume Highlights

You can describe this project as:

> Built a GitHub development assistant Agent using Python, LangChain, LangGraph, Gradio, and GitHub REST API. The system supports PR code review, repository source analysis, unit test generation, structured Markdown parsing, and automated Pull Request creation. Refactored the original prototype with configurable LLM backends, safer config handling, GitHub API fixes, and an interactive demo workflow.

## Study Notes

- `PROJECT_ANALYSIS.md`: architecture, implementation changes, and resume bullets.
- `INTERVIEW_GUIDE.md`: beginner-friendly explanation and interview script.
- `CODE_WALKTHROUGH.md`: step-by-step code reading guide.

## Security Notes

- Do not commit `config.json`.
- Do not commit API keys, GitHub tokens, `.env`, `.venv`, or cache folders.
- Test auto PR creation on a disposable repository first.

## License

Add a license before publishing as a formal open-source project. MIT is a common choice for this type of demo project.

