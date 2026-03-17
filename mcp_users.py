
# from mcp.server.fastmcp import FastMCP
# import sqlite3

# mcp = FastMCP("users-db")

# @mcp.tool()
# def get_users():
#     conn = sqlite3.connect("company.db")
#     cur = conn.cursor()
#     cur.execute("SELECT * FROM users")
#     rows = cur.fetchall()
#     conn.close()
#     return rows

# @mcp.tool()
# def get_user_by_name(name: str):
#     conn = sqlite3.connect("company.db")
#     cur = conn.cursor()
#     cur.execute("SELECT * FROM users WHERE name=?", (name,))
#     row = cur.fetchone()
#     conn.close()
#     return row

# if __name__ == "__main__":
#     mcp.run(
#         transport="http",
#         host="0.0.0.0",
#         port=8000,
#         log_level="debug",
#     )

from fastmcp import FastMCP

mcp = FastMCP("Demo")

@mcp.tool
def add(a: int, b: int) -> int:
    return a + b

if __name__ == "__main__":
    mcp.run(
        transport="http",
        host="0.0.0.0",
        port=8000
    )