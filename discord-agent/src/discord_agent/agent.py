from deepagents import create_deep_agent
from langchain.agents.middleware import SummarizationMiddleware, TodoListMiddleware
from langgraph.checkpoint.base import BaseCheckpointSaver

from discord_agent.context import BotContext
from discord_agent.llm import create_model
from discord_agent.middleware import bouncer, catch_tool_errors, logs_tool_call, personalized_prompt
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
    "Before deleting anything, call list_channels or list_roles to verify the exact names. "
    "when a complex tasks is sent to you, split the request into subagents: handling roles to roles_handler, handling channels to channels_handler "
    "and reading text channels history to channel_summarizer. "
    "give subagent only it's own part. "
    "give each subagents only it's task, never pass it to unrelated subagent. "
    "only report changes that a tool or subagents actually confirmed and done."
)
SUMMARIZE_AFTER_TOKENS = 8000
KEEP_RECENT_MESSAGES = 10

TOOLS = [
    list_channels,
    list_roles,
    create_roles,
    remove_roles,
    get_server_info,
    create_channels,
    remove_channels,
    create_category,
]

MIDDLEWARE = [
    logs_tool_call,
    catch_tool_errors,
    personalized_prompt,
    bouncer ,
    SummarizationMiddleware(
        model=create_model(),
        trigger=("tokens", SUMMARIZE_AFTER_TOKENS),
        keep=("messages", KEEP_RECENT_MESSAGES),
    ),
    TodoListMiddleware(),
]

SUMMARIZER = {
    "name": "channel_summarizer",
    "description": (
        "reads a discord text channel and returns a summary of what people talked about. "
        "use it whenever the user asks what happend or what was discussed, or even what was the history in a text channel "
    ),
    "system_prompt": (
        "you summarize discord channels. call read_channel to get the messages "
        "then replay with at most 5 short bullet points: the main topics , who was involved "
        "and any problem that is still unsolved. "
        "do not copy the messages, only summarize them. "
        "You can only read. Never say you created or deleted anything. Only describe what the messages say."
    ),
    "tools": [read_channel],
}

ROLES_HANDLER = {
    "name": "roles_handler",
    "description": (
        "handles discord roles: creating and deleting roles. "
        "use it when the user sends you a complex tasks that needs to be broken down into several steps. "
        "for example: a user sends to you a request to create roles, remove roles, create text channel, and do other things. "
        "the job of this subagent is to take the job of roles and handle them. for example, in this request, the subagents needs to create and delete roles. "
    ),
    "system_prompt": (
        "you handle discord server roles. you create roles and delete them. "
        "give a summary of you're actions. "
        "if you failed to perform an action, tell the main agent what was failed. "
        "before deleting any role, call the tool list roles to verify the exact name of the role."
    ),
    "tools": [
        create_roles,
        remove_roles,
        list_roles,
    ],
}
CHANNELS_HANDLER = {
    "name": "channels_handler",
    "description": (
        "handles discord channels: creating and deleting channels. "
        "use it when the user sends you a complex tasks that needs to be broken down into several steps. "
        "for example: a user sends to you a request to create roles, remove roles, create text channel, remove text channel and do other things. "
        "the job of this subagent is to take the job of channels and handle them. for example, in this request, the subagents needs to create and delete channels."
    ),
    "system_prompt": (
        "you handle discord servers. you create channels and delete them. "
        "give a summary of you're actions. "
        "if you failed to perform an action, tell the main agent what was failed. "
        "before deleting any channel, call the tool list channels to verify the exact name of the channel."
    ),
    "tools": [
        create_channels,
        remove_channels,
        create_category,
        list_channels,
    ],
}


def build_agent(checkpointer: BaseCheckpointSaver):
    model = create_model()
    return create_deep_agent(
        model=model,
        tools=TOOLS,
        subagents=[SUMMARIZER, ROLES_HANDLER, CHANNELS_HANDLER],
        system_prompt=SYSTEM_PROMPT,
        context_schema=BotContext,
        middleware=MIDDLEWARE,
        checkpointer=checkpointer,
        interrupt_on={"remove_roles": True, "remove_channels": True},
    )
