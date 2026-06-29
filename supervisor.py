from langchain_core.messages import HumanMessage

from config import load_config
from llm_factory import create_llm


config = load_config()

llm = create_llm(config)

members = ["CodeReview", "UnitTest"]

system_prompt = """
You are DevFlow Bot, a GitHub development assistant.

You can help with two tasks:
1. CodeReview: review a GitHub pull request from its URL.
2. UnitTest: generate unit tests from the configured repository source code.

Return concise, practical engineering output.
"""


def should_end_conversation(state):
    try:
        last_message = state["messages"][-1]
        second_last_message = state["messages"][-2]
        if isinstance(last_message, HumanMessage) and isinstance(second_last_message, HumanMessage):
            return True
        return False
    except Exception as exc:
        print("Error in should_end_conversation", exc)
    return False


def supervisor_chain_with_termination(state):
    if should_end_conversation(state):
        return {"next": "FINISH"}

    messages = state.get("messages", [])
    if messages and getattr(messages[-1], "name", None) in members:
        return {"next": "FINISH"}

    combined_content = "\n".join(getattr(message, "content", "") for message in messages).lower()
    if "codereview" in combined_content or "code review" in combined_content:
        return {"next": "CodeReview"}
    if "unittest" in combined_content or "unit test" in combined_content:
        return {"next": "UnitTest"}

    return {"next": "FINISH"}
