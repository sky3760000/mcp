from contextlib import asynccontextmanager
from fastapi import FastAPI
from pydantic import BaseModel
from langchain_mcp_adapters.client import MultiServerMCPClient
from langgraph.prebuilt import create_react_agent
from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage

MCP_URL = "http://127.0.0.1:8000/mcp/mcp"

agent = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global agent

    mcp_client = MultiServerMCPClient({
        "my-server": {
            "url": MCP_URL,
            "transport": "streamable_http",
        }
    })

    # Dynamically discover all tools from the MCP server — no manual wrappers
    tools = await mcp_client.get_tools()
    llm = ChatOllama(model="llama3.1", temperature=0)
    agent = create_react_agent(llm, tools)
    yield


app = FastAPI(lifespan=lifespan)


class AgentQuery(BaseModel):
    prompt: str


@app.post("/agent")
async def run_agent(query: AgentQuery):
    result = await agent.ainvoke({
        "messages": [
            SystemMessage(content="You MUST use the available tools to answer. Never answer from memory."),
            HumanMessage(content=query.prompt)
        ]
    })

    final = next(
        (m.content for m in reversed(result["messages"]) if isinstance(m, AIMessage) and m.content),
        "No response"
    )

    return {"response": final}


# run with: uvicorn main:app --port 9000
