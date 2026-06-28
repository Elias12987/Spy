"""
ربات بازی جاسوس برای تلگرام
نصب: pip install python-telegram-bot==20.7
"""

import random
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, filters, ContextTypes
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ============================
# تنظیمات
# ============================
BOT_TOKEN = "YOUR_BOT_TOKEN_HERE"  # توکن ربات خودت رو اینجا بذار

# ============================
# لیست کلمات بازی
# ============================
WORD_PAIRS = [
    ("سینما", "تئاتر"),
    ("ساحل", "کوه"),
    ("پیتزا", "برگر"),
    ("بستنی", "کیک"),
    ("فوتبال", "بسکتبال"),
    ("هواپیما", "قطار"),
    ("گربه", "سگ"),
    ("قهوه", "چای"),
    ("کتاب", "مجله"),
    ("دریا", "رودخانه"),
]

# ============================
# ذخیره وضعیت بازی‌ها
# ============================
# games[chat_id] = {
#   "status": "waiting" | "playing",
#   "players": {user_id: username},
#   "word": "کلمه اصلی",
#   "spy": user_id,
#   "round": 1
# }
games = {}


# ============================
# دستور /start
# ============================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 سلام! من ربات بازی جاسوس هستم!\n\n"
        "📌 دستورات:\n"
        "/spy - شروع بازی جدید\n"
        "/join - ورود به بازی\n"
        "/startgame - شروع بازی (بعد از اینکه همه وارد شدن)\n"
        "/endgame - پایان بازی\n\n"
        "🎮 نحوه بازی:\n"
        "• همه بازیکنان یه کلمه دریافت می‌کنن\n"
        "• یه نفر جاسوسه و کلمه‌ی دیگه‌ای داره\n"
        "• باید جاسوس رو پیدا کنید!"
    )


# ============================
# دستور /spy - شروع بازی
# ============================
async def spy_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    user = update.effective_user

    if update.effective_chat.type == "private":
        await update.message.reply_text("❌ این دستور فقط در گروه کار می‌کنه!")
        return

    if chat_id in games and games[chat_id]["status"] == "playing":
        await update.message.reply_text("⚠️ یه بازی در حال اجراست! با /endgame اول اون رو تموم کن.")
        return

    games[chat_id] = {
        "status": "waiting",
        "players": {user.id: user.first_name},
        "word": None,
        "spy": None,
        "round": 1
    }

    keyboard = [[InlineKeyboardButton("✋ ورود به بازی", callback_data="join_game")]]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        f"🕵️ *بازی جاسوس شروع شد!*\n\n"
        f"👤 {user.first_name} بازی رو شروع کرد\n\n"
        f"برای ورود به بازی روی دکمه زیر بزن یا /join بنویس\n"
        f"بعد از اینکه همه وارد شدن، با /startgame بازی رو شروع کن\n\n"
        f"👥 بازیکنان ({len(games[chat_id]['players'])}):\n"
        f"• {user.first_name}",
        parse_mode="Markdown",
        reply_markup=reply_markup
    )


# ============================
# دستور /join - ورود به بازی
# ============================
async def join_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    user = update.effective_user
    await handle_join(update, context, chat_id, user)


async def handle_join(update, context, chat_id, user):
    if chat_id not in games:
        await update.effective_message.reply_text("❌ هنوز بازی‌ای شروع نشده! با /spy بازی جدید بساز.")
        return

    game = games[chat_id]

    if game["status"] == "playing":
        await update.effective_message.reply_text("❌ بازی در حال انجامه، نمیتونی وارد بشی!")
        return

    if user.id in game["players"]:
        await update.effective_message.reply_text(f"✅ {user.first_name}، تو قبلاً وارد بازی شدی!")
        return

    game["players"][user.id] = user.first_name

    players_list = "\n".join([f"• {name}" for name in game["players"].values()])

    keyboard = [[InlineKeyboardButton("✋ ورود به بازی", callback_data="join_game")]]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.effective_message.reply_text(
        f"✅ *{user.first_name} وارد بازی شد!*\n\n"
        f"👥 بازیکنان ({len(game['players'])}):\n{players_list}\n\n"
        f"وقتی همه آماده شدن، /startgame بزن",
        parse_mode="Markdown",
        reply_markup=reply_markup
    )


# ============================
# کالبک دکمه ورود
# ============================
async def join_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    chat_id = query.message.chat_id
    user = query.from_user
    await handle_join(update, context, chat_id, user)


# ============================
# دستور /startgame - شروع واقعی بازی
# ============================
async def startgame_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id

    if chat_id not in games:
        await update.message.reply_text("❌ بازی‌ای وجود نداره! با /spy شروع کن.")
        return

    game = games[chat_id]

    if game["status"] == "playing":
        await update.message.reply_text("⚠️ بازی قبلاً شروع شده!")
        return

    if len(game["players"]) < 3:
        await update.message.reply_text("❌ حداقل ۳ نفر باید باشن تا بازی شروع بشه!")
        return

    # انتخاب کلمه و جاسوس
    word_pair = random.choice(WORD_PAIRS)
    main_word = word_pair[0]
    spy_word = word_pair[1]

    spy_id = random.choice(list(game["players"].keys()))

    game["status"] = "playing"
    game["word"] = main_word
    game["spy_word"] = spy_word
    game["spy"] = spy_id

    # ارسال پیام به گروه
    await update.message.reply_text(
        f"🎮 *بازی شروع شد!*\n\n"
        f"👥 {len(game['players'])} بازیکن\n"
        f"🕵️ یه جاسوس بینتونه!\n\n"
        f"📨 کلمه‌ها از طریق پیام خصوصی فرستاده شد\n"
        f"اگه پیام نگرفتی، مطمئن شو ربات رو استارت کردی: @{context.bot.username}\n\n"
        f"🎯 حالا شروع کنید صحبت کنید و جاسوس رو پیدا کنید!",
        parse_mode="Markdown"
    )

    # ارسال کلمه به هر بازیکن
    failed_players = []
    for player_id, player_name in game["players"].items():
        try:
            if player_id == spy_id:
                await context.bot.send_message(
                    chat_id=player_id,
                    text=f"🕵️ *تو جاسوس هستی!*\n\n"
                         f"کلمه تو: *{spy_word}*\n\n"
                         f"سعی کن مچ نشی! 😈",
                    parse_mode="Markdown"
                )
            else:
                await context.bot.send_message(
                    chat_id=player_id,
                    text=f"✅ *تو شهروند هستی!*\n\n"
                         f"کلمه تو: *{main_word}*\n\n"
                         f"جاسوس رو پیدا کن! 🔍",
                    parse_mode="Markdown"
                )
        except Exception as e:
            failed_players.append(player_name)
            logger.error(f"Error sending to {player_id}: {e}")

    if failed_players:
        names = ", ".join(failed_players)
        await update.message.reply_text(
            f"⚠️ نتونستم به این افراد پیام بدم: {names}\n"
            f"لطفاً مطمئن بشن که ربات رو استارت کردن: @{context.bot.username}"
        )


# ============================
# دستور /endgame - پایان بازی و نمایش جاسوس
# ============================
async def endgame_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id

    if chat_id not in games:
        await update.message.reply_text("❌ بازی‌ای در جریان نیست!")
        return

    game = games[chat_id]

    if game["status"] == "waiting":
        del games[chat_id]
        await update.message.reply_text("🚫 بازی لغو شد!")
        return

    spy_name = game["players"].get(game["spy"], "نامشخص")
    players_list = "\n".join([
        f"{'🕵️ ' if pid == game['spy'] else '👤 '}{name}"
        for pid, name in game["players"].items()
    ])

    await update.message.reply_text(
        f"🏁 *بازی تموم شد!*\n\n"
        f"🕵️ جاسوس: *{spy_name}*\n"
        f"📝 کلمه اصلی: *{game['word']}*\n"
        f"🔄 کلمه جاسوس: *{game.get('spy_word', '?')}*\n\n"
        f"👥 بازیکنان:\n{players_list}",
        parse_mode="Markdown"
    )

    del games[chat_id]


# ============================
# دستور /reveal - نمایش جاسوس (فقط برای ادمین)
# ============================
async def reveal_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    user = update.effective_user

    # بررسی ادمین بودن
    member = await context.bot.get_chat_member(chat_id, user.id)
    if member.status not in ["administrator", "creator"]:
        await update.message.reply_text("❌ فقط ادمین می‌تونه این دستور رو بزنه!")
        return

    if chat_id not in games or games[chat_id]["status"] != "playing":
        await update.message.reply_text("❌ بازی‌ای در جریان نیست!")
        return

    game = games[chat_id]
    spy_name = game["players"].get(game["spy"], "نامشخص")

    await update.message.reply_text(
        f"🔐 *اطلاعات مخفی (فقط برای ادمین):*\n\n"
        f"🕵️ جاسوس: {spy_name}\n"
        f"📝 کلمه اصلی: {game['word']}\n"
        f"🔄 کلمه جاسوس: {game.get('spy_word', '?')}",
        parse_mode="Markdown"
    )


# ============================
# اجرای ربات
# ============================
def main():
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("spy", spy_command))
    app.add_handler(CommandHandler("join", join_command))
    app.add_handler(CommandHandler("startgame", startgame_command))
    app.add_handler(CommandHandler("endgame", endgame_command))
    app.add_handler(CommandHandler("reveal", reveal_command))
    app.add_handler(CallbackQueryHandler(join_callback, pattern="^join_game$"))

    logger.info("ربات در حال اجراست...")
    app.run_polling()


if __name__ == "__main__":
    main()
