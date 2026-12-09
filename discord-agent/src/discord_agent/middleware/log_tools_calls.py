import logging

from langchain.agents.middleware import wrap_tool_call

log = logging.getLogger(__name__)

@wrap_tool_call
async def logs_tool_call(request , handler):
    name = request.tool_call["name"]
    args = request.tool_call["args"]
    log.info("tool called: %s %s" , name , args)

    result = await handler(request)

    log.info("tool finished: %s" , name)
    return result
