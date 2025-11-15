import telebot
import json
from datetime import datetime
from flask import Flask
import threading
import os

# --- Настройки ---
TELEGRAM_TOKEN = "8364026426:AAHToM8JpaUUOCeVXS8pgy2_Glnd0LbJTnc"
OWNER_ID = 1004898287
PORT = int(os.environ.get("PORT", 5000))  # Для Heroku / Render

bot = telebot.TeleBot(TELEGRAM_TOKEN, parse_mode="HTML")

bot_running = True
messages_log = {}
deleted_messages = []

# --- Проверка администратора ---
def is_owner(message):
    return message.from_user.id == OWNER_ID

# --- Форматирование уведомлений ---
def format_message_notification(action, msg_type, content="", caption="", author_name="", message_date=""):
    if action == "deleted": emoji, title = "❌", "Сообщение удалено"
    elif action == "edited": emoji, title = "✏️", "Сообщение изменено"
    elif action == "old": emoji, title = "📜", "Старое сообщение"
    elif action == "new": emoji, title = "🆕", "Новое сообщение"
    else: emoji, title = "", action

    text = f"{emoji} <b>{title}</b>\n\n"
    text += f"👤 <b>Автор:</b> {author_name}\n"
    text += f"🕒 <b>Время:</b> {message_date}\n"
    text += f"📌 <b>Тип:</b> {msg_type}\n\n"

    if msg_type == "text":
        text += f"📝 <b>Текст:</b>\n{content}\n"
    elif msg_type == "photo":
        text += f"📷 Фото"
        if caption: text += f"\n💬 <b>Подпись:</b>\n{caption}\n"
    elif msg_type == "video":
        text += f"🎥 Видео"
        if caption: text += f"\n💬 <b>Подпись:</b>\n{caption}\n"
    elif msg_type == "document":
        text += f"📄 Документ"
        if caption: text += f"\n💬 <b>Подпись:</b>\n{caption}\n"
    elif msg_type == "audio": text += "🎵 Аудио\n"
    elif msg_type == "voice": text += "🎙 Голосовое сообщение\n"
    elif msg_type == "sticker": text += "🛑 Стикер\n"
    elif msg_type == "animation": text += "🎞 Анимация\n"
    elif msg_type == "location": text += f"📍 Локация:\n{content}\n"
    elif msg_type == "contact": text += f"📇 Контакт:\n{content}\n"
    return text

# --- Админская панель ---
@bot.message_handler(commands=['stop_bot'])
def stop_bot(message):
    global bot_running
    if not is_owner(message): return bot.reply_to(message, "❌ У вас нет доступа!")
    bot_running = False
    bot.reply_to(message, "🛑 Бот остановлен (все функции приостановлены)")

@bot.message_handler(commands=['start_bot'])
def start_bot(message):
    global bot_running
    if not is_owner(message): return bot.reply_to(message, "❌ У вас нет доступа!")
    bot_running = True
    bot.reply_to(message, "✅ Бот снова активен!")

@bot.message_handler(commands=['status'])
def status_bot(message):
    if not is_owner(message): return bot.reply_to(message, "❌ У вас нет доступа!")
    state = "🟢 Активен" if bot_running else "🔴 Остановлен"
    bot.reply_to(message, f"Состояние бота: {state}")

# --- Логирование сообщений ---
@bot.business_message_handler(content_types=['text','photo','video','document','audio','voice','sticker','animation','location','contact'])
def handle_message(message):
    if not bot_running: return
    chat_id, msg_id, ctype = message.chat.id, message.message_id, message.content_type

    log_data = {
        "type": ctype,
        "date": str(datetime.fromtimestamp(message.date)),
        "author_name": f"{message.from_user.first_name or ''} {message.from_user.last_name or ''}".strip() +
                       (f" (@{message.from_user.username})" if message.from_user.username else "")
    }

    if ctype == "text": log_data["content"] = message.text
    elif ctype == "photo": log_data["content"] = message.photo[-1].file_id; log_data["caption"] = message.caption or ""
    elif ctype == "video": log_data["content"] = message.video.file_id; log_data["caption"] = message.caption or ""
    elif ctype == "document": log_data["content"] = message.document.file_id; log_data["caption"] = message.caption or ""
    elif ctype == "audio": log_data["content"] = message.audio.file_id
    elif ctype == "voice": log_data["content"] = message.voice.file_id
    elif ctype == "sticker": log_data["content"] = message.sticker.file_id
    elif ctype == "animation": log_data["content"] = message.animation.file_id
    elif ctype == "location": log_data["content"] = f"lat={message.location.latitude}, lon={message.location.longitude}"
    elif ctype == "contact": log_data["content"] = f"{message.contact.first_name} {message.contact.last_name or ''}, tel={message.contact.phone_number}"

    messages_log[(chat_id, msg_id)] = log_data

# --- Flask сервер для Uptime Robot ---
app = Flask(__name__)

@app.route('/')
def home():
    return "Бот работает!"

def run_flask():
    app.run(host="0.0.0.0", port=PORT)

# --- Запуск ---
if __name__ == "__main__":
    threading.Thread(target=run_flask).start()  # Запуск Flask
    print("Бот запущен...")
    bot.polling(none_stop=True)
