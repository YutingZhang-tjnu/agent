import asyncio

import gradio as gr
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from graph import graph
from parseresponse import parse_unit_test_response
from raisepr import send_pr_wrapper
from shared import set_unit_test_response


MODE_TO_NODE = {
    "Code Review": "CodeReview",
    "Unit Test": "UnitTest",
}


async def async_wrap(generator):
    for item in generator:
        await asyncio.sleep(0)
        yield item


def build_initial_messages(prompt: str, function_choice: str):
    return [
        SystemMessage(content="The user selected a Dev-Bot function in the UI. Execute that function directly."),
        HumanMessage(content=prompt),
        AIMessage(content=f"Hi, I am Dev-Bot. You chose {function_choice}. I will now proceed."),
    ]


def extract_system_messages(stream_event) -> list[str]:
    contents = []
    if not isinstance(stream_event, dict):
        return [str(stream_event)]

    for value in stream_event.values():
        if isinstance(value, dict) and set(value.keys()) == {"next"}:
            continue
        if isinstance(value, dict) and "messages" in value:
            for message in value["messages"]:
                if isinstance(message, SystemMessage):
                    contents.append(message.content)
        elif value:
            contents.append(str(value))
    return contents


def render_chat_history(chat_history):
    if not chat_history:
        return "_No messages yet._"

    rendered_messages = []
    for user_message, assistant_message in chat_history:
        rendered_messages.append(f"**You**\n\n{user_message}")
        rendered_messages.append(f"**Agent**\n\n{assistant_message}")
    return "\n\n---\n\n".join(rendered_messages)


async def interact_with_langchain_agent(prompt, mode, auto_create_pr, chat_history):
    try:
        chat_history = chat_history or []
        if not prompt or not prompt.strip():
            return render_chat_history(chat_history), "", chat_history

        function_choice = MODE_TO_NODE.get(mode)
        if not function_choice:
            chat_history.append((prompt, "Please choose Code Review or Unit Test."))
            return render_chat_history(chat_history), "", chat_history

        response_generated = False
        unit_test_response = None
        assistant_parts = []

        async for stream_event in async_wrap(
            graph.stream(
                {"messages": build_initial_messages(prompt, function_choice)},
                {"recursion_limit": 150},
            )
        ):
            if "__end__" in stream_event:
                continue

            for content in extract_system_messages(stream_event):
                assistant_parts.append(content)
                response_generated = True
                if function_choice == "UnitTest":
                    unit_test_response = content

        if not response_generated:
            assistant_parts.append("No response was generated. Check config.json and API keys.")

        if function_choice == "UnitTest" and unit_test_response:
            parsed_files = parse_unit_test_response(unit_test_response)
            preview = "\n".join(f"- tests/{file_name}" for file_name in parsed_files) or "No test files parsed."
            assistant_parts.append(f"Parsed test files:\n{preview}")
            await set_unit_test_response(unit_test_response)

            if auto_create_pr:
                pr_response = await send_pr_wrapper()
                if pr_response and "html_url" in pr_response:
                    assistant_parts.append(f"Created PR: {pr_response['html_url']}")
                else:
                    assistant_parts.append("PR creation did not complete. Check terminal logs.")

        chat_history.append((prompt, "\n\n".join(assistant_parts)))

    except Exception as exc:
        error_message = f"An error occurred: {exc}"
        print(error_message)
        chat_history.append((prompt, error_message))

    return render_chat_history(chat_history), "", chat_history


async def submit_message(user_message, mode, auto_create_pr, chat_history):
    return await interact_with_langchain_agent(user_message, mode, auto_create_pr, chat_history)


def run_gradio():
    with gr.Blocks(title="DevFlow Bot") as demo:
        gr.Markdown("# DevFlow Bot")
        with gr.Row():
            mode = gr.Radio(["Code Review", "Unit Test"], value="Code Review", label="Mode")
            auto_create_pr = gr.Checkbox(value=False, label="Create GitHub PR after Unit Test generation")

        chat_state = gr.State([])
        transcript = gr.Markdown("_No messages yet._")
        input_box = gr.Textbox(
            lines=3,
            label="Message",
            placeholder="Code Review: paste a GitHub PR URL. Unit Test: describe the repo tests you want.",
        )
        submit = gr.Button("Run")

        submit.click(
            submit_message,
            [input_box, mode, auto_create_pr, chat_state],
            [transcript, input_box, chat_state],
        )
        input_box.submit(
            submit_message,
            [input_box, mode, auto_create_pr, chat_state],
            [transcript, input_box, chat_state],
        )

    demo.launch()


if __name__ == "__main__":
    run_gradio()
