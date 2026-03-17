from src.database.connection import get_db

_ORDERS_WITH_USER = """
    SELECT o.id, o.user_id, u.name AS user_name, o.product
    FROM orders o
    JOIN users u ON o.user_id = u.id
"""


def get_all_orders() -> list[dict]:
    with get_db() as conn:
        rows = conn.execute(f"{_ORDERS_WITH_USER} ORDER BY o.id").fetchall()
        return [dict(row) for row in rows]


def get_orders_by_user(user_id: int) -> list[dict]:
    with get_db() as conn:
        rows = conn.execute(
            f"{_ORDERS_WITH_USER} WHERE o.user_id = ? ORDER BY o.id",
            (user_id,),
        ).fetchall()
        return [dict(row) for row in rows]
