import asyncio
from telethon import TelegramClient
from telebot import types
import telebot
import threading

# ⚠️ 1. ضع التوكن الخاص بالبوت هنا
BOT_TOKEN = '9094676162:AAFmcQkm7VCY8EGHfy6B9_ZhYzSXVYJ_H9A'
bot = telebot.TeleBot(BOT_TOKEN)

# ⚠️ 2. بيانات حسابك الشخصي (من الصورة)
API_ID = 33844317 
API_HASH = '02264be886eccdf2e0a643cb43c' 

# ⚠️ 3. اسم مستخدم بوت الفحص
TARGET_BOT = '@Kurumichknewbot'

user_data = {}

# --- واجهة البوت ---
def get_main_keyboard():
    markup = types.InlineKeyboardMarkup(row_width=2)
    btn_start = types.InlineKeyboardButton("( بدء عملية الفحص )", callback_data="start_check")
    btn_upload = types.InlineKeyboardButton("( رفع ملف )", callback_data="upload_file")
    btn_set_cmd = types.InlineKeyboardButton("( تعيين امر فحص )", callback_data="set_cmd")
    btn_set_delay = types.InlineKeyboardButton("تعيين توقيت", callback_data="set_delay")
    markup.add(btn_start, btn_upload, btn_set_cmd, btn_set_delay)
    return markup

@bot.message_handler(commands=['start'])
def send_welcome(message):
    bot.send_message(message.chat.id, "أهلاً بك. ارفع الملف، حدد الأمر (مثل ad)، التوقيت (40)، ثم ابدأ.", reply_markup=get_main_keyboard())

@bot.callback_query_handler(func=lambda call: True)
def callback_query(call):
    chat_id = call.message.chat.id
    if call.data == "upload_file":
        user_data[chat_id] = {'step': 'waiting_for_file'}
        bot.send_message(chat_id, "قم الآن بإرسال الملف..")
    elif call.data == "set_cmd":
        user_data[chat_id] = {'step': 'waiting_for_cmd'}
        bot.send_message(chat_id, "أرسل الأمر (مثال: ad أو ba)")
    elif call.data == "set_delay":
        user_data[chat_id] = {'step': 'waiting_for_delay'}
        bot.send_message(chat_id, "أرسل التوقيت بالثواني (مثال: 40)")
    elif call.data == "start_check":
        if chat_id not in user_data or 'file_lines' not in user_data[chat_id]:
            bot.send_message(chat_id, "⚠️ الرجاء رفع ملف الفيزات أولاً!")
            return
        lines = user_data[chat_id]['file_lines']
        cmd = user_data[chat_id].get('cmd', 'ad')
        delay = user_data[chat_id].get('delay', 40)
        bot.send_message(chat_id, f"⏳ بدء الإرسال التلقائي...\nسيقوم حسابك بإرسال الفيزات إلى {TARGET_BOT} كل {delay} ثانية.")
        threading.Thread(target=run_check, args=(chat_id, lines, cmd, delay)).start()

@bot.message_handler(content_types=['document'])
def handle_document(message):
    chat_id = message.chat.id
    if chat_id in user_data and user_data[chat_id].get('step') == 'waiting_for_file':
        try:
            file_info = bot.get_file(message.document.file_id)
            downloaded_file = bot.download_file(file_info.file_path)
            content = downloaded_file.decode('utf-8')
            lines = [line.strip() for line in content.splitlines() if line.strip()]
            user_data[chat_id]['file_lines'] = lines
            user_data[chat_id]['step'] = None
            bot.reply_to(message, f"✅ تم رفع الملف.\nعدد الفيزات: {len(lines)}")
        except Exception as e:
            bot.reply_to(message, f"❌ خطأ: {str(e)}")

@bot.message_handler(func=lambda message: True)
def handle_text(message):
    chat_id = message.chat.id
    text = message.text
    if chat_id in user_data:
        step = user_data[chat_id].get('step')
        if step == 'waiting_for_cmd':
            user_data[chat_id]['cmd'] = text.replace('/', '')
            user_data[chat_id]['step'] = None
            bot.reply_to(message, f"✅ الأمر: /{text}")
        elif step == 'waiting_for_delay':
            try:
                user_data[chat_id]['delay'] = int(text)
                user_data[chat_id]['step'] = None
                bot.reply_to(message, f"✅ التوقيت: {text} ثانية.")
            except ValueError:
                bot.reply_to(message, "❌ أرسل رقم صحيح.")

# --- دالة Telethon (الإرسال التلقائي من حسابك) ---
async def telethon_sender(chat_id, lines, cmd, delay):
    client = TelegramClient('my_session', API_ID, API_HASH)
    await client.start()
    
    try:
        bot.send_message(chat_id, "🔄 تم الاتصال بحسابك الشخصي. جاري الإرسال التلقائي...")
        
        for i, card in enumerate(lines):
            full_command = f"/{cmd} {card}"
            await client.send_message(TARGET_BOT, full_command)
            bot.send_message(chat_id, f"📤 تم إرسال الفيزة {i+1}/{len(lines)} تلقائياً.")
            await asyncio.sleep(delay)
            
        bot.send_message(chat_id, "✅ انتهت جميع الفيزات بنجاح!")
    except Exception as e:
        bot.send_message(chat_id, f"❌ حدث خطأ أثناء الإرسال: {str(e)}")
    finally:
        await client.disconnect()

def run_check(chat_id, lines, cmd, delay):
    asyncio.run(telethon_sender(chat_id, lines, cmd, delay))

# تشغيل البوت
if __name__ == '__main__':
    print("البوت يعمل الآن...")
    bot.infinity_polling()
