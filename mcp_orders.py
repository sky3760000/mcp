
from mcp.server.fastmcp import FastMCP
import sqlite3

mcp = FastMCP("orders-db")

@mcp.tool()
def get_orders():
    conn = sqlite3.connect("company.db")
    cur = conn.cursor()
    cur.execute("SELECT * FROM orders")
    rows = cur.fetchall()
    conn.close()
    return rows

@mcp.tool()
def get_orders_by_user(user_id:int):
    conn = sqlite3.connect("company.db")
    cur = conn.cursor()
    cur.execute("SELECT * FROM orders WHERE user_id=?", (user_id,))
    rows = cur.fetchall()
    conn.close()
    return rows

if __name__ == "__main__":
    mcp.run()
