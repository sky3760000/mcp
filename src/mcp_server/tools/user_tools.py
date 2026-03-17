from src.database.connection import get_db


def get_user_by_id(user_id: int) -> dict:
    with get_db() as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if row is None:
            return {"error": f"User with id={user_id} not found"}
        return dict(row)


def get_all_users() -> list[dict]:
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM users ORDER BY id").fetchall()
        return [dict(row) for row in rows]


def find_users_by_role(role: str) -> list[dict]:
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM users WHERE LOWER(role) = LOWER(?) ORDER BY id",
            (role,),
        ).fetchall()
        return [dict(row) for row in rows]
