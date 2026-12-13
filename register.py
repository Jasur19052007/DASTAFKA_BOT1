import sqlite3
from telegram import KeyboardButton, ReplyKeyboardMarkup, ReplyKeyboardRemove
from database import Database
import globals
import methods

db = Database("db-evos.db")

async def check(update, context):
    user = update.effective_user
    db_user = db.get_user_by_chat_id(user.id)

    # 1. Yangi foydalanuvchi kirganda
    if not db_user:
        db.create_user(user.id)
        # Ism va familiyani xatosiz sqlite3 orqali saqlaymiz
        conn = sqlite3.connect("db-evos.db", timeout=20)
        cur = conn.cursor()
        cur.execute("UPDATE users SET first_name = ?, last_name = ? WHERE chat_id = ?", 
                    (user.first_name, user.last_name or "", user.id))
        conn.commit()
        conn.close()
        
        db_user = db.get_user_by_chat_id(user.id)
        
        buttons = [
            [KeyboardButton(text=globals.BTN_LANG_UZ), KeyboardButton(text=globals.BTN_LANG_RU), KeyboardButton(text=globals.BTN_LANG_EN)]
        ]
        await update.message.reply_text(text=globals.WELCOME_TEXT)
        await update.message.reply_text(
            text=globals.CHOOSE_LANG,
            reply_markup=ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)
        )
        context.user_data["state"] = globals.STATES["reg"]
        return

    # 2. Eski bazadagi ismsiz qolgan foydalanuvchilarni to'g'rilash
    if not db_user["first_name"]:
        conn = sqlite3.connect("db-evos.db", timeout=20)
        cur = conn.cursor()
        cur.execute("UPDATE users SET first_name = ?, last_name = ? WHERE chat_id = ?", 
                    (user.first_name, user.last_name or "", user.id))
        conn.commit()
        conn.close()
        db_user = db.get_user_by_chat_id(user.id)

    # 3. Til va raqam tekshiruvi
    if not db_user["lang_id"]:
        buttons = [
            [KeyboardButton(text=globals.BTN_LANG_UZ), KeyboardButton(text=globals.BTN_LANG_RU), KeyboardButton(text=globals.BTN_LANG_EN)]
        ]
        await update.message.reply_text(
            text=globals.CHOOSE_LANG,
            reply_markup=ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)
        )
        context.user_data["state"] = globals.STATES["reg"]
        return

    elif not db_user["phone_number"]:
        buttons = [
            [KeyboardButton(text=globals.BTN_SEND_CONTACT[db_user["lang_id"]], request_contact=True)]
        ]
        await update.message.reply_text(
            text=globals.TEXT_ENTER_CONTACT[db_user["lang_id"]],
            reply_markup=ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)
        )
        context.user_data["state"] = globals.STATES["reg"]
        return

    else:
        await methods.send_main_menu(context, user.id, db_user["lang_id"])
        context.user_data["state"] = globals.STATES["menu"]


def check_data_decorator(func):
    async def inner(update, context):
        if not update.message:
            return await func(update, context)

        user = update.effective_user
        db_user = db.get_user_by_chat_id(user.id)
        state = context.user_data.get("state", 0)

        if state != globals.STATES["reg"]:
            if not db_user or not db_user["lang_id"] or not db_user["phone_number"]:
                await check(update, context)
                return False
        return await func(update, context)
    return inner
