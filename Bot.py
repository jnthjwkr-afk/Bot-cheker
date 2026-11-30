import telebot
from telebot import types
import time
import threading

# تم وضع التوكن الخاص بك هنا
BOT_TOKEN = '9094676162:AAFmcQkm7VCY8EGHfy6B9_ZhYzSXVYJ_H9A'
bot = telebot.TeleBot(BOT_TOKEN)

user_data = {}

def get_main_keyboard():
    markup = types.InlineKeyboardMarkup(row_width=2)
    btn_start = types.InlineKeyboardButton("( بدء عملية الفحص )", callback_data="start_check")
    btn_my_accounts = types.InlineKeyboardButton("( حساباتي )", callback_data="my_accounts")
    btn_add_account = types.InlineKeyboardButton("( اضافة حساب )", callback_data="add_account")
    btn_history = types.InlineKeyboardButton("( عمليات الفحص )", callback_data="history")
    btn_upload = types.InlineKeyboardButton("( رفع ملف )", callback_data="upload_file")
    btn_set_cmd = types.InlineKeyboardButton("( تعيين امر فحص )", callback_data="set_cmd")
    btn_set_delay = types.InlineKeyboardButton("تعيين توقيت", callback_data="set_delay")
    btn_set_neg = types.InlineKeyboardButton("تعيين سلبي", callback_data="set_neg")
    btn_close = types.InlineKeyboardButton("X", callback_data="close")

    markup.add(btn_start)
    markup.add(btn_my_accounts, btn_add_account)
    markup.add(btn_history, btn_upload)
    markup.add(btn_set_cmd)
    markup.add(btn_set_delay, btn_set_neg)
    markup.add(btn_close)
    return markup

@bot.message_handler(commands=['start'])
def send_welcome(message):
    text = (
        "أهلاً بك عزيزي،\n"
        "- تقدر من خلال هذا البوت، اضافة حسابات، وفحص بريفن!\n"
        "- تقدر تتحكم من الاسفل أدناه:\n"
        "--------------------"
    )
    bot.send_message(message.chat.id, text, reply_markup=get_main_keyboard())

@bot.callback_query_handler(func=lambda call: True)
def callback_query(call):
    chat_id = call.message.chat.id
    
    if call.data == "close":
        bot.delete_message(chat_id, call.message.message_id)
        
    elif call.data == "upload_file":
        user_data[chat_id] = {'step': 'waiting_for_file'}
        bot.send_message(chat_id, "قم الآن بإرسال الملف الذي يحتوي على الفيزات..")
        
    elif call.data == "set_cmd":
        user_data[chat_id] = {'step': 'waiting_for_cmd'}
        bot.send_message(chat_id, "أرسلي الامر الذي تريد تعيينه، مثال: `.sa` أو `chk` ..")

    elif call.data == "set_delay":
        user_data[chat_id] = {'step': 'waiting_for_delay'}
        bot.send_message(chat_id, "أرسل التوقيت بالثواني (مثال: 5 يعني 5 ثواني بين كل فيزة).")

    elif call.data == "start_check":
        if chat_id not in user_data or 'file_lines' not in user_data[chat_id]:
            bot.send_message(chat_id, "⚠️ الرجاء رفع ملف الفيزات أولاً!")
            return
            
        lines = user_data[chat_id]['file_lines']
        cmd = user_data[chat_id].get('cmd', 'chk')
        delay = user_data[chat_id].get('delay', 3)
        
        bot.send_message(chat_id, f"⏳ بدء عملية الفحص...\nعدد الفيزات: {len(lines)}\nالأمر: `{cmd}`\nالتوقيت: {delay} ثانية.", parse_mode='Markdown')
        threading.Thread(target=run_check, args=(chat_id, lines, cmd, delay)).start()

    else:
        bot.answer_callback_query(call.id, "هذا الخيار قيد التطوير حالياً.")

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
            bot.reply_to(message, f"✅ تم رفع الملف.. تقدر انك تستخدمة الان.\nتم العثور على {len(lines)} فيزة.")
        except Exception as e:
            bot.reply_to(message, f"❌ حدث خطأ في قراءة الملف: {str(e)}")
    else:
        bot.reply_to(message, "الرجاء الضغط على زر (رفع ملف) أولاً.")

@bot.message_handler(func=lambda message: True)
def handle_text(message):
    chat_id = message.chat.id
    text = message.text
    if chat_id in user_data:
        step = user_data[chat_id].get('step')
        if step == 'waiting_for_cmd':
            clean_cmd = text.replace('.', '')
            user_data[chat_id]['cmd'] = clean_cmd
            user_data[chat_id]['step'] = None
            bot.reply_to(message, f"✅ تم تعيين الأمر: `.{clean_cmd}`", parse_mode='Markdown')
        elif step == 'waiting_for_delay':
            try:
                delay = int(text)
                user_data[chat_id]['delay'] = delay
                user_data[chat_id]['step'] = None
                bot.reply_to(message, f"✅ تم تعيين التوقيت: {delay} ثانية بين كل فيزة.")
            except ValueError:
                bot.reply_to(message, "❌ الرجاء إرسال رقم صحيح (مثال: 3)")

def run_check(chat_id, lines, cmd, delay):
    for i, card in enumerate(lines):
        full_command = f".{cmd} {card}"
        bot.send_message(chat_id, f"📤 إرسال ({i+1}/{len(lines)}):\n`{full_command}`", parse_mode='Markdown')
        time.sleep(delay)
    bot.send_message(chat_id, "✅ انتهت عملية الفحص بالكامل!")

print("البوت يعمل الآن...")
bot.infinity_polling()
