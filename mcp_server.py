from fastapi import FastAPI
from fastmcp import FastMCP
from pydantic import BaseModel

mcp = FastMCP("my-server")
mcp_app = mcp.http_app(path="/mcp")  # ✅ path includes /mcp

# ✅ pass lifespan directly
app = FastAPI(lifespan=mcp_app.lifespan, redirect_slashes=False)


# -------------------------
# BUSINESS LOGIC
# -------------------------
def add_numbers(a: int, b: int) -> int:
    return a + b

def multiply_numbers(a: int, b: int) -> int:
    return a * b

def get_user(user_id: int) -> dict:
    users = {
        1: {"id": 1, "name": "Neeraj", "role": "developer"},
        2: {"id": 2, "name": "Priyanshu", "role": "developer"},
    }
    return users.get(user_id, {"error": "User not found"})


# -------------------------
# FASTAPI ROUTES
# -------------------------
class CalcRequest(BaseModel):
    a: int
    b: int

@app.post("/add")
def add_route(req: CalcRequest):
    return {"result": add_numbers(req.a, req.b)}

@app.post("/multiply")
def multiply_route(req: CalcRequest):
    return {"result": multiply_numbers(req.a, req.b)}

@app.get("/user/{user_id}")
def user_route(user_id: int):
    return get_user(user_id)


# -------------------------
# MCP TOOLS
# -------------------------
@mcp.tool()
def add(a: int, b: int) -> int:
    """Add two numbers"""
    return add_numbers(a, b)

@mcp.tool()
def multiply(a: int, b: int) -> int:
    """Multiply two numbers"""
    return multiply_numbers(a, b)

@mcp.tool()
def get_user_info(user_id: int) -> dict:
    """Get user details by ID"""
    return get_user(user_id)


# ✅ mount at root since path is already set in http_app
app.mount("/", mcp_app)

# run with: uvicorn mcp_server:app --port 8000
# run with: uvicorn mcp_server:app --port 8000


# from fastapi import FastAPI
# from fastmcp import FastMCP
# from pydantic import BaseModel
# from contextlib import asynccontextmanager

# app = FastAPI()
# mcp = FastMCP("my-server")

# # mcp = FastMCP("MyServer")

# # Get ASGI app for HTTP or SSE
# mcp_app = mcp.http_app(path="/")
# # -------------------------
# # BUSINESS LOGIC
# # -------------------------

# # mcp_app = mcp.http_app(path="/")

# @asynccontextmanager
# async def lifespan(app: FastAPI):
#     async with mcp_app.lifespan(app):
#         yield

# app = FastAPI(lifespan=lifespan, redirect_slashes=False)
# def add_numbers(a: int, b: int) -> int:
#     return a + b

# def multiply_numbers(a: int, b: int) -> int:
#     return a * b

# def get_user(user_id: int) -> dict:
#     users = {
#         1: {"id": 1, "name": "Neeraj", "role": "developer"},
#         2: {"id": 2, "name": "Priyanshu", "role": "developer"},
#     }
#     return users.get(user_id, {"error": "User not found"})


# # -------------------------
# # FASTAPI ROUTES
# # -------------------------
# class CalcRequest(BaseModel):
#     a: int
#     b: int

# @app.post("/add")
# def add_route(req: CalcRequest):
#     return {"result": add_numbers(req.a, req.b)}

# @app.post("/multiply")
# def multiply_route(req: CalcRequest):
#     return {"result": multiply_numbers(req.a, req.b)}

# @app.get("/user/{user_id}")
# def user_route(user_id: int):
#     return get_user(user_id)


# # -------------------------
# # MCP TOOLS
# # -------------------------
# @mcp.tool()
# def add(a: int, b: int) -> int:
#     """Add two numbers"""
#     return add_numbers(a, b)

# @mcp.tool()
# def multiply(a: int, b: int) -> int:
#     """Multiply two numbers"""
#     return multiply_numbers(a, b)

# @mcp.tool()
# def get_user_info(user_id: int) -> dict:
#     """Get user details by ID"""
#     return get_user(user_id)


# app.mount("/mcp", mcp_app)
# # app.mount("/mcp", mcp.get_asgi_app())
# # run with: uvicorn mcp_server:app --port 8000