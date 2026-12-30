import logging

from deepagents import create_deep_agent
from langchain.agents.middleware import wrap_model_call
from langchain_core.messages import SystemMessage
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

from discord_agent.config import load_settings
from discord_agent.llm import create_model

log = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "act like a machine learning model. "
    "you are analyzing the task and the information the user gave you. "
    "you're job is to summarize the for the agent what the user likes, what his thoughts and wants, what he dislike and more."
)

first_call_personalized = True
middleware_agent = None


def build_middleware_model(checkpointer: BaseCheckpointSaver):
    return create_deep_agent(
        model=create_model(),
        system_prompt=SYSTEM_PROMPT,
        checkpointer=checkpointer,
    )


class memory_setup:
    def __init__(self , model):
        self.settings = load_settings()
        self.model = model

    async def memory_handler(self):
        self.pool = AsyncConnectionPool(
            self.settings.database_url,
            kwargs={"autocommit": True, "row_factory": dict_row},
            open=False,
        )
        await self.pool.open()
        self.checkpointer = AsyncPostgresSaver(self.pool)
        await self.checkpointer.setup()
        self.agent = self.model(self.checkpointer)
        return self.agent


@wrap_model_call
async def personalized_prompt(request, handler):
    global first_call_personalized, middleware_agent
    channel_id = request.runtime.context.channel.id
    user_id = request.runtime.context.requester.id
    user_question = request.runtime.context.question
    log.debug("profiling user %s for: %s", user_id, user_question)
    user_messages = []
    async for user_message in request.runtime.context.channel.history(limit=50):
        if user_message.author.id == user_id:
            user_messages.append(user_message.content)

    if not user_messages:
        return await handler(request)
    user_messages.reverse()
    user_request = user_messages[0]
    config = {"configurable": {"thread_id": f"{channel_id}-{user_id}-profile"}}
    if first_call_personalized:
        first_call_personalized = False
        middleware_agent = await memory_setup.memory_handler(build_middleware_model)
        agent_response = await middleware_agent.ainvoke({"messages": [user_request]}, config=config)
    else:
        agent_response = await middleware_agent.ainvoke({"messages": [user_request]}, config=config)

    profile = agent_response["messages"][-1].text
    new_prompt = SystemMessage(content=request.system_message.text + "\n\nAbout this user: " + profile)
    return await handler(request.override(system_message=new_prompt))


async def create_tools_handler(checkpointer: BaseCheckpointSaver):
    return create_deep_agent(
        model = create_model() ,
        checkpointer=checkpointer
    )


@wrap_model_call
async def handling_dangerous_tools(handler , requester):
    middleware_model = memory_setup.memory_handler(create_tools_handler)

