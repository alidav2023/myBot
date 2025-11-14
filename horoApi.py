import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
from dotenv import load_dotenv
import logging
import os
import requests

load_dotenv(dotenv_path="venv/.env")

logger = telebot.logger
telebot.logger.setLevel(logging.INFO)

API_TOKEN = os.environ.get("API_TOKEN")

bot = telebot.TeleBot(API_TOKEN)

def get_daily_horoscope(sign, day):
    url = "https://horoscope-app-api.vercel.app/api/v1/get-horoscope/daily"
    params = {"sign": sign, "day": day}
    response = requests.get(url, params)

    return response.json()

user_state = {}  # کلید = chat_id، مقدار = مرحله و اطلاعات
# لیست signs و days
SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
         "Libra", "Scorpio","Sagittarius","Capricorn","Aquarius","Pisces"]

DAYS = ["TODAY", "TOMORROW", "YESTERDAY"]

# ---------- START / HELLO ----------
@bot.message_handler(commands=['start', 'hello'])
def send_welcome(message):
    bot.reply_to(message, "Howdy! Choose a zodiac sign to see your horoscope.")

# ---------- SELECT SIGN ----------
@bot.message_handler(commands=['horoscope'])
def sign_handler(message):
    keyboard = InlineKeyboardMarkup()
    buttons = [InlineKeyboardButton(text=s, callback_data=f"sign_{s}") for s in SIGNS] # به ازای هر ساین داخل لیست تکس رو برابر s  بگیر و callback رو برابر ساین_اس بگیر 
    keyboard.add(*buttons)
    bot.send_message(message.chat.id, "What's your zodiac sign?\nChoose one:", reply_markup=keyboard)
# ---------- HANDLE SIGN ----------
@bot.callback_query_handler(func=lambda c: c.data.startswith("sign_"))
def handle_sign_select(callback):
    chat_id = callback.from_user.id
    sign = callback.data.replace("sign_", "")
    user_state[chat_id] = {"sign": sign}
    bot.answer_callback_query(callback.id, text=f"✅ You selected {sign}!", show_alert=False)
    print(f"[CALLBACK] User: {callback.from_user.username} ({chat_id}) clicked sign: {sign}")
    # بعد از انتخاب sign، دکمه‌های روز را نشان بده
    keyboard = InlineKeyboardMarkup()
    buttons = [InlineKeyboardButton(text=d, callback_data=f"day_{sign}_{d}") for d in DAYS]
    buttons.append(InlineKeyboardButton(text="⬅️ Back", callback_data="back_to_sign"))
    keyboard.add(*buttons)
    bot.send_message(callback.message.chat.id, f"You selected: {sign}\nNow choose a day:", reply_markup=keyboard)

# ---------- HANDLE DAY ----------
@bot.callback_query_handler(func=lambda c: c.data.startswith("day_"))
def handle_day_select(callback):
    chat_id = callback.from_user.id
    _, sign, day = callback.data.split("_")
    user_state[chat_id]["day"] = day # اینجا روز اضافه میشه 
    sign = user_state[chat_id]["sign"] # اینجا ساین دوباره آپ میشه 
    bot.answer_callback_query(callback.id)

    # گرفتن horoscope
    horoscope = get_daily_horoscope(sign, day)  
    data = horoscope["data"]

    message_text = (f'*Horoscope:* {data["horoscope_data"]}\n'
                    f'*Sign:* {sign}\n'
                    f'*Day:* {data["date"]}')

    bot.send_message(callback.message.chat.id, "Here's your horoscope!", parse_mode="Markdown")
    bot.send_message(callback.message.chat.id, message_text, parse_mode="Markdown")
@bot.callback_query_handler(func=lambda c: c.data.startswith("back_"))
def handle_back(callback):
    chat_id = callback.from_user.id
    if callback.data == "back_to_sign":
        # پاک کردن روز انتخاب شده و برگشت به انتخاب sign
        user_state.pop(chat_id, None)
        sign_handler(callback.message)
# ---------- RUN ----------
bot.infinity_polling()