import os, threading
import asyncio
from flask import Flask, send_file
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import Application, CommandHandler, ContextTypes

TOKEN = os.environ.get("BOT_TOKEN")
WEBAPP_URL = os.environ.get("WEBAPP_URL")

app_flask = Flask(__name__)

@app_flask.route('/')
def home():
    return send_file('index.html')

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    kb = [[InlineKeyboardButton("💰 Open Cash Rewards App", web_app=WebAppInfo(url=WEBAPP_URL))]]
    await update.message.reply_text(
        f"💰 Welcome to Cash Rewards, {user.first_name}!\n\n"
        "▶️ Watch Ads - ₦3 per ad\n"
        "👥 Invite 10 Friends = ₦1,000\n"
        "🏆 Leaderboard\n"
        "💸 Withdraw from ₦2,000 - Friday\n\n"
        "Press button below 👇",
        reply_markup=InlineKeyboardMarkup(kb)
    )

def run_bot():
        asyncio.set_event_loop(asyncio.new_event_loop())
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    print("Bot running...")
    app.run_polling()

if __name__ == "__main__":
    threading.Thread(target=run_bot, daemon=True).start()
    port = int(os.environ.get("PORT", 10000))
    app_flask.run(host="0.0.0.0", port=port)
