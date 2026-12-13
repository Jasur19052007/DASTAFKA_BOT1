import sqlite3
import methods
from register import check, check_data_decorator
from database import Database, get_user_orders
import globals
from telegram import KeyboardButton, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, ReplyKeyboardRemove

db = Database("db-evos.db")


async def message_handler(update, context):
    message = update.message.text
    user = update.message.from_user
    state = context.user_data.get("state", 0)
    db_user = db.get_user_by_chat_id(user.id)

    # 1. "Buyurtmalarim" tugmasi
    if message and ("Buyurtmalarim" in message or "orders" in message.lower() or "заказы" in message.lower()):
        orders = get_user_orders(db_user['id'])
        if orders:
            orders_text = ""
            for o in orders[:5]: 
                order_dict = dict(o) if not isinstance(o, dict) else o
                order_id = order_dict.get('id', 'N/A')
                total_price = order_dict.get('total_price', 0)
                pay_method = order_dict.get('payment_method', "Karta (Test)")
                date_time = order_dict.get('created_at', "Yaqinda")

                orders_text += (
                    f"🧾 <b>Buyurtma #{order_id}</b>\n"
                    f"💰 <b>Summa:</b> {total_price:,} so'm\n"
                    f"💳 <b>To'lov turi:</b> {pay_method}\n"
                    f"🕒 <b>Vaqti:</b> {date_time}\n"
                    f"-------------------------\n"
                )

            await update.message.reply_text(
                text=f"<b>Mijoz ma'lumotlari:</b>\n"
                     f"👤 <b>Ism:</b> {db_user['first_name']} {db_user['last_name'] or ''}\n"
                     f"📞 <b>Tel:</b> {db_user['phone_number']}\n\n"
                     f"📥 <b>Buyurtmalar tarixi:</b>\n\n"
                     f"{orders_text}",
                parse_mode='HTML'
            )
        else:
            await update.message.reply_text(text=globals.NO_ZAKAZ[db_user['lang_id']])
        return

    # 2. "Biz haqimizda" tugmasi
    if message and ("Biz haqimizda" in message or "О нас" in message or "About us" in message):
        await update.message.reply_text(
            text=globals.ABOUT_COMPANY[db_user['lang_id']],
            parse_mode="HTML"
        )
        return

    # 3. "Sozlamalar" tugmasi
    if message and ("Sozlamalar" in message or "Настройки" in message or "Settings" in message):
        buttons = [
            [KeyboardButton(text=globals.BTN_LANG_UZ), KeyboardButton(text=globals.BTN_LANG_RU), KeyboardButton(text=globals.BTN_LANG_EN)]
        ]
        await update.message.reply_text(
            text=globals.CHOOSE_LANG,
            reply_markup=ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)
        )
        context.user_data["state"] = globals.STATES.get("settings", 3)
        return

    # 4. Ro'yxatdan o'tish (Til tanlash)
    if state == 0 or state == globals.STATES.get("reg", 1):
        if not db_user.get("lang_id"):
            lang_id = None
            if message == globals.BTN_LANG_UZ: lang_id = 1
            elif message == globals.BTN_LANG_RU: lang_id = 2
            elif message == globals.BTN_LANG_EN: lang_id = 3
            else:
                await update.message.reply_text(text=globals.TEXT_LANG_WARNING)
                return
            
            # Xato berayotgan funksiya o'rniga to'g'ridan-to'g'ri yozamiz
            conn = sqlite3.connect("db-evos.db", timeout=20)
            conn.execute("UPDATE users SET lang_id = ? WHERE chat_id = ?", (lang_id, user.id))
            conn.commit()
            conn.close()

            await check(update, context) # Darhol raqam so'rashga yuboradi
            return

        elif not db_user.get("phone_number"):
            phone = update.message.contact.phone_number if update.message.contact else None
            if phone:
                conn = sqlite3.connect("db-evos.db", timeout=20)
                conn.execute("UPDATE users SET phone_number = ? WHERE chat_id = ?", (phone, user.id))
                conn.commit()
                conn.close()
                await check(update, context)
            else:
                await update.message.reply_text("Iltimos, pastdagi tugmani bosib raqamingizni yuboring.")
            return

    # 5. Sozlamalardan tilni o'zgartirish
    elif state == globals.STATES.get("settings", 3):
        lang_id = None
        if message == globals.BTN_LANG_UZ: lang_id = 1
        elif message == globals.BTN_LANG_RU: lang_id = 2
        elif message == globals.BTN_LANG_EN: lang_id = 3
        else:
            await update.message.reply_text(text=globals.TEXT_LANG_WARNING)
            return
            
        conn = sqlite3.connect("db-evos.db", timeout=20)
        conn.execute("UPDATE users SET lang_id = ? WHERE chat_id = ?", (lang_id, user.id))
        conn.commit()
        conn.close()

        context.user_data["state"] = globals.STATES.get("menu", 2)
        await methods.send_main_menu(context, user.id, lang_id)
        return

    # 6. Asosiy menyu buyurtma tugmasi
    elif state == globals.STATES.get("menu", 2):
        if hasattr(globals, 'BTN_ORDER') and message in globals.BTN_ORDER.values():
            from main import menu_handler
            await menu_handler(update, context)
            return
