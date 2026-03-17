import logging

from fastapi import APIRouter, HTTPException
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from pydantic import BaseModel

from src.agent.graph.graph import graph

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/agent", tags=["agent"])

_SYSTEM_PROMPT = (
    "You are a helpful company assistant with access to live user and order data. "
    "You MUST use the available tools to answer questions accurately. "
    "Never answer from memory or make up data."
)


class AgentRequest(BaseModel):
    prompt: str


class AgentResponse(BaseModel):
    response: str


@router.post("", response_model=AgentResponse, summary="Run the AI agent")
def run_agent(request: AgentRequest) -> AgentResponse:
    logger.info("Agent request received: %s", request.prompt)
    try:
        result = graph.invoke(
            {
                "messages": [
                    SystemMessage(content=_SYSTEM_PROMPT),
                    HumanMessage(content=request.prompt),
                ]
            }
        )
        final = next(
            (
                m.content
                for m in reversed(result["messages"])
                if isinstance(m, AIMessage) and m.content
            ),
            "No response generated.",
        )
        logger.info("Agent response: %s", final[:120])
        return AgentResponse(response=final)
    except Exception as exc:
        logger.exception("Agent execution failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc
