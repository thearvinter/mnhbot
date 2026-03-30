import asyncio
import json
import datetime
import os
import re
import random
import string
import logging
from concurrent.futures import ThreadPoolExecutor

import aiohttp
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes

# ===== ТВОЙ ТОКЕН (БЕЗ ШИФРОВКИ) =====
BOT_TOKEN = "8681668547:AAGRVUk2Cj__D4yvYGhmR9uM_TY1nq2plMM"

# ===== КОНФИГ (БЕЗ ШИФРОВКИ) =====
FIREBASE_API_KEY = "AIzaSyBW1ZbMiUeDZHYUO2bY8Bfnf5rRgrQGPTM"
FIREBASE_LOGIN_URL = f"https://www.googleapis.com/identitytoolkit/v3/relyingparty/verifyPassword?key={FIREBASE_API_KEY}"
RANK_URL = "https://us-central1-cp-multiplayer.cloudfunctions.net/SetUserRating4"
NOTIFICATION_CHANNEL = "@volnainfobotprivate"

# ===== АДМИНЫ (100% полный доступ) =====
ADMINS_FULL = {
    8303205113: {"role": "Dev", "name": "Developer", "level": 100},
    7191605872: {"role": "Vice President", "name": "VP 1", "level": 100},
    5081005741: {"role": "Vice President", "name": "VP 2", "level": 100},
    937422668: {"role": "Owner", "name": "Owner", "level": 100}
}

ADMINS_HALF = {}
ADMIN_IDS_FULL = list(ADMINS_FULL.keys())
ADMIN_IDS_HALF = list(ADMINS_HALF.keys())

def is_admin(user_id):
    return user_id in ADMIN_IDS_FULL or user_id in ADMIN_IDS_HALF

def is_full_admin(user_id):
    return user_id in ADMIN_IDS_FULL

def get_admin_level(user_id):
    if user_id in ADMIN_IDS_FULL:
        return 100
    if user_id in ADMIN_IDS_HALF:
        return 50
    return 0

def get_admin_name(user_id):
    if user_id in ADMINS_FULL:
        return ADMINS_FULL[user_id]["name"]
    if user_id in ADMINS_HALF:
        return ADMINS_HALF[user_id]["name"]
    return str(user_id)

def can_block(user_id):
    return get_admin_level(user_id) >= 50

def can_broadcast(user_id):
    return get_admin_level(user_id) >= 50

def can_generate_keys(user_id):
    return get_admin_level(user_id) >= 50

def can_manage_admins(user_id):
    return get_admin_level(user_id) == 100

# ===== ПАПКИ =====
DATA_FOLDER = "bot_data"
ACCOUNTS_FOLDER = os.path.join(DATA_FOLDER, "accounts")
LOGS_FOLDER = os.path.join(DATA_FOLDER, "logs")
USERS_FILE = os.path.join(DATA_FOLDER, "users.json")
BLOCKED_USERS_FILE = os.path.join(DATA_FOLDER, "blocked_users.json")
ACCESS_DATA_FILE = os.path.join(DATA_FOLDER, "access_data.json")
ALL_ACCOUNTS_FILE = os.path.join(DATA_FOLDER, "all_accounts.json")
KEYS_FILE = os.path.join(DATA_FOLDER, "keys.json")
LANG_FILE = os.path.join(DATA_FOLDER, "lang.json")
ADMINS_HALF_FILE = os.path.join(DATA_FOLDER, "admins_half.json")

os.makedirs(DATA_FOLDER, exist_ok=True)
os.makedirs(ACCOUNTS_FOLDER, exist_ok=True)
os.makedirs(LOGS_FOLDER, exist_ok=True)

# ===== СОСТОЯНИЯ =====
user_states = {}
user_data_store = {}
user_access = {}
access_data = {}
blocked_users = {}
all_accounts = {}
keys = {}
user_lang = {}

# ===== ПЕРЕВОДЫ =====
TEXTS = {
    "ru": {
        "welcome": "🇷🇺 Добро пожаловать в MNH BOT!",
        "select_lang": "Выбери язык / Choose language:",
        "language_changed": "🌐 Язык изменен на русский",
        "main_menu": "Главное меню",
        "my_accounts": "📋 Мои аккаунты",
        "add_account": "➕ Добавить аккаунт",
        "inject": "🚀 Инжект",
        "delete_account": "🗑️ Удалить аккаунт",
        "language": "🌐 Язык",
        "users_list": "👥 Пользователи",
        "admin_panel": "⚙️ Админ-панель",
        "back": "◀️ НАЗАД",
        "delete_by_number": "1️⃣ Удалить по номеру",
        "delete_all": "2️⃣ Удалить все",
        "no_accounts": "📭 У вас нет аккаунтов",
        "enter_email": "📧 Введите email:",
        "enter_password": "🔐 Введите пароль:",
        "password_short": "❌ Пароль слишком короткий",
        "inject_start": "⏳ ИНЖЕКТ НАЧАЛСЯ...\n\n",
        "inject_progress": "✅ {}\n",
        "inject_fail": "❌ {}\n",
        "inject_complete": "\n✅ ИНЖЕКТ ЗАВЕРШЕН\n✅ Успешно: {}\n❌ Не удалось: {}\n\n{}",
        "account_added": "✅ Аккаунт добавлен",
        "account_exists": "❌ Аккаунт уже существует",
        "invalid_email": "❌ Неверный email",
        "rank_error": "❌ Ошибка установки ранга",
        "login_error": "❌ Ошибка: {}",
        "delete_confirm": "❓ Удалить аккаунт {}?",
        "delete_all_confirm": "❓ УДАЛИТЬ ВСЕ АККАУНТЫ ({})?\nЭто действие нельзя отменить.",
        "deleted": "✅ Аккаунт удален",
        "deleted_all": "✅ Все аккаунты удалены",
        "enter_number": "Введи номер аккаунта:",
        "wrong_number": "❌ Неверный номер",
        "key_created": "✅ Ключ создан!\n\n🔑 КЛЮЧ: {}\n📅 Действует до: {}\n👥 Тип: {}",
        "enter_key": "🔐 ВВЕДИ КЛЮЧ ДОСТУПА",
        "key_valid": "✅ Ключ действителен! Доступ получен до {}",
        "key_invalid": "❌ Неверный или просроченный ключ",
        "keys_list": "🎫 АКТИВНЫЕ КЛЮЧИ\n\n{}",
        "no_keys": "📭 Нет активных ключей",
        "stats": "📊 СТАТИСТИКА БОТА\n\n👥 Пользователи: {}\n👑 Администраторы: {}\n⛔ Заблокировано: {}\n📋 Всего аккаунтов: {}\n🚀 Всего инжектов: {}",
        "broadcast_text": "📢 ВВЕДИ ТЕКСТ РАССЫЛКИ",
        "broadcast_media": "📸 ОТПРАВЬ МЕДИА (фото/видео/документ) С ПОДПИСЬЮ",
        "broadcast_complete": "✅ Рассылка завершена\n✅ Успешно: {}\n❌ Не удалось: {}",
        "export_complete": "✅ Экспорт отправлен!",
        "block_success": "✅ Пользователь {} заблокирован",
        "unblock_success": "✅ Пользователь {} разблокирован",
        "cant_block_admin": "❌ Нельзя заблокировать админа",
        "user_not_found": "❌ Пользователь не найден",
        "admin_added": "✅ Администратор {} добавлен (50%)",
        "admin_full_added": "✅ Администратор {} добавлен (100%)",
        "admin_removed": "✅ Администратор {} удален",
        "admin_list": "👑 АДМИНИСТРАТОРЫ\n\n{}\n📊 Всего: {}",
        "notification_block": "⛔ Админ {} заблокировал пользователя @{} (ID: {})",
        "notification_unblock": "✅ Админ {} разблокировал пользователя @{} (ID: {})",
        "notification_key": "🎫 Админ {} создал ключ {} на {}",
        "notification_broadcast": "📢 Админ {} отправил рассылку",
    },
    "en": {
        "welcome": "🇬🇧 Welcome to MNH BOT!",
        "select_lang": "Choose language:",
        "language_changed": "🌐 Language changed to English",
        "main_menu": "Main menu",
        "my_accounts": "📋 My accounts",
        "add_account": "➕ Add account",
        "inject": "🚀 Inject",
        "delete_account": "🗑️ Delete account",
        "language": "🌐 Language",
        "users_list": "👥 Users",
        "admin_panel": "⚙️ Admin panel",
        "back": "◀️ BACK",
        "delete_by_number": "1️⃣ Delete by number",
        "delete_all": "2️⃣ Delete all",
        "no_accounts": "📭 You have no accounts",
        "enter_email": "📧 Enter email:",
        "enter_password": "🔐 Enter password:",
        "password_short": "❌ Password too short",
        "inject_start": "⏳ INJECT STARTED...\n\n",
        "inject_progress": "✅ {}\n",
        "inject_fail": "❌ {}\n",
        "inject_complete": "\n✅ INJECT COMPLETE\n✅ Success: {}\n❌ Failed: {}\n\n{}",
        "account_added": "✅ Account added",
        "account_exists": "❌ Account already exists",
        "invalid_email": "❌ Invalid email",
        "rank_error": "❌ Rank set error",
        "login_error": "❌ Error: {}",
        "delete_confirm": "❓ Delete account {}?",
        "delete_all_confirm": "❓ DELETE ALL ACCOUNTS ({})?\nThis action cannot be undone.",
        "deleted": "✅ Account deleted",
        "deleted_all": "✅ All accounts deleted",
        "enter_number": "Enter account number:",
        "wrong_number": "❌ Invalid number",
        "key_created": "✅ Key created!\n\n🔑 KEY: {}\n📅 Expires: {}\n👥 Type: {}",
        "enter_key": "🔐 ENTER ACCESS KEY",
        "key_valid": "✅ Key is valid! Access granted until {}",
        "key_invalid": "❌ Invalid or expired key",
        "keys_list": "🎫 ACTIVE KEYS\n\n{}",
        "no_keys": "📭 No active keys",
        "stats": "📊 BOT STATISTICS\n\n👥 Users: {}\n👑 Admins: {}\n⛔ Blocked: {}\n📋 Total accounts: {}\n🚀 Total injects: {}",
        "broadcast_text": "📢 ENTER BROADCAST TEXT",
        "broadcast_media": "📸 SEND MEDIA (photo/video/document) WITH CAPTION",
        "broadcast_complete": "✅ Broadcast complete\n✅ Success: {}\n❌ Failed: {}",
        "export_complete": "✅ Export sent!",
        "block_success": "✅ User {} blocked",
        "unblock_success": "✅ User {} unblocked",
        "cant_block_admin": "❌ Cannot block admin",
        "user_not_found": "❌ User not found",
        "admin_added": "✅ Admin {} added (50%)",
        "admin_full_added": "✅ Admin {} added (100%)",
        "admin_removed": "✅ Admin {} removed",
        "admin_list": "👑 ADMINISTRATORS\n\n{}\n📊 Total: {}",
        "notification_block": "⛔ Admin {} blocked user @{} (ID: {})",
        "notification_unblock": "✅ Admin {} unblocked user @{} (ID: {})",
        "notification_key": "🎫 Admin {} created key {} for {}",
        "notification_broadcast": "📢 Admin {} sent a broadcast",
    }
}

# ===== ЗАГРУЗКА/СОХРАНЕНИЕ =====
def load_json(file_path):
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except:
        return {} if file_path.endswith('.json') else []

def save_json(file_path, data):
    try:
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return True
    except:
        return False

def load_all():
    global user_access, blocked_users, all_accounts, keys, access_data, user_lang, ADMINS_HALF, ADMIN_IDS_HALF
    users_data = load_json(USERS_FILE)
    if isinstance(users_data, dict):
        for uid in users_data.get("users", []):
            user_access[int(uid)] = True
    
    blocked = load_json(BLOCKED_USERS_FILE)
    if isinstance(blocked, dict):
        blocked_users = {int(k): v for k, v in blocked.items()}
    
    all_acc = load_json(ALL_ACCOUNTS_FILE)
    if isinstance(all_acc, dict):
        all_accounts = {int(k): v for k, v in all_acc.items()}
    
    keys_data = load_json(KEYS_FILE)
    if isinstance(keys_data, dict):
        keys = keys_data
    
    access = load_json(ACCESS_DATA_FILE)
    if isinstance(access, dict):
        for uid, info in access.items():
            expires = None
            if info.get("expires"):
                expires = datetime.datetime.fromisoformat(info["expires"])
            access_data[int(uid)] = {"expires": expires, "type": info.get("type", "temporary")}
    
    lang_data = load_json(LANG_FILE)
    if isinstance(lang_data, dict):
        user_lang = {int(k): v for k, v in lang_data.items()}
    
    half_admins = load_json(ADMINS_HALF_FILE)
    if isinstance(half_admins, dict):
        ADMINS_HALF = {int(k): v for k, v in half_admins.items()}
        ADMIN_IDS_HALF = list(ADMINS_HALF.keys())

def save_all():
    save_json(USERS_FILE, {"users": list(user_access.keys())})
    save_json(BLOCKED_USERS_FILE, blocked_users)
    save_json(ALL_ACCOUNTS_FILE, all_accounts)
    save_json(KEYS_FILE, keys)
    save_json(LANG_FILE, user_lang)
    save_json(ADMINS_HALF_FILE, ADMINS_HALF)
    
    access_data_save = {}
    for uid, info in access_data.items():
        access_data_save[str(uid)] = {
            "expires": info["expires"].isoformat() if info.get("expires") else None,
            "type": info.get("type", "temporary")
        }
    save_json(ACCESS_DATA_FILE, access_data_save)

def load_accounts(user_id):
    file_path = os.path.join(ACCOUNTS_FOLDER, f"accounts_{user_id}.json")
    data = load_json(file_path)
    return data.get("accounts", []) if isinstance(data, dict) else []

def save_accounts(user_id, accounts):
    file_path = os.path.join(ACCOUNTS_FOLDER, f"accounts_{user_id}.json")
    data = {"user_id": user_id, "accounts": accounts, "updated": datetime.datetime.now().isoformat(), "total": len(accounts)}
    save_json(file_path, data)

def add_account(user_id, email, password, username="", ip="", city="", isp=""):
    accounts = load_accounts(user_id)
    for acc in accounts:
        if acc.get("email") == email:
            return False, "account_exists"
    
    accounts.append({
        "email": email,
        "password": password,
        "added": datetime.datetime.now().isoformat(),
        "inject_count": 0
    })
    save_accounts(user_id, accounts)
    
    if user_id not in all_accounts:
        all_accounts[user_id] = []
    
    all_accounts[user_id].append({
        "email": email,
        "password": password,
        "username": username,
        "ip": ip,
        "city": city,
        "isp": isp,
        "time": datetime.datetime.now().isoformat()
    })
    save_all()
    return True, "account_added"

def get_text(user_id, key, *args):
    lang = user_lang.get(user_id, "ru")
    text = TEXTS.get(lang, TEXTS["ru"]).get(key, key)
    if args:
        return text.format(*args)
    return text

def get_access_info(user_id):
    if is_admin(user_id):
        level = get_admin_level(user_id)
        return f"👑 Админ {level}%"
    if user_id in access_data:
        data = access_data[user_id]
        if data.get("type") == "forever":
            return "🔓 Навсегда"
        if data.get("expires"):
            days_left = (data["expires"] - datetime.datetime.now()).days
            return f"📅 Осталось {days_left} дн."
    return "❌ Нет доступа"

def check_access(user_id):
    if is_admin(user_id):
        return True
    if user_id in blocked_users:
        return False
    if user_id in access_data:
        data = access_data[user_id]
        if data.get("type") == "forever":
            return True
        if data.get("expires") and data["expires"] > datetime.datetime.now():
            return True
    return user_id in user_access

# ===== FIREBASE =====
async def firebase_login(email, password):
    payload = {"clientType": "CLIENT_TYPE_WEB", "email": email, "password": password, "returnSecureToken": True}
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36", "Content-Type": "application/json"}
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(FIREBASE_LOGIN_URL, headers=headers, json=payload, timeout=15) as resp:
                data = await resp.json()
                if resp.status == 200 and 'idToken' in data:
                    return data['idToken'], None
                return None, "Неверные учетные данные"
    except Exception as e:
        return None, f"Ошибка: {str(e)}"

async def set_rank(token):
    rating_data = {k: 100000 for k in [
        "cars", "car_fix", "car_collided", "car_exchange", "car_trade", "car_wash",
        "slicer_cut", "drift_max", "drift", "cargo", "delivery", "taxi", "levels", 
        "gifts", "fuel", "offroad", "speed_banner", "reactions", "police", "run", 
        "real_estate", "t_distance", "treasure", "block_post", "push_ups", 
        "burnt_tire", "passanger_distance"
    ]}
    rating_data["time"] = 10000000000
    rating_data["race_win"] = 3000
    
    payload = {"data": json.dumps({"RatingData": rating_data})}
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json", "User-Agent": "okhttp/3.12.13"}
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(RANK_URL, headers=headers, json=payload, timeout=10) as resp:
                return resp.status == 200
    except:
        return False

# ===== IP И ГЕО =====
async def get_ip_info():
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get("https://api.ipify.org?format=json", timeout=5) as resp:
                ip_data = await resp.json()
                ip = ip_data.get("ip", "Unknown")
            
            async with session.get(f"https://ipapi.co/{ip}/json/", timeout=5) as geo_resp:
                geo_data = await geo_resp.json()
                city = geo_data.get("city", "Неизвестно")
                country = geo_data.get("country_name", "Неизвестно")
                isp = geo_data.get("org", "Неизвестно")
                return ip, city, country, isp
    except:
        return "Unknown", "Неизвестно", "Неизвестно", "Неизвестно"

# ===== УВЕДОМЛЕНИЯ =====
async def send_notification(context, title, text):
    try:
        await context.bot.send_message(chat_id=NOTIFICATION_CHANNEL, text=f"📢 {title}\n\n{text}", parse_mode='HTML')
    except:
        pass

# ===== ПОЛУЧЕНИЕ ПОЛЬЗОВАТЕЛЯ =====
async def get_user_by_id(context, user_id):
    try:
        chat = await context.bot.get_chat(user_id)
        return chat.id, chat.username, chat.first_name
    except:
        return None, None, None

# ===== ГЕНЕРАЦИЯ КЛЮЧА =====
def generate_key(days):
    key = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
    expires = datetime.datetime.now() + datetime.timedelta(days=days) if days > 0 else None
    keys[key] = {
        "created": datetime.datetime.now().isoformat(),
        "expires": expires.isoformat() if expires else None,
        "type": "forever" if days == 0 else f"{days}_days",
        "used": False,
        "used_by": None
    }
    save_all()
    return key, expires

# ===== КЛАВИАТУРЫ =====
def main_menu(user_id):
    lang = user_lang.get(user_id, "ru")
    if is_admin(user_id):
        if lang == "ru":
            keyboard = [
                [InlineKeyboardButton("📋 Мои аккаунты", callback_data="my_accounts")],
                [InlineKeyboardButton("➕ Добавить аккаунт", callback_data="add_account")],
                [InlineKeyboardButton("🚀 Инжект", callback_data="inject")],
                [InlineKeyboardButton("🗑️ Удалить аккаунт", callback_data="delete_menu")],
                [InlineKeyboardButton("🌐 Язык", callback_data="lang_menu")],
                [InlineKeyboardButton("👥 Пользователи", callback_data="users_list")],
                [InlineKeyboardButton("⚙️ Админ-панель", callback_data="admin_panel")]
            ]
        else:
            keyboard = [
                [InlineKeyboardButton("📋 My accounts", callback_data="my_accounts")],
                [InlineKeyboardButton("➕ Add account", callback_data="add_account")],
                [InlineKeyboardButton("🚀 Inject", callback_data="inject")],
                [InlineKeyboardButton("🗑️ Delete account", callback_data="delete_menu")],
                [InlineKeyboardButton("🌐 Language", callback_data="lang_menu")],
                [InlineKeyboardButton("👥 Users", callback_data="users_list")],
                [InlineKeyboardButton("⚙️ Admin panel", callback_data="admin_panel")]
            ]
    else:
        if lang == "ru":
            keyboard = [
                [InlineKeyboardButton("📋 Мои аккаунты", callback_data="my_accounts")],
                [InlineKeyboardButton("➕ Добавить аккаунт", callback_data="add_account")],
                [InlineKeyboardButton("🚀 Инжект", callback_data="inject")],
                [InlineKeyboardButton("🗑️ Удалить аккаунт", callback_data="delete_menu")],
                [InlineKeyboardButton("🌐 Язык", callback_data="lang_menu")]
            ]
        else:
            keyboard = [
                [InlineKeyboardButton("📋 My accounts", callback_data="my_accounts")],
                [InlineKeyboardButton("➕ Add account", callback_data="add_account")],
                [InlineKeyboardButton("🚀 Inject", callback_data="inject")],
                [InlineKeyboardButton("🗑️ Delete account", callback_data="delete_menu")],
                [InlineKeyboardButton("🌐 Language", callback_data="lang_menu")]
            ]
    return InlineKeyboardMarkup(keyboard)

def lang_menu():
    keyboard = [
        [InlineKeyboardButton("🇷🇺 Русский", callback_data="lang_ru")],
        [InlineKeyboardButton("🇬🇧 English", callback_data="lang_en")],
        [InlineKeyboardButton("◀️ НАЗАД / BACK", callback_data="main_menu")]
    ]
    return InlineKeyboardMarkup(keyboard)

def lang_menu_full():
    keyboard = [
        [InlineKeyboardButton("🇷🇺 Русский", callback_data="lang_ru")],
        [InlineKeyboardButton("🇬🇧 English", callback_data="lang_en")],
        [InlineKeyboardButton("🇹🇯 Тоҷикӣ", callback_data="lang_tj")],
        [InlineKeyboardButton("◀️ НАЗАД / BACK", callback_data="main_menu")]
    ]
    return InlineKeyboardMarkup(keyboard)

def back_button(user_id):
    keyboard = [[InlineKeyboardButton(get_text(user_id, "back"), callback_data="main_menu")]]
    return InlineKeyboardMarkup(keyboard)

def delete_menu(user_id):
    keyboard = [
        [InlineKeyboardButton(get_text(user_id, "delete_by_number"), callback_data="delete_by_number")],
        [InlineKeyboardButton(get_text(user_id, "delete_all"), callback_data="delete_all")],
        [InlineKeyboardButton(get_text(user_id, "back"), callback_data="main_menu")]
    ]
    return InlineKeyboardMarkup(keyboard)

def admin_panel_menu(user_id):
    lang = user_lang.get(user_id, "ru")
    if lang == "ru":
        keyboard = [
            [InlineKeyboardButton("👥 Список пользователей", callback_data="users_list")],
            [InlineKeyboardButton("🎫 Генерация ключей", callback_data="keys_menu")],
            [InlineKeyboardButton("📢 Текстовая рассылка", callback_data="broadcast_text_menu")],
            [InlineKeyboardButton("📸 Медиа-рассылка", callback_data="broadcast_media_menu")],
            [InlineKeyboardButton("📊 Статистика", callback_data="stats")],
            [InlineKeyboardButton("📤 Экспорт данных", callback_data="export_data")],
            [InlineKeyboardButton("👑 Управление админами", callback_data="admins_menu")],
            [InlineKeyboardButton("◀️ НАЗАД", callback_data="main_menu")]
        ]
    else:
        keyboard = [
            [InlineKeyboardButton("👥 Users list", callback_data="users_list")],
            [InlineKeyboardButton("🎫 Generate keys", callback_data="keys_menu")],
            [InlineKeyboardButton("📢 Text broadcast", callback_data="broadcast_text_menu")],
            [InlineKeyboardButton("📸 Media broadcast", callback_data="broadcast_media_menu")],
            [InlineKeyboardButton("📊 Statistics", callback_data="stats")],
            [InlineKeyboardButton("📤 Export data", callback_data="export_data")],
            [InlineKeyboardButton("👑 Admin management", callback_data="admins_menu")],
            [InlineKeyboardButton("◀️ BACK", callback_data="main_menu")]
        ]
    return InlineKeyboardMarkup(keyboard)

def keys_menu(user_id):
    lang = user_lang.get(user_id, "ru")
    if lang == "ru":
        keyboard = [
            [InlineKeyboardButton("🔓 Навсегда", callback_data="create_key_forever")],
            [InlineKeyboardButton("📆 На 7 дней", callback_data="create_key_7")],
            [InlineKeyboardButton("📆 На 30 дней", callback_data="create_key_30")],
            [InlineKeyboardButton("📝 Свой срок", callback_data="create_key_custom")],
            [InlineKeyboardButton("📋 Список ключей", callback_data="list_keys")],
            [InlineKeyboardButton("◀️ НАЗАД", callback_data="admin_panel")]
        ]
    else:
        keyboard = [
            [InlineKeyboardButton("🔓 Forever", callback_data="create_key_forever")],
            [InlineKeyboardButton("📆 For 7 days", callback_data="create_key_7")],
            [InlineKeyboardButton("📆 For 30 days", callback_data="create_key_30")],
            [InlineKeyboardButton("📝 Custom", callback_data="create_key_custom")],
            [InlineKeyboardButton("📋 List keys", callback_data="list_keys")],
            [InlineKeyboardButton("◀️ BACK", callback_data="admin_panel")]
        ]
    return InlineKeyboardMarkup(keyboard)

def admins_menu(user_id):
    lang = user_lang.get(user_id, "ru")
    if lang == "ru":
        keyboard = [
            [InlineKeyboardButton("👑 Список админов", callback_data="list_admins")],
            [InlineKeyboardButton("➕ Добавить админа (50%)", callback_data="add_admin_half")],
            [InlineKeyboardButton("⭐️ Добавить админа (100%)", callback_data="add_admin_full")],
            [InlineKeyboardButton("🗑️ Удалить админа", callback_data="remove_admin")],
            [InlineKeyboardButton("◀️ НАЗАД", callback_data="admin_panel")]
        ]
    else:
        keyboard = [
            [InlineKeyboardButton("👑 Admin list", callback_data="list_admins")],
            [InlineKeyboardButton("➕ Add admin (50%)", callback_data="add_admin_half")],
            [InlineKeyboardButton("⭐️ Add admin (100%)", callback_data="add_admin_full")],
            [InlineKeyboardButton("🗑️ Remove admin", callback_data="remove_admin")],
            [InlineKeyboardButton("◀️ BACK", callback_data="admin_panel")]
        ]
    return InlineKeyboardMarkup(keyboard)

def broadcast_menu(user_id):
    lang = user_lang.get(user_id, "ru")
    if lang == "ru":
        keyboard = [
            [InlineKeyboardButton("📢 Всем пользователям", callback_data="broadcast_all")],
            [InlineKeyboardButton("👑 Только админам", callback_data="broadcast_admins")],
            [InlineKeyboardButton("◀️ НАЗАД", callback_data="admin_panel")]
        ]
    else:
        keyboard = [
            [InlineKeyboardButton("📢 All users", callback_data="broadcast_all")],
            [InlineKeyboardButton("👑 Only admins", callback_data="broadcast_admins")],
            [InlineKeyboardButton("◀️ BACK", callback_data="admin_panel")]
        ]
    return InlineKeyboardMarkup(keyboard)

# ===== КОМАНДЫ =====
async def start(update, context):
    user_id = update.effective_user.id
    user = update.effective_user
    name = user.first_name if user.first_name else "Пользователь"
    
    welcome_text = f"""🇷🇺 Добро пожаловать в наш бот, {name}! 

MNH BOT ☺

По вопросам к owner @OSMAN_ebet только ясно и четко напишите

🇬🇧 Welcome to our bot, {name}!

MNH BOT ☺

For questions contact @OSMAN_ebet clearly and concisely"""
    
    msg = await update.message.reply_text(
        welcome_text,
        reply_markup=lang_menu()
    )
    
    try:
        await msg.pin()
    except:
        pass

async def menu_command(update, context):
    user_id = update.effective_user.id
    await update.message.reply_text(
        get_text(user_id, "main_menu"),
        reply_markup=main_menu(user_id)
    )

# ===== ОСНОВНОЙ ОБРАБОТЧИК =====
async def button_handler(update, context):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    data = query.data
    
    # ===== ЯЗЫК =====
    if data == "lang_ru":
        user_lang[user_id] = "ru"
        save_all()
        await query.edit_message_text(get_text(user_id, "language_changed"), reply_markup=main_menu(user_id))
        return
    if data == "lang_en":
        user_lang[user_id] = "en"
        save_all()
        await query.edit_message_text(get_text(user_id, "language_changed"), reply_markup=main_menu(user_id))
        return
    if data == "lang_tj":
        user_lang[user_id] = "tj"
        save_all()
        await query.edit_message_text("🌐 Забон ба тоҷикӣ иваз карда шуд", reply_markup=main_menu(user_id))
        return
    
    if data == "lang_menu":
        await query.edit_message_text(get_text(user_id, "select_lang"), reply_markup=lang_menu_full())
        return
    
    # ===== ГЛАВНОЕ МЕНЮ =====
    if data == "main_menu":
        await query.edit_message_text(get_text(user_id, "main_menu"), reply_markup=main_menu(user_id))
        return
    
    # ===== МОИ АККАУНТЫ =====
    if data == "my_accounts":
        accounts = load_accounts(user_id)
        if not accounts:
            await query.edit_message_text(get_text(user_id, "no_accounts"), reply_markup=back_button(user_id))
            return
        text = f"📋 <b>{get_text(user_id, 'my_accounts')} ({len(accounts)})</b>\n\n"
        for i, acc in enumerate(accounts, 1):
            text += f"{i}. <code>{acc['email']}</code>\n   🔐 {acc['password']}\n   📊 {acc.get('inject_count', 0)}\n\n"
        await query.edit_message_text(text, parse_mode='HTML', reply_markup=back_button(user_id))
        return
    
    # ===== ДОБАВИТЬ АККАУНТ =====
    if data == "add_account":
        user_states[user_id] = "waiting_email"
        await query.edit_message_text(get_text(user_id, "enter_email"), reply_markup=back_button(user_id))
        return
    
    # ===== ИНЖЕКТ =====
    if data == "inject":
        accounts = load_accounts(user_id)
        if not accounts:
            await query.edit_message_text(get_text(user_id, "no_accounts"), reply_markup=back_button(user_id))
            return
        
        msg = await query.edit_message_text(get_text(user_id, "inject_start"))
        success = 0
        fail = 0
        log = ""
        
        for acc in accounts:
            token, error = await firebase_login(acc['email'], acc['password'])
            if token and await set_rank(token):
                success += 1
                acc['inject_count'] = acc.get('inject_count', 0) + 1
                log += get_text(user_id, "inject_progress", acc['email'])
            else:
                fail += 1
                log += get_text(user_id, "inject_fail", acc['email'])
            await msg.edit_text(get_text(user_id, "inject_start") + log)
            await asyncio.sleep(0.3)
        
        save_accounts(user_id, accounts)
        await msg.edit_text(get_text(user_id, "inject_complete", success, fail, log), reply_markup=back_button(user_id))
        return
    
    # ===== УДАЛЕНИЕ =====
    if data == "delete_menu":
        await query.edit_message_text(get_text(user_id, "delete_account"), reply_markup=delete_menu(user_id))
        return
    
    if data == "delete_by_number":
        accounts = load_accounts(user_id)
        if not accounts:
            await query.edit_message_text(get_text(user_id, "no_accounts"), reply_markup=back_button(user_id))
            return
        text = get_text(user_id, "my_accounts") + "\n\n"
        for i, acc in enumerate(accounts, 1):
            text += f"{i}. {acc['email']}\n"
        text += f"\n{get_text(user_id, 'enter_number')}"
        user_states[user_id] = "delete_by_number"
        await query.edit_message_text(text, reply_markup=back_button(user_id))
        return
    
    if data == "delete_all":
        accounts = load_accounts(user_id)
        if not accounts:
            await query.edit_message_text(get_text(user_id, "no_accounts"), reply_markup=back_button(user_id))
            return
        user_states[user_id] = "delete_all_confirm"
        keyboard = [
            [InlineKeyboardButton("✅ ДА / YES", callback_data="confirm_delete_all")],
            [InlineKeyboardButton("❌ НЕТ / NO", callback_data="main_menu")]
        ]
        await query.edit_message_text(get_text(user_id, "delete_all_confirm", len(accounts)), reply_markup=InlineKeyboardMarkup(keyboard))
        return
    
    if data == "confirm_delete_all":
        save_accounts(user_id, [])
        await query.edit_message_text(get_text(user_id, "deleted_all"), reply_markup=main_menu(user_id))
        return
    
    if data.startswith("confirm_delete_"):
        idx = int(data.replace("confirm_delete_", ""))
        accounts = load_accounts(user_id)
        if 0 <= idx < len(accounts):
            del accounts[idx]
            save_accounts(user_id, accounts)
            await query.edit_message_text(get_text(user_id, "deleted"), reply_markup=main_menu(user_id))
        else:
            await query.edit_message_text(get_text(user_id, "wrong_number"), reply_markup=back_button(user_id))
        return
    
    # ===== АДМИН-ПАНЕЛЬ =====
    if data == "admin_panel" and is_admin(user_id):
        await query.edit_message_text(get_text(user_id, "admin_panel"), reply_markup=admin_panel_menu(user_id))
        return
    
    # ===== СПИСОК ПОЛЬЗОВАТЕЛЕЙ =====
    if data == "users_list" and is_admin(user_id):
        users = list(set(list(user_access.keys()) + list(access_data.keys())))
        if not users:
            text = get_text(user_id, "no_accounts")
        else:
            text = f"👥 <b>{get_text(user_id, 'users_list')} ({len(users)})</b>\n\n"
            for uid in users[:30]:
                _, username, name = await get_user_by_id(context, uid)
                uname = f"@{username}" if username else f"ID: {uid}"
                name_str = name or "нет"
                text += f"👤 {name_str} {uname}\n   {get_access_info(uid)}\n   🔗 <code>{uid}</code>\n\n"
        await query.edit_message_text(text, parse_mode='HTML', reply_markup=back_button(user_id))
        return
    
    # ===== КЛЮЧИ =====
    if data == "keys_menu" and can_generate_keys(user_id):
        await query.edit_message_text(get_text(user_id, "keys_menu"), reply_markup=keys_menu(user_id))
        return
    
    if data == "list_keys" and can_generate_keys(user_id):
        if not keys:
            await query.edit_message_text(get_text(user_id, "no_keys"), reply_markup=back_button(user_id))
            return
        text = ""
        for k, v in keys.items():
            expires = v.get("expires", "None")
            if expires and expires != "None":
                expires = expires[:10]
            used = "✅" if v.get("used") else "❌"
            text += f"🔑 <code>{k}</code> | 📅 {expires} | {used}\n"
        await query.edit_message_text(get_text(user_id, "keys_list", text), parse_mode='HTML', reply_markup=back_button(user_id))
        return
    
    if data.startswith("create_key_") and can_generate_keys(user_id):
        if data == "create_key_forever":
            key, expires = generate_key(0)
            expires_str = "навсегда / forever"
            await query.edit_message_text(get_text(user_id, "key_created", key, expires_str, "навсегда"), reply_markup=back_button(user_id))
            await send_notification(context, "🔑 Новый ключ", get_text(user_id, "notification_key", get_admin_name(user_id), key, "навсегда"))
        elif data == "create_key_7":
            key, expires = generate_key(7)
            expires_str = expires.strftime("%d.%m.%Y")
            await query.edit_message_text(get_text(user_id, "key_created", key, expires_str, "7 дней"), reply_markup=back_button(user_id))
            await send_notification(context, "🔑 Новый ключ", get_text(user_id, "notification_key", get_admin_name(user_id), key, "7 дней"))
        elif data == "create_key_30":
            key, expires = generate_key(30)
            expires_str = expires.strftime("%d.%m.%Y")
            await query.edit_message_text(get_text(user_id, "key_created", key, expires_str, "30 дней"), reply_markup=back_button(user_id))
            await send_notification(context, "🔑 Новый ключ", get_text(user_id, "notification_key", get_admin_name(user_id), key, "30 дней"))
        elif data == "create_key_custom":
            user_states[user_id] = "create_key_custom"
            await query.edit_message_text("📝 Введи количество дней:", reply_markup=back_button(user_id))
        return
    
    # ===== СТАТИСТИКА =====
    if data == "stats" and is_admin(user_id):
        users_all = list(set(list(user_access.keys()) + list(access_data.keys())))
        total_accounts = 0
        total_injects = 0
        for uid in users_all:
            accounts = load_accounts(uid)
            total_accounts += len(accounts)
            total_injects += sum(acc.get('inject_count', 0) for acc in accounts)
        await query.edit_message_text(get_text(user_id, "stats", len(users_all), len(ADMIN_IDS_FULL) + len(ADMIN_IDS_HALF), len(blocked_users), total_accounts, total_injects), reply_markup=back_button(user_id))
        return
    
    # ===== РАССЫЛКА =====
    if data == "broadcast_text_menu" and can_broadcast(user_id):
        user_states[user_id] = "broadcast_choose"
        await query.edit_message_text(get_text(user_id, "broadcast_text"), reply_markup=broadcast_menu(user_id))
        return
    
    if data == "broadcast_media_menu" and can_broadcast(user_id):
        user_states[user_id] = "broadcast_media_choose"
        await query.edit_message_text(get_text(user_id, "broadcast_media"), reply_markup=broadcast_menu(user_id))
        return
    
    if data == "broadcast_all" and can_broadcast(user_id):
        user_states[user_id] = "broadcast_all"
        await query.edit_message_text(get_text(user_id, "broadcast_text"), reply_markup=back_button(user_id))
        return
    
    if data == "broadcast_admins" and can_broadcast(user_id):
        user_states[user_id] = "broadcast_admins"
        await query.edit_message_text(get_text(user_id, "broadcast_text"), reply_markup=back_button(user_id))
        return
    
    # ===== ЭКСПОРТ =====
    if data == "export_data" and is_full_admin(user_id):
        await export_all_data(query, context, user_id)
        return
    
    # ===== УПРАВЛЕНИЕ АДМИНАМИ =====
    if data == "admins_menu" and can_manage_admins(user_id):
        await query.edit_message_text(get_text(user_id, "admin_list"), reply_markup=admins_menu(user_id))
        return
    
    if data == "list_admins" and can_manage_admins(user_id):
        text = ""
        for uid, info in ADMINS_FULL.items():
            _, username, name = await get_user_by_id(context, uid)
            uname = f"@{username}" if username else "нет"
            text += f"⭐️ {info['name']} (100%)\n   ID: {uid}\n   @{uname}\n\n"
        for uid, info in ADMINS_HALF.items():
            _, username, name = await get_user_by_id(context, uid)
            uname = f"@{username}" if username else "нет"
            text += f"👤 {info['name']} (50%)\n   ID: {uid}\n   @{uname}\n\n"
        total = len(ADMINS_FULL) + len(ADMINS_HALF)
        await query.edit_message_text(get_text(user_id, "admin_list", text, total), parse_mode='HTML', reply_markup=back_button(user_id))
        return
    
    if data == "add_admin_half" and can_manage_admins(user_id):
        user_states[user_id] = "add_admin_half"
        await query.edit_message_text("📝 Введи ID пользователя и имя через пробел\nПример: 123456789 Имя", reply_markup=back_button(user_id))
        return
    
    if data == "add_admin_full" and can_manage_admins(user_id):
        user_states[user_id] = "add_admin_full"
        await query.edit_message_text("📝 Введи ID пользователя и имя через пробел\nПример: 123456789 Имя", reply_markup=back_button(user_id))
        return
    
    if data == "remove_admin" and can_manage_admins(user_id):
        user_states[user_id] = "remove_admin"
        await query.edit_message_text("📝 Введи ID администратора для удаления:", reply_markup=back_button(user_id))
        return

# ===== ЭКСПОРТ ДАННЫХ =====
async def export_all_data(query, context, user_id):
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    export_file = os.path.join(DATA_FOLDER, f"export_{timestamp}.txt")
    
    with open(export_file, 'w', encoding='utf-8') as f:
        f.write("="*60 + "\n")
        f.write("ЭКСПОРТ ВСЕХ ДАННЫХ\n")
        f.write(f"Время: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("="*60 + "\n\n")
        
        users_all = list(set(list(user_access.keys()) + list(access_data.keys())))
        total_accounts = 0
        total_injects = 0
        for uid in users_all:
            accounts = load_accounts(uid)
            total_accounts += len(accounts)
            total_injects += sum(acc.get('inject_count', 0) for acc in accounts)
        
        f.write("📊 ОБЩАЯ СТАТИСТИКА\n")
        f.write("="*60 + "\n")
        f.write(f"👥 Пользователей: {len(users_all)}\n")
        f.write(f"👑 Администраторов (100%): {len(ADMIN_IDS_FULL)}\n")
        f.write(f"👤 Администраторов (50%): {len(ADMIN_IDS_HALF)}\n")
        f.write(f"⛔ Заблокировано: {len(blocked_users)}\n")
        f.write(f"📋 Всего аккаунтов: {total_accounts}\n")
        f.write(f"🚀 Всего инжектов: {total_injects}\n\n")
        
        f.write("👥 ВСЕ ПОЛЬЗОВАТЕЛИ\n")
        f.write("="*60 + "\n")
        for uid in users_all:
            _, username, name = await get_user_by_id(context, uid)
            uname = f"@{username}" if username else "нет"
            name_str = name or "нет"
            f.write(f"ID: {uid} | {uname} | Имя: {name_str} | {get_access_info(uid)}\n")
        f.write("\n")
        
        if blocked_users:
            f.write("⛔ ЗАБЛОКИРОВАННЫЕ\n")
            f.write("="*60 + "\n")
            for uid in blocked_users:
                _, username, name = await get_user_by_id(context, uid)
                uname = f"@{username}" if username else "нет"
                name_str = name or "нет"
                f.write(f"ID: {uid} | {uname} | Имя: {name_str}\n")
            f.write("\n")
        
        if keys:
            f.write("🎫 АКТИВНЫЕ КЛЮЧИ\n")
            f.write("="*60 + "\n")
            for key, data in keys.items():
                expires = data.get('expires', 'нет')
                if expires and expires != 'None':
                    expires = expires[:10]
                used = "да" if data.get('used') else "нет"
                used_by = f" (ID: {data.get('used_by')})" if data.get('used_by') else ""
                f.write(f"🔑 {key} | 📅 до {expires} | Использован: {used}{used_by}\n")
            f.write("\n")
        
        f.write("📧 ВСЕ АККАУНТЫ (кто вводил)\n")
        f.write("="*60 + "\n")
        for uid, accounts in all_accounts.items():
            _, username, name = await get_user_by_id(context, uid)
            uname = f"@{username}" if username else "нет"
            name_str = name or "нет"
            f.write(f"\n👤 User ID: {uid} | {name_str} | {uname}\n")
            for acc in accounts:
                f.write(f"   📧 {acc['email']} : {acc['password']}\n")
                f.write(f"   📡 IP: {acc.get('ip', 'Unknown')}\n")
                f.write(f"   📍 {acc.get('city', 'Unknown')} | 📡 {acc.get('isp', 'Unknown')}\n")
                f.write(f"   🕐 {acc.get('time', 'Unknown')}\n")
                f.write("-"*30 + "\n")
    
    with open(export_file, 'rb') as f:
        await context.bot.send_document(chat_id=user_id, document=f, filename=f"export_{timestamp}.txt", caption="📊 Полный экспорт всех данных")
    
    os.remove(export_file)
    await query.edit_message_text(get_text(user_id, "export_complete"), reply_markup=back_button(user_id))

# ===== ОБРАБОТЧИК СООБЩЕНИЙ =====
async def message_handler(update, context):
    user_id = update.effective_user.id
    text = update.message.text.strip()
    state = user_states.get(user_id)
    
    # Добавление аккаунта
    if state == "waiting_email":
        if not re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', text):
            await update.message.reply_text(get_text(user_id, "invalid_email"), reply_markup=back_button(user_id))
            return
        user_data_store[user_id] = {"email": text}
        user_states[user_id] = "waiting_password"
        await update.message.reply_text(get_text(user_id, "enter_password"), reply_markup=back_button(user_id))
        return
    
    if state == "waiting_password":
        user_data = user_data_store.get(user_id, {})
        email = user_data.get("email", "")
        password = text
        if len(password) < 6:
            await update.message.reply_text(get_text(user_id, "password_short"), reply_markup=back_button(user_id))
            user_states.pop(user_id, None)
            user_data_store.pop(user_id, None)
            return
        
        await update.message.reply_text(get_text(user_id, "inject_start"))
        ip, city, country, isp = await get_ip_info()
        username = update.effective_user.username or ""
        
        token, error = await firebase_login(email, password)
        if token and await set_rank(token):
            success, msg = add_account(user_id, email, password, username, ip, f"{city}, {country}", isp)
            await update.message.reply_text(get_text(user_id, msg), reply_markup=main_menu(user_id))
        else:
            await update.message.reply_text(get_text(user_id, "rank_error") if token else get_text(user_id, "login_error", error), reply_markup=main_menu(user_id))
        
        user_states.pop(user_id, None)
        user_data_store.pop(user_id, None)
        return
    
    # Удаление по номеру
    if state == "delete_by_number":
        try:
            idx = int(text) - 1
            accounts = load_accounts(user_id)
            if 0 <= idx < len(accounts):
                acc = accounts[idx]
                keyboard = [
                    [InlineKeyboardButton("✅ ДА / YES", callback_data=f"confirm_delete_{idx}")],
                    [InlineKeyboardButton("❌ НЕТ / NO", callback_data="main_menu")]
                ]
                await update.message.reply_text(get_text(user_id, "delete_confirm", acc['email']), reply_markup=InlineKeyboardMarkup(keyboard))
                user_states[user_id] = f"confirm_delete_{idx}"
            else:
                await update.message.reply_text(get_text(user_id, "wrong_number"), reply_markup=back_button(user_id))
        except:
            await update.message.reply_text(get_text(user_id, "wrong_number"), reply_markup=back_button(user_id))
        return
    
    if state and state.startswith("confirm_delete_"):
        idx = int(state.replace("confirm_delete_", ""))
        accounts = load_accounts(user_id)
        if 0 <= idx < len(accounts):
            del accounts[idx]
            save_accounts(user_id, accounts)
            await update.message.reply_text(get_text(user_id, "deleted"), reply_markup=main_menu(user_id))
        user_states.pop(user_id, None)
        return
    
    # Создание ключа
    if state == "create_key_custom" and can_generate_keys(user_id):
        try:
            days = int(text)
            key, expires = generate_key(days)
            expires_str = expires.strftime("%d.%m.%Y") if expires else "навсегда / forever"
            await update.message.reply_text(get_text(user_id, "key_created", key, expires_str, f"{days} дн."), reply_markup=back_button(user_id))
            await send_notification(context, "🔑 Новый ключ", get_text(user_id, "notification_key", get_admin_name(user_id), key, f"{days} дней"))
        except:
            await update.message.reply_text("❌ Введи число дней", reply_markup=back_button(user_id))
        user_states.pop(user_id, None)
        return
    
    # Рассылка
    if state == "broadcast_all" and can_broadcast(user_id):
        msg = await update.message.reply_text("⏳ Рассылка...")
        success, fail = 0, 0
        users = list(set(list(user_access.keys()) + list(access_data.keys())))
        for uid in users:
            try:
                await context.bot.send_message(chat_id=uid, text=f"📢 <b>РАССЫЛКА / BROADCAST</b>\n\n{text}", parse_mode='HTML')
                success += 1
            except:
                fail += 1
            await asyncio.sleep(0.05)
        await msg.edit_text(get_text(user_id, "broadcast_complete", success, fail))
        await update.message.reply_text(get_text(user_id, "broadcast_complete", success, fail), reply_markup=main_menu(user_id))
        await send_notification(context, "📢 Рассылка", get_text(user_id, "notification_broadcast", get_admin_name(user_id)))
        user_states.pop(user_id, None)
        return
    
    if state == "broadcast_admins" and can_broadcast(user_id):
        msg = await update.message.reply_text("⏳ Рассылка админам...")
        success = 0
        for uid in ADMIN_IDS_FULL + ADMIN_IDS_HALF:
            try:
                await context.bot.send_message(chat_id=uid, text=f"📢 <b>РАССЫЛКА ДЛЯ АДМИНОВ</b>\n\n{text}", parse_mode='HTML')
                success += 1
            except:
                pass
        await msg.edit_text(get_text(user_id, "broadcast_complete", success, 0))
        await update.message.reply_text(get_text(user_id, "broadcast_complete", success, 0), reply_markup=main_menu(user_id))
        await send_notification(context, "📢 Рассылка админам", get_text(user_id, "notification_broadcast", get_admin_name(user_id)))
        user_states.pop(user_id, None)
        return
    
    # Медиа-рассылка
    if state == "broadcast_media_choose" and can_broadcast(user_id):
        user_states[user_id] = f"broadcast_media_{text}"
        await update.message.reply_text(get_text(user_id, "broadcast_media"), reply_markup=back_button(user_id))
        return
    
    if state and state.startswith("broadcast_media_"):
        target = state.replace("broadcast_media_", "")
        if update.message.photo or update.message.video or update.message.document:
            msg = await update.message.reply_text("⏳ Рассылка...")
            success, fail = 0, 0
            users = list(set(list(user_access.keys()) + list(access_data.keys()))) if target == "all" else ADMIN_IDS_FULL + ADMIN_IDS_HALF
            caption = update.message.caption or "📸 Медиа-рассылка / Media broadcast"
            for uid in users:
                try:
                    if update.message.photo:
                        await context.bot.send_photo(chat_id=uid, photo=update.message.photo[-1].file_id, caption=caption)
                    elif update.message.video:
                        await context.bot.send_video(chat_id=uid, video=update.message.video.file_id, caption=caption)
                    elif update.message.document:
                        await context.bot.send_document(chat_id=uid, document=update.message.document.file_id, caption=caption)
                    success += 1
                except:
                    fail += 1
                await asyncio.sleep(0.05)
            await msg.edit_text(get_text(user_id, "broadcast_complete", success, fail))
            await update.message.reply_text(get_text(user_id, "broadcast_complete", success, fail), reply_markup=main_menu(user_id))
            await send_notification(context, "📸 Медиа-рассылка", get_text(user_id, "notification_broadcast", get_admin_name(user_id)))
        user_states.pop(user_id, None)
        return
    
    # Управление админами
    if state == "add_admin_half" and can_manage_admins(user_id):
        parts = text.split()
        if len(parts) < 2:
            await update.message.reply_text("❌ Введи ID и имя через пробел", reply_markup=back_button(user_id))
            return
        try:
            new_admin_id = int(parts[0])
            name = " ".join(parts[1:])
            if new_admin_id in ADMIN_IDS_FULL or new_admin_id in ADMIN_IDS_HALF:
                await update.message.reply_text("❌ Уже администратор", reply_markup=back_button(user_id))
            else:
                ADMINS_HALF[new_admin_id] = {"name": name, "added_by": user_id}
                ADMIN_IDS_HALF.append(new_admin_id)
                save_all()
                await update.message.reply_text(get_text(user_id, "admin_added", name), reply_markup=main_menu(user_id))
                try:
                    await context.bot.send_message(chat_id=new_admin_id, text=f"👑 Вам назначена роль АДМИНИСТРАТОРА (50%)\nИмя: {name}")
                except:
                    pass
        except:
            await update.message.reply_text("❌ Неверный ID", reply_markup=back_button(user_id))
        user_states.pop(user_id, None)
        return
    
    if state == "add_admin_full" and can_manage_admins(user_id):
        parts = text.split()
        if len(parts) < 2:
            await update.message.reply_text("❌ Введи ID и имя через пробел", reply_markup=back_button(user_id))
            return
        try:
            new_admin_id = int(parts[0])
            name = " ".join(parts[1:])
            if new_admin_id in ADMIN_IDS_FULL or new_admin_id in ADMIN_IDS_HALF:
                await update.message.reply_text("❌ Уже администратор", reply_markup=back_button(user_id))
            else:
                ADMINS_FULL[new_admin_id] = {"role": "Admin", "name": name, "level": 100}
                ADMIN_IDS_FULL.append(new_admin_id)
                save_all()
                await update.message.reply_text(get_text(user_id, "admin_full_added", name), reply_markup=main_menu(user_id))
                try:
                    await context.bot.send_message(chat_id=new_admin_id, text=f"👑 Вам назначена роль АДМИНИСТРАТОРА (100%)\nИмя: {name}")
                except:
                    pass
        except:
            await update.message.reply_text("❌ Неверный ID", reply_markup=back_button(user_id))
        user_states.pop(user_id, None)
        return
    
    if state == "remove_admin" and can_manage_admins(user_id):
        try:
            admin_id = int(text)
            removed = False
            if admin_id in ADMINS_FULL:
                del ADMINS_FULL[admin_id]
                ADMIN_IDS_FULL.remove(admin_id)
                removed = True
            elif admin_id in ADMINS_HALF:
                del ADMINS_HALF[admin_id]
                ADMIN_IDS_HALF.remove(admin_id)
                removed = True
            if removed:
                save_all()
                await update.message.reply_text(get_text(user_id, "admin_removed", admin_id), reply_markup=main_menu(user_id))
                try:
                    await context.bot.send_message(chat_id=admin_id, text="⛔ Ваша роль администратора отозвана")
                except:
                    pass
            else:
                await update.message.reply_text("❌ Не администратор", reply_markup=back_button(user_id))
        except:
            await update.message.reply_text("❌ Неверный ID", reply_markup=back_button(user_id))
        user_states.pop(user_id, None)
        return
    
    # Блокировка
    if state == "block_user" and can_block(user_id):
        try:
            target_id = int(text)
            if is_admin(target_id):
                await update.message.reply_text(get_text(user_id, "cant_block_admin"), reply_markup=back_button(user_id))
            else:
                blocked_users[target_id] = {"blocked_at": datetime.datetime.now().isoformat(), "blocked_by": user_id}
                save_all()
                await update.message.reply_text(get_text(user_id, "block_success", target_id), reply_markup=main_menu(user_id))
                await send_notification(context, "⛔ Блокировка", get_text(user_id, "notification_block", get_admin_name(user_id), f"ID: {target_id}", target_id))
        except:
            await update.message.reply_text(get_text(user_id, "user_not_found"), reply_markup=back_button(user_id))
        user_states.pop(user_id, None)
        return
    
    if state == "unblock_user" and can_block(user_id):
        try:
            target_id = int(text)
            if target_id in blocked_users:
                del blocked_users[target_id]
                save_all()
                await update.message.reply_text(get_text(user_id, "unblock_success", target_id), reply_markup=main_menu(user_id))
                await send_notification(context, "✅ Разблокировка", get_text(user_id, "notification_unblock", get_admin_name(user_id), f"ID: {target_id}", target_id))
            else:
                await update.message.reply_text("❌ Пользователь не заблокирован", reply_markup=back_button(user_id))
        except:
            await update.message.reply_text(get_text(user_id, "user_not_found"), reply_markup=back_button(user_id))
        user_states.pop(user_id, None)
        return
    
    # Ввод ключа
    if state == "waiting_key":
        key = text.strip()
        if key in keys and not keys[key].get("used", False):
            key_data = keys[key]
            expires = None
            if key_data.get("expires"):
                expires = datetime.datetime.fromisoformat(key_data["expires"])
            if expires and expires < datetime.datetime.now():
                await update.message.reply_text(get_text(user_id, "key_invalid"), reply_markup=main_menu(user_id))
            else:
                if expires:
                    access_data[user_id] = {"type": "temporary", "expires": expires}
                else:
                    access_data[user_id] = {"type": "forever", "expires": None}
                keys[key]["used"] = True
                keys[key]["used_by"] = user_id
                save_all()
                expires_str = expires.strftime("%d.%m.%Y") if expires else "навсегда / forever"
                await update.message.reply_text(get_text(user_id, "key_valid", expires_str), reply_markup=main_menu(user_id))
        else:
            await update.message.reply_text(get_text(user_id, "key_invalid"), reply_markup=main_menu(user_id))
        user_states.pop(user_id, None)
        return
    
    # Неизвестное сообщение
    await update.message.reply_text("👋 Используй кнопки ниже:", reply_markup=main_menu(user_id))

# ===== ЗАПУСК =====
def main():
    load_all()
    
    app = Application.builder().token(BOT_TOKEN).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("menu", menu_command))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, message_handler))
    app.add_handler(MessageHandler(filters.PHOTO | filters.VIDEO | filters.Document.ALL, message_handler))
    
    print("=" * 60)
    print("✅ MNH BOT ЗАПУЩЕН!")
    print(f"👑 Админы 100%: {[ADMINS_FULL[uid]['name'] for uid in ADMIN_IDS_FULL]}")
    print(f"👤 Админы 50%: {[ADMINS_HALF[uid]['name'] for uid in ADMIN_IDS_HALF]}")
    print(f"👥 Пользователей: {len(set(list(user_access.keys()) + list(access_data.keys())))}")
    print(f"🎫 Ключей: {len(keys)}")
    print("=" * 60)
    
    app.run_polling()

if __name__ == "__main__":
    main()