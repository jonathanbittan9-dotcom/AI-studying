from langchain.agents.middleware import wrap_model_call
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from discord_agent.llm import create_model

BOUNCER_PROMPT = (
    "you are bouncer: only say safe or block. "
    "you are analyzing the discord message of the user and search of rude requests and for foul speech.  "
    "say block if you found one of this and say safe if you didn't found one of this."
)

bouncer_model = create_model()


@wrap_model_call
async def bouncer(request, handler):
    user_message = request.runtime.context.question
    middleware_answer = await bouncer_model.ainvoke(
        [SystemMessage(content=BOUNCER_PROMPT), HumanMessage(content=user_message)]
    )
    final_middleware_answer = middleware_answer.text.lower()
    if "block" in final_middleware_answer:
        return AIMessage(content="sorry, I can't answer that.")
    else:
        return await handler(request)
