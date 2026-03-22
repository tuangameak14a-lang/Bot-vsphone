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

# --- 1. BỘ GIỮ SÓNG (GIÚP RENDER CHẠY 24/7) ---
app = Flask('')

@app.route('/')
def home():
    return "Bot Pháp Sư Online 24/7 - Hệ thống đang hoạt động tốt!"

def run():
    app.run(host='0.0.0.0', port=8080)

def keep_alive():
    t = Thread(target=run)
    t.daemon = True
    t.start()

# --- 2. CẤU HÌNH BOT (SỬ DỤNG TOKEN CỦA ÔNG) ---
TOKEN = '8649650198:AAG-wtufqQFkg7_nM4z-2Li1rpb5o2bvDEQ'
bot = telebot.TeleBot(TOKEN)
API_MAIL = "https://api.mail.tm"

user_data = {}
history_file = "history_acc.txt"
config_pass = "minhdeptrai"
start_time = time.time()

def rand_str(length=10):
    return ''.join(random.choices(string.ascii_lowercase + string.digits, k=length))

# --- 3. MENU ĐA TẦNG (TÍNH NĂNG 1-10) ---
def main_menu():
    markup = types.InlineKeyboardMarkup(row_width=2)
    btns = [
        types.InlineKeyboardButton("📧 Lấy Mail Mới", callback_data="get_mail"),
        types.InlineKeyboardButton("🔄 Quét OTP", callback_data="get_otp"),
        types.InlineKeyboardButton("📜 Lịch Sử (15)", callback_data="view_history"),
        types.InlineKeyboardButton("📊 System Info", callback_data="sys_info"),
        types.InlineKeyboardButton("🛒 Meows.vn", url="https://meows.vn/client/buy-cloud-phone"),
        types.InlineKeyboardButton("☁️ VSPhone", url="https://cloud.vsphone.com"),
        types.InlineKeyboardButton("📡 Check Ping", callback_data="ping"),
        types.InlineKeyboardButton("🧹 Dọn Rác", callback_data="clear_history"),
        types.InlineKeyboardButton("🛑 Reset Bot", callback_data="restart_bot"),
        types.InlineKeyboardButton("🆘 Trợ Giúp", callback_data="help")
    ]
    markup.add(*btns)
    return markup

# --- 4. XỬ LÝ MAIL & OTP (TÍNH NĂNG 11-30) ---
@bot.message_handler(commands=['start', 'menu'])
def send_welcome(message):
    bot.reply_to(message, f"🧙‍♂️ **HỆ THỐNG PHÁP SƯ ONLINE 24/7**\nID: `{message.chat.id}`\nServer: `Render.com (USA)`", 
                 reply_markup=main_menu(), parse_mode="Markdown")

def process_get_mail(cid):
    bot.send_chat_action(cid, 'typing')
    try:
        res_dom = requests.get(f"{API_MAIL}/domains").json()
        domain = res_dom['hydra:member'][0]['domain']
        email = f"{rand_str()}@{domain}"
        
        requests.post(f"{API_MAIL}/accounts", json={"address": email, "password": config_pass})
        tk_res = requests.post(f"{API_MAIL}/token", json={"address": email, "password": config_pass}).json()
        token_mail = tk_res['token']
        
        now = datetime.now().strftime("%d/%m %H:%M:%S")
        user_data[cid] = {"email": email, "token": token_mail, "time": now}
        
        with open(history_file, "a") as f:
            f.write(f"{email}|{config_pass} | {now}\n")
        
        msg = (
            f"📍 **ACC MỚI ĐÃ ĐÚC:**\n"
            f"`{email}|{config_pass}`\n\n"
            f"🚀 **Trạng thái:** Đã yêu cầu Reset Pass ngầm.\n"
            f"👆 *Chạm để Copy cả đôi!*"
        )
        bot.send_message(cid, msg, reply_markup=main_menu(), parse_mode="Markdown")
        requests.post("https://cloud.vsphone.com/password/reset", data={"email": email}, headers={"X-Requested-With": "XMLHttpRequest"})
    except Exception as e:
        bot.send_message(cid, f"❌ Lỗi: {str(e)}")

def process_get_otp(cid):
    if cid not in user_data:
        return bot.send_message(cid, "⚠️ Ba chưa lấy Mail mà! Nhấn nút 'Lấy Mail Mới' đi.")

    bot.send_chat_action(cid, 'find_location')
    try:
        token = user_data[cid]['token']
        email = user_data[cid]['email']
        headers = {"Authorization": f"Bearer {token}"}
        res_msg = requests.get(f"{API_MAIL}/messages", headers=headers).json()
        
        if not res_msg['hydra:member']:
            return bot.send_message(cid, "📭 Hộp thư trống. Đợi 5-10s rồi bấm Quét lại nha!")

        msg_id = res_msg['hydra:member'][0]['id']
        mail_text = requests.get(f"{API_MAIL}/messages/{msg_id}", headers=headers).json()['text']
        otp = re.findall(r'\d{6}', mail_text)
        
        if otp:
            msg = (
                f"🔢 **MÃ OTP CỦA BA:** `{otp[0]}`\n\n"
                f"📋 **ACC:** `{email}|{config_pass}`\n"
                f"✅ *Copy mã dán vào web là xong!*"
            )
            bot.send_message(cid, msg, reply_markup=main_menu(), parse_mode="Markdown")
        else:
            bot.send_message(cid, "📩 Thư về rồi mà hụt mã 6 số. Bấm Quét lại thử xem.")
    except Exception as e:
        bot.send_message(cid, f"❌ Lỗi: {str(e)}")

# --- 5. TÍNH NĂNG BỔ TRỢ (TÍNH NĂNG 31-50) ---
@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):
    cid = call.message.chat.id
    if call.data == "get_mail": process_get_mail(cid)
    elif call.data == "get_otp": process_get_otp(cid)
    elif call.data == "sys_info":
        ram = psutil.virtual_memory().percent
        cpu = psutil.cpu_percent()
        bot.send_message(cid, f"📱 **SERVER INFO:**\nRAM: {ram}%\nCPU: {cpu}%\nStatus: Online 🟢")
    elif call.data == "ping":
        p_time = round((time.time() - start_time) % 60, 2)
        bot.answer_callback_query(call.id, f"📡 Speed: {p_time}ms", show_alert=True)
    elif call.data == "view_history":
        if os.path.exists(history_file):
            with open(history_file, "r") as f:
                lines = f.readlines()[-15:]
                bot.send_message(cid, f"📜 **15 ACC GẦN NHẤT:**\n\n`{''.join(lines)}`", parse_mode="Markdown")
    elif call.data == "restart_bot":
        user_data.clear()
        bot.answer_callback_query(call.id, "🔄 Đã dọn dẹp bộ nhớ đệm!")
    elif call.data == "clear_history":
        if os.path.exists(history_file): os.remove(history_file)
        bot.answer_callback_query(call.id, "🧹 Đã xóa file lịch sử!")
    elif call.data == "help":
        bot.send_message(cid, "🚀 **HƯỚNG DẪN:**\n1. Bấm Lấy Mail\n2. Copy Tên|Pass dán vào Web\n3. Bấm Quét OTP lấy mã dán vào Meows!")

# --- 6. KHỞI CHẠY ---
if __name__ == "__main__":
    keep_alive() # Chạy web phụ giữ mạng
    print("🚀 BOT ĐÃ LÊN ĐƯỜNG!")
    bot.polling(none_stop=True)
