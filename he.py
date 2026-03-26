import telebot
import requests
import re
import time
import random
import string
import os
import psutil
from telebot import types
from datetime import datetime
from flask import Flask
from threading import Thread

# --- 1. BỘ GIỮ SÓNG ---
app = Flask('')
@app.route('/')
def home(): return "Bot Pháp Sư Online 24/7 đang chạy!"

def run(): app.run(host='0.0.0.0', port=8080)
def keep_alive():
    t = Thread(target=run)
    t.daemon = True
    t.start()

# --- 2. CẤU HÌNH ---
TOKEN = '8649650198:AAG-wtufqQFkg7_nM4z-2Li1rpb5o2bvDEQ'
bot = telebot.TeleBot(TOKEN)
API_MAIL = "https://api.mail.tm"
user_data = {}
history_file = "history_acc.txt"
otp_log_file = "auto_backup_otp.txt" # File tự động sao lưu
config_pass = "minhdeptrai"
start_time = time.time()

def rand_str(length=10):
    return ''.join(random.choices(string.ascii_lowercase + string.digits, k=length))

# --- 3. MENU ---
def main_menu():
    markup = types.InlineKeyboardMarkup(row_width=2)
    btns = [
        types.InlineKeyboardButton("⚡ COMBO TỰ ĐỘNG", callback_data="auto_combo"),
        types.InlineKeyboardButton("📧 Lấy Mail Lẻ", callback_data="get_mail"),
        types.InlineKeyboardButton("🔄 Quét OTP Lẻ", callback_data="get_otp"),
        types.InlineKeyboardButton("📜 Lịch Sử OTP", callback_data="view_history"),
        types.InlineKeyboardButton("📊 System Info", callback_data="sys_info"),
        types.InlineKeyboardButton("📡 Check Ping", callback_data="ping"),
        types.InlineKeyboardButton("🧹 Xóa Lịch Sử", callback_data="clear_history"),
        types.InlineKeyboardButton("🆘 Trợ Giúp", callback_data="help")
    ]
    markup.add(*btns)
    return markup

# --- 4. XỬ LÝ COMBO TỰ ĐỘNG (LẤY + ĐỢI + LƯU) ---
def auto_process_combo(cid):
    bot.send_message(cid, "🧙‍♂️ **Đang đúc Acc & Ngồi canh OTP cho ba...**", parse_mode="Markdown")
    try:
        # Lấy Mail
        res_dom = requests.get(f"{API_MAIL}/domains").json()
        domain = res_dom['hydra:member'][0]['domain']
        email = f"{rand_str()}@{domain}"
        requests.post(f"{API_MAIL}/accounts", json={"address": email, "password": config_pass})
        tk_res = requests.post(f"{API_MAIL}/token", json={"address": email, "password": config_pass}).json()
        token_mail = tk_res['token']
        
        now = datetime.now().strftime("%d/%m %H:%M:%S")
        user_data[cid] = {"email": email, "token": token_mail}
        
        bot.send_message(cid, f"📧 Acc mới: `{email}`\n⌛ **Đang chờ OTP về (tự quét mỗi 5s)...**", parse_mode="Markdown")
        
        # Vòng lặp tự quét trong 60s
        headers = {"Authorization": f"Bearer {token_mail}"}
        for _ in range(12): # 12 lần * 5s = 60s
            time.sleep(5)
            res_msg = requests.get(f"{API_MAIL}/messages", headers=headers).json()
            if res_msg['hydra:member']:
                msg_id = res_msg['hydra:member'][0]['id']
                mail_text = requests.get(f"{API_MAIL}/messages/{msg_id}", headers=headers).json()['text']
                otp = re.findall(r'\d{6}', mail_text)
                if otp:
                    ma_otp = otp[0]
                    # Tự động lưu vào máy
                    with open(otp_log_file, "a", encoding="utf-8") as f:
                        f.write(f"{email}|{config_pass}|{ma_otp} | {now}\n")
                    
                    msg = (
                        f"✅ **CÓ OTP RỒI BA ƠI!**\n\n"
                        f"🔢 OTP (Chạm để copy): `{ma_otp}`\n"
                        f"📋 Acc: `{email}|{config_pass}`\n"
                        f"💾 Đã sao lưu vào file log."
                    )
                    return bot.send_message(cid, msg, parse_mode="Markdown", reply_markup=main_menu())
        
        bot.send_message(cid, "❌ Hết 60s chưa thấy mã. Ba hãy tự bấm Quét OTP lại nha!", reply_markup=main_menu())
    except Exception as e:
        bot.send_message(cid, f"❌ Lỗi Combo: {str(e)}")

# --- 5. CÁC LỆNH VÀ CALLBACK ---
@bot.message_handler(commands=['start', 'menu'])
def send_welcome(message):
    bot.reply_to(message, "🧙‍♂️ **PHÁP SƯ ONLINE 24/7**", reply_markup=main_menu(), parse_mode="Markdown")

@bot.message_handler(commands=['combo'])
def cmd_combo(message):
    Thread(target=auto_process_combo, args=(message.chat.id,)).start()

@bot.message_handler(commands=['tailai'])
def send_backup(message):
    if os.path.exists(otp_log_file):
        with open(otp_log_file, "rb") as f:
            bot.send_document(message.chat.id, f, caption="📜 File sao lưu OTP đây ba!")
    else:
        bot.reply_to(message, "⚠️ Chưa có dữ liệu sao lưu.")

@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):
    cid = call.message.chat.id
    if call.data == "auto_combo":
        Thread(target=auto_process_combo, args=(cid,)).start()
    elif call.data == "sys_info":
        bot.send_message(cid, f"📱 RAM: {psutil.virtual_memory().percent}% | CPU: {psutil.cpu_percent()}%")
    elif call.data == "view_history":
        if os.path.exists(otp_log_file):
            with open(otp_log_file, "r") as f:
                lines = f.readlines()[-10:]
                bot.send_message(cid, f"📜 **10 OTP GẦN NHẤT:**\n\n`{''.join(lines)}`", parse_mode="Markdown")
    # ... (Các tính năng khác giữ nguyên)

if __name__ == "__main__":
    keep_alive()
    print("🚀 BOT COMBO ĐÃ SẴN SÀNG!")
    bot.polling(none_stop=True)
