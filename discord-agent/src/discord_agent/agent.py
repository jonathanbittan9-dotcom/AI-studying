from deepagents import create_deep_agent
from langchain.agents.middleware import SummarizationMiddleware, TodoListMiddleware
from langgraph.checkpoint.base import BaseCheckpointSaver

from discord_agent.context import BotContext
from discord_agent.llm import create_model
from discord_agent.tools import (
    create_category,
    create_channels,
    create_roles,
    get_server_info,
    list_channels,
    list_roles,
    read_channel,
    remove_channels,
    remove_roles,
)

SYSTEM_PROMPT = (
    "You are Raider, the AI assistant of a Discord server. "
    "Use your tools to look things up - never guess about the server. "
    "Keep answers short and casual, like a Discord message. "
    "Before deleting anything, call list_channels or list_roles to verify the exact names."
)
SUMMARIZE_AFTER_TOKENS = 8000
KEEP_RECENT_MESSAGES = 10

TOOLS = [
    list_channels,
    list_roles,
    get_server_info,
    create_roles,
    remove_roles,
    create_channels,
    remove_channels,
    create_category,
]

SUMMARIZER = {
    "name": "channel_summarizer" ,
    "description": (
        "reads a discord text channel and returns a summary of what people talked about. "
        "use it whenever the user asks what happend or what was discussed, or even what was the history in a text channel "
    ),
    "system_prompt": (
        "you summarize discord channels. call read_channel to get the messages "
        "then replay with at most 5 short bullet points: the main topics , who was involved "
        "and any problem that is still unsolved. "
        "do not copy the messages, only summarize them."
    ),
    "tools": [read_channel]
}

BIG_TASKS = {
    "name": "handling_complex_tasks" ,
    "description": (
        "designed to handle complex tasks, such as setting up a whole discord server, "
        "handling a few tasks at one time: like creating roles, text channels and and other stuff"
    ),
    "system_prompt": (
        "you handle big tasks such as settip up a whole server from scratch or doing complex tasks that is needed to be done step by step."
        "replay with a summarized step by step of you're changes. make you're replay casual."
    )
}

def build_agent(checkpointer: BaseCheckpointSaver):
    model = create_model()
    return create_deep_agent(
        model=model,
        tools=TOOLS,
        subagents = [SUMMARIZER , BIG_TASKS] ,
        system_prompt=SYSTEM_PROMPT,
        context_schema=BotContext,
        middleware=[
            TodoListMiddleware(),
            SummarizationMiddleware(
                model=model,
                trigger=("tokens", SUMMARIZE_AFTER_TOKENS),
                keep=("messages", KEEP_RECENT_MESSAGES),
            ),
        ],
        checkpointer=checkpointer,
        interrupt_on={"remove_roles": True, "remove_channels": True},
    )
