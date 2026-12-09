import logging

import discord
from langchain.agents.middleware import wrap_tool_call
from langchain_core.messages import ToolMessage

log = logging.getLogger(__name__)

@wrap_tool_call
async def catch_tool_errors(request , handler):
    try:
        return await handler(request)
    except discord.HTTPException as e:
        log.warning("tool %s failed: %s" , request.tool_call["name"] , e)
        return ToolMessage(
            content=f"the tool failed: {e.text}. tell the user it did not work." ,
            tool_call_id = request.tool_call["id"]
        )

