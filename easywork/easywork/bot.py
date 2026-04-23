import telebot
import sqlite3
import os

TOKEN = os.environ.get("TOKEN", "")
WEB_URL = os.environ.get("WEB_URL", "")
DB_NAME = "data.db"

bot = telebot.TeleBot(TOKEN)

def db():
    return sqlite3.connect(DB_NAME)

def init_db():
    conn = db()
    c = conn.cursor()

    c.execute("""
    CREATE TABLE IF NOT EXISTS users (
        user_id TEXT PRIMARY KEY,
        balance REAL DEFAULT 0
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        reward REAL NOT NULL
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS withdraws (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id TEXT NOT NULL,
        amount REAL NOT NULL,
        status TEXT DEFAULT 'pending'
    )
    """)

    conn.commit()
    conn.close()

init_db()

@bot.message_handler(commands=["start"])
def start(message):
    uid = str(message.chat.id)

    conn = db()
    c = conn.cursor()
    c.execute("INSERT OR IGNORE INTO users (user_id, balance) VALUES (?, ?)", (uid, 0))
    conn.commit()
    conn.close()

    markup = telebot.types.InlineKeyboardMarkup()

    if WEB_URL:
        markup.add(
            telebot.types.InlineKeyboardButton(
                "🚀 Open EasyEarn",
                web_app=telebot.types.WebAppInfo(url=WEB_URL)
            )
        )

    markup.add(
        telebot.types.InlineKeyboardButton("🧩 View Tasks", callback_data="tasks"),
        telebot.types.InlineKeyboardButton("💰 Balance", callback_data="bal")
    )

    bot.send_message(uid, "👋 Welcome to EasyEarn Bot!", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: True)
def cb(call):
    uid = str(call.message.chat.id)
    conn = db()
    c = conn.cursor()

    if call.data == "tasks":
        c.execute("SELECT title, reward FROM tasks ORDER BY id DESC")
        data = c.fetchall()

        if not data:
            bot.send_message(uid, "No tasks yet.")
            conn.close()
            return

        text = "🧩 Tasks:\n\n"
        for t in data:
            text += f"• {t[0]} — ${t[1]}\n"
        bot.send_message(uid, text)

    elif call.data == "bal":
        c.execute("SELECT balance FROM users WHERE user_id=?", (uid,))
        row = c.fetchone()
        bal = row[0] if row else 0
        bot.send_message(uid, f"💰 Balance: ${bal:.2f}")

    conn.close()

@bot.message_handler(commands=["withdraw"])
def withdraw(message):
    uid = str(message.chat.id)
    parts = message.text.split()

    if len(parts) < 2:
        bot.send_message(uid, "Use: /withdraw 1.00")
        return

    try:
        amount = float(parts[1])
    except:
        bot.send_message(uid, "Invalid amount")
        return

    conn = db()
    c = conn.cursor()
    c.execute("INSERT INTO withdraws (user_id, amount, status) VALUES (?, ?, 'pending')", (uid, amount))
    conn.commit()
    conn.close()

    bot.send_message(uid, f"Withdraw request sent: ${amount:.2f}")

bot.infinity_polling()