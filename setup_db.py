
import sqlite3

conn = sqlite3.connect("company.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS users(
    id INTEGER PRIMARY KEY,
    name TEXT,
    role TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS orders(
    id INTEGER PRIMARY KEY,
    user_id INTEGER,
    product TEXT
)
""")

cursor.executemany(
    "INSERT INTO users (name, role) VALUES (?, ?)",
    [
        ("Alice","Engineer"),
        ("Bob","Manager"),
        ("Charlie","Analyst")
    ]
)

cursor.executemany(
    "INSERT INTO orders (user_id, product) VALUES (?, ?)",
    [
        (1,"Laptop"),
        (2,"Phone"),
        (1,"Monitor")
    ]
)

conn.commit()
conn.close()

print("Database created: company.db")
