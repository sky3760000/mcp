from fastapi import FastAPI
from fastmcp import FastMCP
from pydantic import BaseModel

# -------------------------
# SHARED DATA
# -------------------------
users = {
    1: {"id": 1, "name": "Neeraj", "role": "developer"},
    2: {"id": 2, "name": "Priyanshu", "role": "developer"},
    3: {"id": 3, "name": "Rahul", "role": "admin"},
}

# -------------------------
# BUSINESS LOGIC
# -------------------------
def _add(a: int, b: int) -> int:
    return a + b

def _multiply(a: int, b: int) -> int:
    return a * b

def _get_user(user_id: int) -> dict:
    return users.get(user_id, {"error": "User not found"})

def _get_users_by_role(role: str) -> list:
    return [u for u in users.values() if u["role"].lower() == role.lower()]


# -------------------------
# FASTAPI ROUTES
# operation_id  → MCP tool name
# summary       → MCP tool description
# -------------------------
class CalcRequest(BaseModel):
    a: int
    b: int

rest_app = FastAPI()

@rest_app.post("/add", operation_id="add", summary="Add two numbers")
def add_route(req: CalcRequest):
    return {"result": _add(req.a, req.b)}

@rest_app.post("/multiply", operation_id="multiply", summary="Multiply two numbers")
def multiply_route(req: CalcRequest):
    return {"result": _multiply(req.a, req.b)}

@rest_app.get("/user/{user_id}", operation_id="get_user_info", summary="Get user details by ID")
def user_route(user_id: int):
    return _get_user(user_id)

@rest_app.get("/users", operation_id="get_users_by_role", summary="Get all users with a specific role e.g. admin or developer")
def users_by_role_route(role: str):
    return _get_users_by_role(role)


# -------------------------
# AUTO-GENERATE MCP FROM FASTAPI
# No @mcp.tool() needed — operation_id becomes tool name
# -------------------------
mcp = FastMCP.from_fastapi(app=rest_app)
mcp_app = mcp.http_app(path="/mcp")

app = FastAPI(lifespan=mcp_app.lifespan)
app.mount("/mcp", mcp_app)
app.mount("/", rest_app)

# run with: uvicorn mcp_server:app --port 8000
