import os, threading, asyncio, json, urllib.request, urllib.parse, re
from flask import Flask, send_file, request, jsonify
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import Application, CommandHandler, ContextTypes

TOKEN = os.environ.get("BOT_TOKEN")
WEBAPP_URL = os.environ.get("WEBAPP_URL")

app_flask = Flask(__name__)
DB_FILE = "db.json"

def load_db():
    try:
        with open(DB_FILE) as f:
            return json.load(f)
    except:
        return {"users": {}}

def save_db(db):
    with open(DB_FILE, "w") as f:
        json.dump(db, f)

def clean_referrer(referrer):
    if not referrer:
        return None
    r = str(referrer).strip()
    if r.lower() in ["app", "startapp", "start", ""]:
        return None
    m = re.search(r"(\d{5,})", r)
    return m.group(1) if m else None

def get_user(db, user_id, name="User", referrer=None):
    uid = str(user_id)
    clean_ref = clean_referrer(referrer)
    if uid not in db["users"]:
        db["users"][uid] = {"name": name, "referrer": clean_ref if clean_ref and clean_ref != uid else None, "ads": 0, "bonus_paid_for": []}
    else:
        if name and name != "User":
            db["users"][uid]["name"] = name
        old_ref = db["users"][uid].get("referrer")
        if (not old_ref or old_ref == "app") and clean_ref and clean_ref != uid:
            db["users"][uid]["referrer"] = clean_ref
    return db["users"][uid]

@app_flask.route('/')
def home():
    return send_file('index.html')

def check_member(channel, user_id):
    try:
        url = f"https://api.telegram.org/bot{TOKEN}/getChatMember?chat_id={urllib.parse.quote(channel)}&user_id={user_id}"
        with urllib.request.urlopen(url, timeout=10) as resp:
            data = json.loads(resp.read().decode())
        if not data.get("ok"):
            return False
        return data["result"]["status"] in ["creator", "administrator", "member"]
    except Exception as e:
        print(f"check_member error: {e}")
        return False

@app_flask.route('/api/check-join', methods=['POST'])
def check_join():
    data = request.get_json() or {}
    user_id = data.get("user_id")
    if not user_id:
        return jsonify({"joined": False, "joined_main": False, "joined_buy": False})
    return jsonify({"joined": check_member("@cashrewards_ng", user_id), "joined_main": check_member("@cashrewards_ng", user_id), "joined_buy": check_member("@buypurchase", user_id)})

@app_flask.route('/api/register', methods=['POST'])
def register():
    data = request.get_json() or {}
    user_id = str(data.get("user_id"))
    name = data.get("name", "User")
    referrer = data.get("referrer")
    if not user_id: return jsonify({"ok": False})
    db = load_db()
    get_user(db, user_id, name, referrer)
    save_db(db)
    return jsonify({"ok": True})

@app_flask.route('/api/ad-watched', methods=['POST'])
def ad_watched():
    data = request.get_json() or {}
    user_id = str(data.get("user_id"))
    if not user_id: return jsonify({"ok": False})
    db = load_db()
    u = get_user(db, user_id)
    u["ads"] = int(u.get("ads", 0)) + 1
    save_db(db)
    return jsonify({"ok": True, "ads": u["ads"]})

@app_flask.route('/api/my-invites', methods=['POST'])
def my_invites():
    data = request.get_json() or {}
    user_id = str(data.get("user_id"))
    db = load_db()
    referrals = []
    for uid, u in db["users"].items():
        if str(u.get("referrer")) == user_id:
            referrals.append({"telegram_id": uid, "name": u.get("name", "User"), "ads_watched": int(u.get("ads", 0))})
    return jsonify({"referrals": referrals})

# ===== NEW: LEADERBOARD - MOST ADS WATCHED =====
@app_flask.route('/api/leaderboard', methods=['GET'])
def leaderboard():
    db = load_db()
    users = []
    for uid, u in db["users"].items():
        users.append({
            "telegram_id": uid,
            "name": u.get("name", "User"),
            "ads_watched": int(u.get("ads", 0))
        })
    # Sort: highest ads first
    users = sorted(users, key=lambda x: x["ads_watched"], reverse=True)[:20]
    for i, u in enumerate(users):
        u["rank"] = i + 1
    return jsonify({"leaderboard": users})
# ===== END LEADERBOARD =====

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    referrer = None
    if context.args:
        referrer = clean_referrer(context.args[0])
        if referrer:
            db = load_db()
            get_user(db, user.id, user.first_name, referrer)
            save_db(db)
    kb = [[InlineKeyboardButton("💰 Open Cash Rewards App", web_app=WebAppInfo(url=WEBAPP_URL))]]
    await update.message.reply_text(f"💰 Welcome to Cash Rewards, {user.first_name}!\n\n▶️ Watch Ads - ₦3 per ad\n👥 Invite 10 Friends = ₦1,000\n🏆 Leaderboard\n💸 Withdraw from ₦2,000 - Friday\n\nPress button below 👇", reply_markup=InlineKeyboardMarkup(kb))

def run_bot():
    async def _run():
        app = Application.builder().token(TOKEN).build()
        app.add_handler(CommandHandler("start", start))
        print("Bot running...")
        await app.initialize()
        # ===== CONFLICT FIX - THIS WAS MISSING IN YOUR CODE =====
        try:
            await app.bot.delete_webhook(drop_pending_updates=True)
        except Exception as e:
            print(f"delete_webhook: {e}")
        await app.start()
        await app.updater.start_polling(drop_pending_updates=True)
        # ===== END CONFLICT FIX =====
        await asyncio.Event().wait()
    asyncio.run(_run())

def run_flask():
    port = int(os.environ.get("PORT", 10000))
    app_flask.run(host="0.0.0.0", port=port)

if __name__ == "__main__":
    threading.Thread(target=run_flask, daemon=True).start()
    run_bot()
