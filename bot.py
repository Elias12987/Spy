"""
ربات بازی جاسوس برای تلگرام
نصب: pip install python-telegram-bot==20.7
"""

import random
import logging
from words import get_random_word, get_words_count
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    ContextTypes
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BOT_TOKEN = "YOUR_BOT_TOKEN_HERE"

games = {}


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 سلام! من ربات بازی جاسوس هستم!\n\n"
        f"🎲 بانک کلمات: {get_words_count()} کلمه متنوع\n\n"
        "📌 دستورات:\n"
        "/spy - شروع بازی جدید\n"
        "/join - ورود به بازی\n"
        "/startgame - شروع بازی\n"
        "/endgame - پایان بازی\n\n"
        "🎮 نحوه بازی:\n"
        "• همه بازیکنان یه کلمه دریافت می‌کنن\n"
        "• یه نفر جاسوسه و کلمه‌ای نداره!\n"
        "• باید جاسوس رو پیدا کنید!"
    )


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
    }

    keyboard = [[InlineKeyboardButton("✋ ورود به بازی", callback_data="join_game")]]

    await update.message.reply_text(
        f"🕵️ *بازی جاسوس شروع شد!*\n\n"
        f"👤 {user.first_name} بازی رو شروع کرد\n\n"
        f"برای ورود روی دکمه بزن یا /join بنویس\n"
        f"بعد از اینکه همه وارد شدن، /startgame بزن\n\n"
        f"👥 بازیکنان (1):\n• {user.first_name}",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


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

    await update.effective_message.reply_text(
        f"✅ *{user.first_name} وارد بازی شد!*\n\n"
        f"👥 بازیکنان ({len(game['players'])}):\n{players_list}\n\n"
        f"وقتی همه آماده شدن، /startgame بزن",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def join_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await handle_join(update, context, update.effective_chat.id, update.effective_user)


async def join_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await handle_join(update, context, query.message.chat_id, query.from_user)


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
        await update.message.reply_text("❌ حداقل ۳ نفر باید باشن!")
        return

    main_word = get_random_word()
    spy_id = random.choice(list(game["players"].keys()))

    game["status"] = "playing"
    game["word"] = main_word
    game["spy"] = spy_id

    await update.message.reply_text(
        f"🎮 *بازی شروع شد!*\n\n"
        f"👥 {len(game['players'])} بازیکن\n"
        f"🕵️ یه جاسوس بینتونه!\n\n"
        f"📨 کلمه از طریق پیام خصوصی فرستاده شد\n"
        f"اگه پیام نگرفتی، ربات رو استارت کن: @{context.bot.username}\n\n"
        f"🎯 شروع کنید و جاسوس رو پیدا کنید!",
        parse_mode="Markdown"
    )

    failed_players = []
    for player_id, player_name in game["players"].items():
        try:
            if player_id == spy_id:
                await context.bot.send_message(
                    chat_id=player_id,
                    text=f"🕵️ *تو جاسوس هستی!*\n\n"
                         f"کلمه‌ای نداری!\n"
                         f"از حرف‌های بقیه بفهم کلمه چیه و مچ ندی! 😈",
                    parse_mode="Markdown"
                )
            else:
                await context.bot.send_message(
                    chat_id=player_id,
                    text=f"✅ *تو شهروند هستی!*\n\n"
                         f"🔑 کلمه: *{main_word}*\n\n"
                         f"جاسوس رو پیدا کن! 🔍",
                    parse_mode="Markdown"
                )
        except Exception as e:
            failed_players.append(player_name)
            logger.error(f"Error sending to {player_id}: {e}")

    if failed_players:
        names = ", ".join(failed_players)
        await update.message.reply_text(
            f"⚠️ نتونستم به اینا پیام بدم: {names}\n"
            f"باید ربات رو استارت کنن: @{context.bot.username}"
        )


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
        f"📝 کلمه بازی: *{game['word']}*\n\n"
        f"👥 بازیکنان:\n{players_list}",
        parse_mode="Markdown"
    )

    del games[chat_id]


def main():
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("spy", spy_command))
    app.add_handler(CommandHandler("join", join_command))
    app.add_handler(CommandHandler("startgame", startgame_command))
    app.add_handler(CommandHandler("endgame", endgame_command))
    app.add_handler(CallbackQueryHandler(join_callback, pattern="^join_game$"))

    logger.info("ربات در حال اجراست...")
    app.run_polling()


if __name__ == "__main__":
    main()
