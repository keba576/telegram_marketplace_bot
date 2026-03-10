import asyncio
import os
from telegram import (
    Update, ReplyKeyboardMarkup, InlineKeyboardMarkup,
    InlineKeyboardButton, InputMediaPhoto, InputMediaVideo
)
from telegram.ext import (
    ApplicationBuilder, CommandHandler, MessageHandler,
    ContextTypes, filters, CallbackQueryHandler
)
from telegram.request import HTTPXRequest
from dotenv import load_dotenv

# ---------------- LOAD ENV ----------------
load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")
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
user_state = {}

# ---------------- PROMOTION ----------------
async def promotion_loop(app):
    while True:
        try:
            buttons = [[InlineKeyboardButton(k, url=f"https://t.me/{v.replace('@','')}")] for k, v in categories.items()]
            text = "📢 እንኳን ወደ ETHIO MEGENAGNA MARKETPLACE በደህና መጡ!\n\nምርቶች እና አገልግሎቶች ከሚከተሉት ምድቦች ይገኙ ይቻላል፡፡"
            await app.bot.send_message(MAIN_GROUP, text, reply_markup=InlineKeyboardMarkup(buttons))
        except Exception as e:
            print(f"Promotion error: {e}")
        await asyncio.sleep(10800)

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

    if not await is_user_joined(user_id, context):
        await send_force_join(update, context)
        return

    state = user_state.get(user_id) or {}  # SAFE FIX

    if text == "💬 Suggestion / Comment":
        user_state[user_id] = "suggestion"
        await update.message.reply_text("✍️ Send your suggestion")
        return

    if state == "suggestion":
        for admin in ADMIN_IDS:
            await context.bot.send_message(admin,f"💬 Suggestion from @{user.username}\n\n{text}")
        await update.message.reply_text("✅ Sent to admins")
        user_state[user_id] = None
        await start(update, context)
        return

    if text == "📢 ያሎትን እቃ ለመሸጥ":
        keyboard = [[c] for c in categories]
        await update.message.reply_text(
            "📂 Select category",
            reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
        )
        user_state[user_id] = {"state":"choose_category"}
        return

    if text in categories and state.get("state") != "choose_category":
        channel = categories[text]
        button = InlineKeyboardMarkup(
            [[InlineKeyboardButton("📂 Open Channel", url=f"https://t.me/{channel.replace('@','')}")]]
        )
        await update.message.reply_text("Browse items here:", reply_markup=button)
        return

    # ---------- SELL FLOW ----------
    if state.get("state") == "choose_category":
        user_state[user_id] = {"state":"waiting_media","category":text,"photos":[],"video":None}
        done_button = InlineKeyboardMarkup([[InlineKeyboardButton("✅ Done", callback_data="done_media")]])
        await update.message.reply_text(
            "📸 Send up to 5 PHOTOS and optionally 1 🎥 VIDEO (less than 1 min). Click 'Done' when finished.",
            reply_markup=done_button
        )
        return

    if state.get("state") == "waiting_media":
        if update.message.photo:
            if len(state["photos"]) >= 5:
                await update.message.reply_text("❌ Maximum 5 photos allowed")
                return
            state["photos"].append(update.message.photo[-1].file_id)
            await update.message.reply_text(f"✅ Photo {len(state['photos'])} added")
            return
        if update.message.video:
            if state["video"]:
                await update.message.reply_text("❌ Only 1 video allowed")
                return
            if update.message.video.duration > 60:
                await update.message.reply_text("❌ Video must be less than 1 minute")
                return
            state["video"] = update.message.video.file_id
            await update.message.reply_text("✅ Video added")
            return

    if state.get("state") == "waiting_phone":
        phone = text.strip()
        if not phone.isdigit() or len(phone) != 10:
            await update.message.reply_text("❌ Phone must be 10 digits")
            return
        user_state[user_id]["phone"] = phone
        user_state[user_id]["state"] = "waiting_place_price"
        await update.message.reply_text("📍 Enter place & price in Amharic, e.g., አዲስ አበባ - 2000 ብር")
        return

    if state.get("state") == "waiting_place_price":
        place_price = text.strip()
        if not place_price:
            await update.message.reply_text("❌ Please enter place and price")
            return
        user_state[user_id]["place_price"] = place_price
        user_state[user_id]["state"] = "ready_for_approval"

        post_id = len(pending_posts) + 1
        pending_posts[post_id] = {**state, "user": user}

        # Send to admins
        media_group = [InputMediaPhoto(p) for p in state["photos"]]
        if state["video"]:
            media_group.append(InputMediaVideo(state["video"]))
        buttons = InlineKeyboardMarkup([[
            InlineKeyboardButton("✅ Approve", callback_data=f"approve_{post_id}"),
            InlineKeyboardButton("❌ Reject", callback_data=f"reject_{post_id}")
        ]])
        for admin in ADMIN_IDS:
            if media_group:
                await context.bot.send_media_group(admin, media_group)
                await context.bot.send_message(admin,
                    f"📦 Category: {state['category']}\n📞 Phone: {state['phone']}\n📍 Place & Price: {state['place_price']}\n👤 Seller: @{user.username if user.username else 'N/A'}",
                    reply_markup=buttons
                )

        await update.message.reply_text("✅ እናመሰግናለን! ልጥፎትዎ ለአስተዳዳሪዎች ተልኳል። /start ን እንደገና ጀምሩ")
        user_state[user_id] = None

# ---------------- BUTTON CALLBACK ----------------
async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    data = query.data
    user_id = query.from_user.id

    # ANSWER IMMEDIATELY TO PREVENT QUERY TOO OLD
    try:
        await query.answer()
    except:
        pass

    if data == "check_join":
        if await is_user_joined(user_id, context):
            await query.edit_message_text("✅ Thank you. Use /start")
        else:
            await query.answer("Join first", show_alert=True)
        return

    if data == "done_media":
        state = user_state.get(user_id)
        if not state or state["state"] != "waiting_media":
            return
        if not state["photos"] and not state["video"]:
            return
        user_state[user_id]["state"] = "waiting_phone"
        await query.edit_message_text("📞 Send your phone number (10 digits)")
        return

    if user_id not in ADMIN_IDS:
        return

    if "_" in data:
        action, post_id = data.split("_")
        post_id = int(post_id)
        post = pending_posts.get(post_id)
        if not post:
            return

        user = post["user"]
        photos = post["photos"]
        video = post["video"]
        phone = post["phone"]
        place_price = post["place_price"]
        category = post["category"]
        channel = categories[category]

        if action == "approve":
            caption = f"📦 Category: {category}\n📞 Phone: {phone}\n📍 Place & Price: {place_price}\n👤 Seller: @{user.username if user.username else 'N/A'}"
            button_markup = InlineKeyboardMarkup([[InlineKeyboardButton("📞 Contact Seller", url=f"https://t.me/{user.username}" if user.username else "#")]])
            media_group = [InputMediaPhoto(p) for p in photos]
            if video:
                media_group.append(InputMediaVideo(video))

            if media_group:
                await context.bot.send_media_group(channel, media_group)
                await context.bot.send_media_group(MAIN_GROUP, media_group)
                await context.bot.send_message(channel, caption, reply_markup=button_markup)
                await context.bot.send_message(MAIN_GROUP, caption, reply_markup=button_markup)

        # Remove buttons after approve/reject
        try:
            await query.edit_message_reply_markup(reply_markup=None)
        except:
            pass
        pending_posts.pop(post_id)

        if action == "reject":
            try:
                await query.edit_message_reply_markup(reply_markup=None)
            except:
                pass
            pending_posts.pop(post_id)

# ---------------- INIT ----------------
async def post_init(app):
    asyncio.create_task(promotion_loop(app))

# ---------------- MAIN ----------------
def main():
    request = HTTPXRequest(connect_timeout=30, read_timeout=30)
    app = ApplicationBuilder().token(TOKEN).request(request).post_init(post_init).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT | filters.PHOTO | filters.VIDEO, handle_message))
    app.add_handler(CallbackQueryHandler(button))
    print("🤖 Marketplace Bot Running...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()