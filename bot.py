import os
import re
import json
import datetime
from telegram import Update, ChatPermissions
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

TOKEN = os.getenv("BOT_TOKEN")

DATA_FILE = "data.json"

DEFAULT_SETTINGS = {
    "warn_limit": 3,
    "lock_links": True,
    "lock_gif": False,
    "lock_sticker": False,
    "lock_photo": False,
    "lock_video": False,
    "bad_words": ["sex", "porn", "xxx", "nude", "adult", "scam", "spam"]
}

def load_data():
    try:
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    except:
        return {}

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=4)

def get_chat_data(data, chat_id):
    chat_id = str(chat_id)
    if chat_id not in data:
        data[chat_id] = {
            "settings": DEFAULT_SETTINGS.copy(),
            "warns": {}
        }
    return data[chat_id]

async def is_admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    user_id = update.effective_user.id
    admins = await context.bot.get_chat_administrators(chat_id)
    return user_id in [a.user.id for a in admins]

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("✅ Guard Bot is Running!\nUse /help to see commands.")

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🛡️ Guard Bot Commands:\n\n"
        "/warn (reply user) - give warning\n"
        "/warns (reply user) - check warns\n"
        "/resetwarn (reply user) - reset warns\n"
        "/setwarnlimit 3 - set warn limit\n\n"
        "/lock links|gif|sticker|photo|video\n"
        "/unlock links|gif|sticker|photo|video\n\n"
        "/addbadword word\n"
        "/removebadword word\n"
        "/badwords - list\n"
    )

async def welcome(update: Update, context: ContextTypes.DEFAULT_TYPE):
    for user in update.message.new_chat_members:
        await update.message.reply_text(f"👋 Welcome {user.first_name}!\n🚫 No spam links.\n✅ Follow rules.")

async def warn_user(chat_id, user_id, context, reason="Rule violation"):
    data = load_data()
    chat_data = get_chat_data(data, chat_id)

    warns = chat_data["warns"]
    user_id = str(user_id)

    if user_id not in warns:
        warns[user_id] = 0

    warns[user_id] += 1
    save_data(data)

    limit = chat_data["settings"]["warn_limit"]

    if warns[user_id] >= limit:
        try:
            await context.bot.ban_chat_member(chat_id, int(user_id))
            return f"⛔ User got {warns[user_id]}/{limit} warns and was BANNED!"
        except:
            return "❌ Couldn't ban user. Give me admin permission."
    else:
        return f"⚠️ Warned! ({warns[user_id]}/{limit}) Reason: {reason}"

async def warn(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_admin(update, context):
        return

    if not update.message.reply_to_message:
        await update.message.reply_text("Reply to a user message and type /warn")
        return

    chat_id = update.effective_chat.id
    user_id = update.message.reply_to_message.from_user.id

    result = await warn_user(chat_id, user_id, context, "Manual warn")
    await update.message.reply_text(result)

async def warns(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message.reply_to_message:
        await update.message.reply_text("Reply to a user message and type /warns")
        return

    chat_id = update.effective_chat.id
    user_id = str(update.message.reply_to_message.from_user.id)

    data = load_data()
    chat_data = get_chat_data(data, chat_id)

    count = chat_data["warns"].get(user_id, 0)
    limit = chat_data["settings"]["warn_limit"]

    await update.message.reply_text(f"⚠️ Warns: {count}/{limit}")

async def resetwarn(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_admin(update, context):
        return

    if not update.message.reply_to_message:
        await update.message.reply_text("Reply to a user message and type /resetwarn")
        return

    chat_id = update.effective_chat.id
    user_id = str(update.message.reply_to_message.from_user.id)

    data = load_data()
    chat_data = get_chat_data(data, chat_id)

    chat_data["warns"][user_id] = 0
    save_data(data)

    await update.message.reply_text("✅ Warns reset done.")

async def setwarnlimit(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_admin(update, context):
        return

    if not context.args:
        await update.message.reply_text("Usage: /setwarnlimit 3")
        return

    limit = int(context.args[0])
    chat_id = update.effective_chat.id

    data = load_data()
    chat_data = get_chat_data(data, chat_id)
    chat_data["settings"]["warn_limit"] = limit
    save_data(data)

    await update.message.reply_text(f"✅ Warn limit set to {limit}")

async def lock(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_admin(update, context):
        return

    if not context.args:
        await update.message.reply_text("Usage: /lock links|gif|sticker|photo|video")
        return

    item = context.args[0].lower()
    chat_id = update.effective_chat.id

    data = load_data()
    chat_data = get_chat_data(data, chat_id)

    if item == "links":
        chat_data["settings"]["lock_links"] = True
    elif item == "gif":
        chat_data["settings"]["lock_gif"] = True
    elif item == "sticker":
        chat_data["settings"]["lock_sticker"] = True
    elif item == "photo":
        chat_data["settings"]["lock_photo"] = True
    elif item == "video":
        chat_data["settings"]["lock_video"] = True
    else:
        await update.message.reply_text("Unknown lock type.")
        return

    save_data(data)
    await update.message.reply_text(f"🔒 Locked {item}")

async def unlock(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_admin(update, context):
        return

    if not context.args:
        await update.message.reply_text("Usage: /unlock links|gif|sticker|photo|video")
        return

    item = context.args[0].lower()
    chat_id = update.effective_chat.id

    data = load_data()
    chat_data = get_chat_data(data, chat_id)

    if item == "links":
        chat_data["settings"]["lock_links"] = False
    elif item == "gif":
        chat_data["settings"]["lock_gif"] = False
    elif item == "sticker":
        chat_data["settings"]["lock_sticker"] = False
    elif item == "photo":
        chat_data["settings"]["lock_photo"] = False
    elif item == "video":
        chat_data["settings"]["lock_video"] = False
    else:
        await update.message.reply_text("Unknown unlock type.")
        return

    save_data(data)
    await update.message.reply_text(f"🔓 Unlocked {item}")

async def addbadword(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_admin(update, context):
        return

    if not context.args:
        await update.message.reply_text("Usage: /addbadword word")
        return

    word = context.args[0].lower()
    chat_id = update.effective_chat.id

    data = load_data()
    chat_data = get_chat_data(data, chat_id)

    if word not in chat_data["settings"]["bad_words"]:
        chat_data["settings"]["bad_words"].append(word)
        save_data(data)

    await update.message.reply_text(f"✅ Added badword: {word}")

async def removebadword(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_admin(update, context):
        return

    if not context.args:
        await update.message.reply_text("Usage: /removebadword word")
        return

    word = context.args[0].lower()
    chat_id = update.effective_chat.id

    data = load_data()
    chat_data = get_chat_data(data, chat_id)

    if word in chat_data["settings"]["bad_words"]:
        chat_data["settings"]["bad_words"].remove(word)
        save_data(data)

    await update.message.reply_text(f"✅ Removed badword: {word}")

async def badwords(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    data = load_data()
    chat_data = get_chat_data(data, chat_id)

    words = chat_data["settings"]["bad_words"]
    await update.message.reply_text("🚫 Badwords List:\n" + "\n".join(words))

async def moderation_filter(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return

    chat_id = update.effective_chat.id
    user_id = update.effective_user.id

    data = load_data()
    chat_data = get_chat_data(data, chat_id)
    settings = chat_data["settings"]

    # Admin bypass
    admins = await context.bot.get_chat_administrators(chat_id)
    admin_ids = [a.user.id for a in admins]
    if user_id in admin_ids:
        return

    # Text moderation
    if update.message.text:
        text = update.message.text.lower()

        # Links
        if settings["lock_links"] and re.search(r"(https?://|t\.me/|telegram\.me/|www\.)", text):
            try:
                await update.message.delete()
            except:
                pass
            result = await warn_user(chat_id, user_id, context, "Posting links")
            await context.bot.send_message(chat_id, result)
            return

        # Bad words
        for w in settings["bad_words"]:
            if w in text:
                try:
                    await update.message.delete()
                except:
                    pass
                result = await warn_user(chat_id, user_id, context, f"Bad word: {w}")
                await context.bot.send_message(chat_id, result)
                return

    # GIF lock
    if settings["lock_gif"] and update.message.animation:
        try:
            await update.message.delete()
        except:
            pass
        result = await warn_user(chat_id, user_id, context, "GIF not allowed")
        await context.bot.send_message(chat_id, result)
        return

    # Sticker lock
    if settings["lock_sticker"] and update.message.sticker:
        try:
            await update.message.delete()
        except:
            pass
        result = await warn_user(chat_id, user_id, context, "Sticker not allowed")
        await context.bot.send_message(chat_id, result)
        return

    # Photo lock
    if settings["lock_photo"] and update.message.photo:
        try:
            await update.message.delete()
        except:
            pass
        result = await warn_user(chat_id, user_id, context, "Photo not allowed")
        await context.bot.send_message(chat_id, result)
        return

    # Video lock
    if settings["lock_video"] and update.message.video:
        try:
            await update.message.delete()
        except:
            pass
        result = await warn_user(chat_id, user_id, context, "Video not allowed")
        await context.bot.send_message(chat_id, result)
        return

def main():
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))

    app.add_handler(CommandHandler("warn", warn))
    app.add_handler(CommandHandler("warns", warns))
    app.add_handler(CommandHandler("resetwarn", resetwarn))
    app.add_handler(CommandHandler("setwarnlimit", setwarnlimit))

    app.add_handler(CommandHandler("lock", lock))
    app.add_handler(CommandHandler("unlock", unlock))

    app.add_handler(CommandHandler("addbadword", addbadword))
    app.add_handler(CommandHandler("removebadword", removebadword))
    app.add_handler(CommandHandler("badwords", badwords))

    app.add_handler(MessageHandler(filters.StatusUpdate.NEW_CHAT_MEMBERS, welcome))
    app.add_handler(MessageHandler(filters.ALL & ~filters.COMMAND, moderation_filter))

    print("✅ Bot running...")
    app.run_polling()

if __name__ == "__main__":
    main()
