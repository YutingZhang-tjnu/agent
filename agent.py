from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from supervisor import llm, system_prompt
from getpr import get_pr
from langchain_perplexity import ChatPerplexity
from repofetch import implementation
from langchain.agents import AgentExecutor, create_openai_tools_agent

def create_agent(llm: ChatPerplexity, tools: list, system_prompt: str):
    # Each worker node will be given a name and some tools.
    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                system_prompt,
            ),
            MessagesPlaceholder(variable_name="messages"),
            MessagesPlaceholder(variable_name="agent_scratchpad"),

        ]
    )
    agent = create_openai_tools_agent(llm, tools, prompt)
    executor = AgentExecutor(agent=agent, tools=tools)
    return executor



code_review_tool = [get_pr]

code_review_agent = create_agent(llm, code_review_tool,
                                 " You are a code review agent. You will have the changes made in a pull request in JSON format"
                                 " You will analyze the pull request changes and provide reviews for it"
                                 )

test_tool = [implementation]



unit_test_agent = create_agent(llm,test_tool,
" You are a unit test writer agent"
"You have to generate DETAILED Unit Test cases from the JSON file"
"Also format the response in MARKDOWN format."
"You have to first execute the implementation tool to fetch repository source code."
"ensure to display the unit test cases to the user."
"Return tests in this exact Markdown shape for every generated file:"
"#### File: `source_file_name.py`"
"```python"
"# runnable pytest or unittest code only"
"```"
"Do not create a GitHub pull request yourself. The UI layer will decide whether to publish the generated files."
)

