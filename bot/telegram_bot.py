import os, json, asyncio, aiohttp
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes

# Simple in-memory; replace with Redis in prod
STATE = {}

TASK_CARD = {
    "task_card": {
        "image": "<url_or_omit>",
        "text": "Сделай фото зелёного яблока на столе в портретной ориентации"
    },
    "context": {
        "deadline_utc": "2025-08-31T18:00:00Z",
        "geo_hint": "",
        "extra_rules": ["портретная ориентация"],
        "forbidden": ["скриншот", "фото экрана"],
        "required": []
    }
}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if STATE.get(uid, {}).get("completed"):
        await update.message.reply_text("Задание уже выполнено ✅")
        return
    kb = InlineKeyboardMarkup([[InlineKeyboardButton("Start", callback_data="start_task")]])
    await update.message.reply_text("Нажми Start, чтобы получить задание", reply_markup=kb)

async def on_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    uid = q.from_user.id
    if q.data == "start_task":
        if STATE.get(uid, {}).get("completed"):
            await q.answer("Задание уже выполнено"); return
        STATE.setdefault(uid, {})["await_photo"] = True
        await q.message.reply_text("Присылай фото по заданию: зелёное яблоко на столе (портрет)")
        await q.answer()

async def on_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    st = STATE.get(uid, {})
    if not st.get("await_photo"):
        return
    file = await update.message.photo[-1].get_file()
    file_url = file.file_path
    payload = dict(TASK_CARD)
    payload["user_photo"] = file_url
    async with aiohttp.ClientSession() as sess:
        async with sess.post(os.getenv("VALIDATOR_URL", "http://localhost:8000/validate"), json=payload) as r:
            verdict = await r.json()
    if verdict.get("decision") == "approve":
        STATE[uid]["completed"] = True
        STATE[uid]["await_photo"] = False
        await update.message.reply_text("Одобрено! Кнопка Start больше недоступна ✅")
    else:
        reasons = "\n".join("• "+x for x in verdict.get("reasons", [])[:3]) or "Не соблюдены условия"
        hints = "\n".join("→ "+x for x in verdict.get("hints", [])[:3])
        await update.message.reply_text(f"❌ Не прошло.\n{reasons}\n{hints}")

async def main():
    app = Application.builder().token(os.getenv("BOT_TOKEN")).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(on_cb))
    app.add_handler(MessageHandler(filters.PHOTO, on_photo))
    await app.run_polling()

if __name__ == "__main__":
    asyncio.run(main())
