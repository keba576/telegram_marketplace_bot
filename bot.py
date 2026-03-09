import asyncio
import os
from datetime import datetime, timedelta
from telegram import Update, ReplyKeyboardMarkup, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import (
    ApplicationBuilder, CommandHandler, MessageHandler,
    ContextTypes, filters, CallbackQueryHandler
)
from telegram.request import HTTPXRequest

# ---------------- LOAD ENV ----------------
from dotenv import load_dotenv

load_dotenv()  # Loads .env file if it exists (for local testing)
TOKEN = os.getenv("BOT_TOKEN")  # Railway or .env must provide this

if not TOKEN:
    raise ValueError("BOT_TOKEN not found in environment variables. Set it in .env or Railway secrets.")

# ---------------- CONFIG ----------------
ADMIN_IDS = [8758812072, 6940321883, 5627155529]
MAIN_GROUP = "@Ethio_megenagna"
REQUIRED_CHANNELS = ["@Ethio_megenagna"]

categories = {
    "📦 ያገለገለ እቃ": "@useditemson",
    "🆕 ኣዲስ እቃ": "@newthingson",
    "🔧 የጥገና ባለሙያ": "@technicianon",
    "💻 ኤሌክትሮኒክስ": "@electronicsonl",
    "📱 ስልክና ላፕቶፕ": "@phonesndlaptopson",
    "🏠 ቤት / ማሰልጠኛ": "@homesonl",
    "🚗 መኪና / ስፔር": "@carsandspareon",
    "🧸 የልጆች": "@kidsandteenagerson",
    "🛋 ፈርኒቸር": "@furnitureon"
}

# ---------------- GLOBALS ----------------
pending_posts = {}
active_posts = {}
user_state = {}

# ---------------- JOIN CHECK ----------------
async def is_user_joined(user_id, context):
    for channel in REQUIRED_CHANNELS:
        try:
            member = await context.bot.get_chat_member(channel, user_id)
            if member.status in ["left", "kicked"]:
                return False
        except:
            return False
    return True

async def send_force_join(update, context):
    buttons = [
        [InlineKeyboardButton("📢 Join Channel", url=f"https://t.me/{REQUIRED_CHANNELS[0].replace('@','')}")],
        [InlineKeyboardButton("✅ I Joined", callback_data="check_join")]
    ]
    await update.message.reply_text(
        "🚫 ቦቱን ለመጠቀም እባክዎ ቻናሉን ይቀላቀሉ",
        reply_markup=InlineKeyboardMarkup(buttons)
    )

# ---------------- START ----------------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        ["📦 ያገለገለ እቃ","🆕 ኣዲስ እቃ"],
        ["🔧 የጥገና ባለሙያ","💻 ኤሌክትሮኒክስ"],
        ["📱 ስልክና ላፕቶፕ","🏠 ቤት / ማሰልጠኛ"],
        ["🚗 መኪና / ስፔር","🧸 የልጆች"],
        ["🛋 ፈርኒቸር"],
        ["📢 ያሎትን እቃ ለመሸጥ"],
        ["💬 Suggestion / Comment"]
    ]
    await update.message.reply_text(
        "👋 እንኳን ወደ ETHIO MEGENAGNA MARKETPLACE በደህና መጡ!",
        reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
    )

# ---------------- MESSAGE HANDLER ----------------
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.message.from_user
    user_id = user.id
    text = update.message.text

    joined = await is_user_joined(user_id, context)
    if not joined:
        await send_force_join(update, context)
        return

    # --- Suggestion ---
    if text == "💬 Suggestion / Comment":
        user_state[user_id] = "suggestion"
        await update.message.reply_text("✍️ Send your suggestion")
        return

    if user_state.get(user_id) == "suggestion":
        for admin in ADMIN_IDS:
            await context.bot.send_message(admin,f"💬 Suggestion from @{user.username}\n\n{text}")
        await update.message.reply_text("✅ Sent to admins")
        user_state[user_id] = None
        await start(update, context)
        return

    # --- Sell item ---
    if text == "📢 ያሎትን እቃ ለመሸጥ":
        keyboard = [[c] for c in categories]
        await update.message.reply_text(
            "📂 Select category",
            reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
        )
        user_state[user_id] = "choose_category"
        return

    # --- Browse category ---
    if text in categories and user_state.get(user_id) != "choose_category":
        channel = categories[text]
        button = InlineKeyboardMarkup(
            [[InlineKeyboardButton("📂 Open Channel", url=f"https://t.me/{channel.replace('@','')}")]]
        )
        await update.message.reply_text("Browse items here:", reply_markup=button)
        return

    # --- Choose category ---
    if user_state.get(user_id) == "choose_category":
        user_state[user_id] = {"state":"waiting_photo", "category":text}
        await update.message.reply_text("📸 Send item PHOTO")
        return

    state = user_state.get(user_id)
    if isinstance(state, dict) and state["state"] == "waiting_photo":
        if not update.message.photo:
            await update.message.reply_text("❌ Send a PHOTO")
            return
        user_state[user_id]["photo"] = update.message.photo[-1].file_id
        user_state[user_id]["state"] = "waiting_phone"
        await update.message.reply_text("📞 Send phone number (10 digits)")
        return

    if isinstance(state, dict) and state["state"] == "waiting_phone":
        phone = text.strip()
        if not phone.isdigit() or len(phone) != 10:
            await update.message.reply_text("❌ Phone must be 10 digits")
            return

        post_id = len(pending_posts) + 1
        pending_posts[post_id] = {
            "user": user,
            "photo": state["photo"],
            "phone": phone,
            "category": state["category"]
        }

        buttons = InlineKeyboardMarkup([[
            InlineKeyboardButton("✅ Approve",callback_data=f"approve_{post_id}"),
            InlineKeyboardButton("❌ Reject",callback_data=f"reject_{post_id}")
        ]])

        for admin in ADMIN_IDS:
            await context.bot.send_photo(
                admin,
                state["photo"],
                caption=f"Category: {state['category']}\nPhone: {phone}",
                reply_markup=buttons
            )

        await update.message.reply_text("✅ Sent to admins for approval")
        user_state[user_id] = None
        await start(update, context)

# ---------------- BUTTON CALLBACK ----------------
async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    user_id = query.from_user.id

    if data == "check_join":
        joined = await is_user_joined(user_id, context)
        if joined:
            await query.edit_message_text("✅ Thank you. Use /start")
        else:
            await query.answer("Join first", show_alert=True)
        return

    if user_id not in ADMIN_IDS:
        return

    action, post_id = data.split("_")
    post_id = int(post_id)
    post = pending_posts.get(post_id)
    if not post:
        await query.answer("Already processed")
        return

    if action == "approve":
        user = post["user"]
        photo = post["photo"]
        phone = post["phone"]
        category = post["category"]
        channel = categories[category]
        username = user.username if user.username else None

        caption = f"📦 Category: {category}\n📞 Phone: {phone}\n👤 Seller: @{username if username else 'N/A'}"
        button_markup = InlineKeyboardMarkup([[InlineKeyboardButton(
            "📞 Contact Seller", 
            url=f"https://t.me/{username}" if username else "#"
        )]])

        # Post to category channel
        await context.bot.send_photo(channel, photo, caption=caption, reply_markup=button_markup)
        # Post to main group
        sent = await context.bot.send_photo(MAIN_GROUP, photo, caption=caption, reply_markup=button_markup)
        pending_posts.pop(post_id)

    else:
        pending_posts.pop(post_id)

# ---------------- AUTO DELETE ----------------
async def expire_posts_loop(app):
    while True:
        now = datetime.now()
        for msg_id, data in list(active_posts.items()):
            if now - data["time"] > timedelta(hours=24):
                try:
                    await app.bot.delete_message(data["chat"], msg_id)
                except:
                    pass
                active_posts.pop(msg_id)
        await asyncio.sleep(300)

# ---------------- INIT ----------------
async def post_init(app):
    asyncio.create_task(expire_posts_loop(app))

# ---------------- MAIN ----------------
def main():
    request = HTTPXRequest(connect_timeout=30, read_timeout=30)
    app = ApplicationBuilder().token(TOKEN).request(request).post_init(post_init).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT | filters.PHOTO, handle_message))
    app.add_handler(CallbackQueryHandler(button))

    print("🤖 Marketplace Bot Running...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()