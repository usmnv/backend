from fastapi import FastAPI, Request
import hashlib, hmac, urllib.parse, sqlite3, json, os

app = FastAPI()

BOT_TOKEN = "7619598672:AAG6FZDmkAe3cyvPx2mnLVGbUmEo6FySOFU"

# ---------- DB ----------
conn = sqlite3.connect("db.sqlite", check_same_thread=False)
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS users (
    telegram_id INTEGER PRIMARY KEY,
    client_code TEXT,
    balance REAL DEFAULT 0
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS tracks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    telegram_id INTEGER,
    track TEXT,
    status TEXT
)
""")
conn.commit()

# ---------- Telegram check ----------
def check_init_data(init_data: str):
    parsed = dict(urllib.parse.parse_qsl(init_data))
    hash_ = parsed.pop("hash")
    data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(parsed.items()))
    secret = hashlib.sha256(BOT_TOKEN.encode()).digest()
    hmac_hash = hmac.new(secret, data_check_string.encode(), hashlib.sha256).hexdigest()
    if hmac_hash != hash_:
        return None
    return json.loads(parsed["user"])["id"]

# ---------- API ----------
@app.post("/api/me")
async def me(req: Request):
    data = await req.json()
    telegram_id = check_init_data(data["initData"])
    if not telegram_id:
        return {"error": "unauthorized"}

    cur.execute("SELECT client_code, balance FROM users WHERE telegram_id=?", (telegram_id,))
    user = cur.fetchone()

    if not user:
        code = f"GD-{telegram_id % 10000}"
        cur.execute("INSERT INTO users VALUES (?,?,?)", (telegram_id, code, 0))
        conn.commit()
        user = (code, 0)

    return {
        "telegram_id": telegram_id,
        "client_code": user[0],
        "balance": user[1]
    }


@app.post("/api/orders")
async def orders(req: Request):
    data = await req.json()
    telegram_id = check_init_data(data["initData"])

    cur.execute("SELECT track, status FROM tracks WHERE telegram_id=?", (telegram_id,))
    rows = cur.fetchall()

    return {
        "orders": [{"track": r[0], "status": r[1]} for r in rows]
    }
