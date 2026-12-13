import sqlite3
import os
import admin
import json
from dotenv import load_dotenv

from telegram import LabeledPrice, KeyboardButton, ReplyKeyboardMarkup, WebAppInfo, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler, MessageHandler,
    PreCheckoutQueryHandler, filters
)
from telegram.request import HTTPXRequest

import methods
import globals
from database import Database
from register import check
from messages import message_handler as original_message_handler
from inlines import inline_handler

load_dotenv()

WAITER_SECRET = os.getenv("WAITER_SECRET", "backendchi_admin_19")
ADMIN_ID = int(os.getenv("ADMIN_ID", -1000000000000))
COURIER_ID = int(os.getenv("COURIER_ID", -1003722519401))
TOKEN = os.getenv("BOT_TOKEN")
PAYMENT_PROVIDER_TOKEN = os.getenv("PAYMENT_PROVIDER_TOKEN")
db = Database("db-evos.db")
RESTURANT_PHONE = "+998901234567"
SERVICE_FEE_PERCENT = 10

def setup_database():
    """Bot ishga tushganda ofitsiantlar uchun maxsus jadval yaratadi"""
    conn = sqlite3.connect("db-evos.db")
    conn.execute('''CREATE TABLE IF NOT EXISTS waiters (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chat_id INTEGER UNIQUE,
                    name TEXT,
                    is_active INTEGER DEFAULT 0,
                    last_assigned TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    conn.commit()
    conn.close()

# ================= OFITSIANT RO'YXATDAN O'TISH VA SMENA =================
async def start_handler(update, context):
    # Faqat maxfiy parolni to'g'ri yozganlargina ofitsiant bo'la oladi
    if context.args and context.args[0] == f'waiter_{WAITER_SECRET}':
        user = update.effective_user
        conn = sqlite3.connect("db-evos.db")
        cur = conn.cursor()
        try:
            cur.execute("INSERT OR IGNORE INTO waiters (chat_id, name, is_active) VALUES (?, ?, 0)", (user.id, user.first_name))
            conn.commit()
        except Exception:
            pass
        conn.close()
        await update.message.reply_text("✅ Siz tizimga <b>Ofitsiant</b> sifatida kiritildingiz!\n\nIshni boshlash (smenaga kirish) uchun /shift buyrug'ini bering.", parse_mode="HTML")
        return
    elif context.args and context.args[0] == 'waiter':
        # Noto'g'ri yoki parolsiz uringanlarni qaytarib yuboramiz
        await update.message.reply_text("❌ Kechirasiz, sizda ofitsiant bo'lish uchun huquq yo'q.")
        return
        
    await check(update, context)
async def shift_handler(update, context):
    """Ofitsiantni smenaga kiritish yoki chiqarish"""
    user_id = update.effective_user.id
    conn = sqlite3.connect("db-evos.db")
    cur = conn.cursor()
    cur.execute("SELECT is_active FROM waiters WHERE chat_id = ?", (user_id,))
    row = cur.fetchone()
    if not row:
        await update.message.reply_text("❌ Kechirasiz, siz ofitsiant emassiz. Ro'yxatdan o'tish uchun: https://t.me/SizningBotingiz_bot?start=waiter bosing.")
        conn.close()
        return
    
    new_status = 1 if row[0] == 0 else 0
    cur.execute("UPDATE waiters SET is_active = ? WHERE chat_id = ?", (new_status, user_id))
    conn.commit()
    conn.close()
    
    if new_status == 1:
        await update.message.reply_text("🟢 <b>SMENAGA KIRDINGIZ!</b>\n\nSizga navbat bilan buyurtmalar kelishni boshlaydi.", parse_mode="HTML")
    else:
        await update.message.reply_text("🔴 <b>SMENADAN CHIQDINGIZ!</b>\n\nDam oling, sizga buyurtma kelmaydi.", parse_mode="HTML")

# ================= ASOSIY BUYRUQLAR =================
async def menu_handler(update, context):
    user_tg_id = update.effective_user.id
    db_user = db.get_user_by_chat_id(user_tg_id)
    lang_id = db_user['lang_id'] if db_user else 1

    btn_texts = {1: "🍔 Buyurtma berish", 2: "🍔 Сделать заказ", 3: "🍔 Order"}
    msg_texts = {
        1: "Restoranimizning elektron menyusini ochish uchun quyidagi tugmani bosing:",
        2: "Нажмите кнопку ниже, чтобы открыть электронное меню:",
        3: "Click the button below to open the digital menu:"
    }

    webapp_url = os.getenv("WEBAPP_URL", "https://jasur19052007.github.io/durger-webapp/")
    kb = ReplyKeyboardMarkup([[KeyboardButton(btn_texts[lang_id], web_app=WebAppInfo(url=webapp_url))]], resize_keyboard=True)
    await update.message.reply_text(msg_texts[lang_id], reply_markup=kb)

async def help_handler(update, context):
    user_tg_id = update.effective_user.id
    db_user = db.get_user_by_chat_id(user_tg_id)
    lang_id = db_user['lang_id'] if db_user else 1
    help_texts = {
        1: "🤖 <b>Botdan foydalanish:</b>\n/start — Ishga tushirish\n/menu — Menyu\n/help — Yordam",
        2: "🤖 <b>Помощь:</b>\n/start — Перезапуск\n/menu — Меню\n/help — Помощь",
        3: "🤖 <b>Help:</b>\n/start — Restart\n/menu — Menu\n/help — Help"
    }
    await update.message.reply_text(help_texts[lang_id], parse_mode='HTML')

async def about_handler(update, context):
    await update.message.reply_text("👑 <b>Durger King</b>\n\nMazali burgerlar va tezkor yetkazib berish! 🚀", parse_mode='HTML')

async def contact_handler(update, context):
    phone = update.message.contact.phone_number
    db.update_user_data(update.effective_user.id, "phone_number", phone)
    await check(update, context)

# ================= BUYURTMA TURI VA TO'LOV =================
async def webapp_data_handler(update, context):
    try:
        raw_data = update.message.web_app_data.data
        data = json.loads(raw_data)
        cart_data = data.get("cart", {}) if isinstance(data, dict) and "cart" in data else data

        if not cart_data:
            await update.message.reply_text("Savatchangiz bo'sh.")
            return

        context.user_data["carts"] = cart_data
        keyboard = [
            [InlineKeyboardButton("🛵 Yetkazib berish (Kuryer)", callback_data="type_delivery")],
            [InlineKeyboardButton("🍽 Joyida buyurtma (Zal)", callback_data="type_dinein")]
        ]
        await update.message.reply_text("✅ Tarkib qabul qilindi.\n\n👇 Buyurtma turini tanlang:", reply_markup=InlineKeyboardMarkup(keyboard))
    except Exception as e:
        print(f"WebApp xatosi: {e}")

async def order_type_handler(update, context):
    query = update.callback_query
    await query.answer()
    context.user_data["order_type"] = query.data
    
    keyboard = [
        [InlineKeyboardButton("💵 Naqd pul", callback_data="pay_cash")],
        [InlineKeyboardButton("💳 Onlayn (Payme / Click)", callback_data="pay_online")]
    ]
    await query.edit_message_text("💳 To'lov turini tanlang:", reply_markup=InlineKeyboardMarkup(keyboard))

async def payment_choice_handler(update, context):
    query = update.callback_query
    await query.answer()
    context.user_data["payment_type"] = query.data.replace("pay_", "")
    order_type = context.user_data.get("order_type")
    await query.delete_message()
    
    if order_type == "type_delivery":
        kb = ReplyKeyboardMarkup([[KeyboardButton("📍 Lokatsiyani yuborish", request_location=True)]], resize_keyboard=True, one_time_keyboard=True)
        await context.bot.send_message(update.effective_chat.id, "📍 Kuryer topishi uchun lokatsiyangizni yuboring:", reply_markup=kb)
    else:
        context.user_data["waiting_for"] = "table"
        await context.bot.send_message(update.effective_chat.id, "🪑 Iltimos, o'tirgan stolingiz raqamini yozing (masalan: 34):")

# ================= ZAL UCHUN BUYURTMA YAKUNI (STOL) =================
async def custom_text_handler(update, context):
    print(">>> XABAR KELDI:", update.message.text)
    text = update.message.text
    user_id = update.effective_user.id
    
    # 1. ZAL buyurtmasi uchun stol raqamini kutish
    if context.user_data.get("waiting_for") == "table":
        context.user_data["table_no"] = text
        context.user_data["waiting_for"] = None
        await finalize_dinein_order(update, context)
        return

    state = context.user_data.get("state")
    if state == globals.STATES.get("reg"):
        db_user = db.get_user_by_chat_id(user_id)
        
        # 2. TIL TANLANGANDA DARHOL KEYINGI QADAMGA O'TKAZISH
        if db_user and not db_user.get("lang_id"):
            if text in [globals.BTN_LANG_UZ, globals.BTN_LANG_RU, globals.BTN_LANG_EN]:
                lang_id = 1
                if text == globals.BTN_LANG_RU: lang_id = 2
                elif text == globals.BTN_LANG_EN: lang_id = 3
                
                conn = sqlite3.connect("db-evos.db", timeout=20)
                conn.execute("UPDATE users SET lang_id = ? WHERE chat_id = ?", (lang_id, user_id))
                conn.commit()
                conn.close()
                
                # Jim qolmasligi uchun darhol raqam so'rash qismini ishga tushiramiz
                await check(update, context)
                return

        # 3. RAQAM KUTAYOTGANDA MATN YOZILISHINI TO'SISH
        if db_user and db_user.get("lang_id") and not db_user.get("phone_number"):
            await update.message.reply_text(
                "⚠️ Iltimos, raqamingizni qo'lda yozmang!\n\nPastda chiqqan <b>«📱 Raqamni yuborish»</b> tugmasini bosing.", 
                parse_mode="HTML"
            )
            return

    # 4. Qolgan holatlar (boshqa tugmalar) uchun original handler ishlaydi
    await original_message_handler(update, context)

    # 2. RO'YXATDAN O'TISHDA RAQAM O'RNIGA MATN YOZILISHINI TO'SISH (HIMOYA)
    state = context.user_data.get("state")
    if state == globals.STATES.get("reg"):
        db_user = db.get_user_by_chat_id(user_id)
        # Agar til tanlangan, lekin raqam yo'q bo'lsa va mijoz matn yozsa:
        if db_user and db_user.get("lang_id") and not db_user.get("phone_number"):
            await update.message.reply_text(
                "⚠️ Iltimos, raqamingizni qo'lda yozmang!\n\nPastda chiqqan <b>«📱 Raqamni yuborish»</b> tugmasini bosing.", 
                parse_mode="HTML"
            )
            return # Bu matnni xato saqlab qo'ymasligi uchun shu yerda to'xtatamiz

    # 3. Qolgan barcha to'g'ri matnlarni odatiy handlerga o'tkazamiz
    await original_message_handler(update, context)

async def finalize_dinein_order(update, context):
    user_tg_id = update.effective_user.id
    db_user = db.get_user_by_chat_id(user_tg_id)
    carts = context.user_data.get("carts", {})
    payment_type = context.user_data.get("payment_type", "cash")
    table_no = context.user_data.get("table_no", "Noma'lum")

    total_price = 0
    text = ""
    prices = []
    for prod_id, qty in carts.items():
        product = db.get_product_for_cart(int(prod_id))
        if product:
            price = float(dict(product).get('price', 0))
            prod_name = dict(product).get('name_uz', 'Taom')
            total_price += price * int(qty)
            text += f"{qty} x {prod_name}\n"
            prices.append(LabeledPrice(label=f"{prod_name} x{qty}", amount=int(price * int(qty) * 100)))

    service_fee = int(total_price * (SERVICE_FEE_PERCENT / 100))
    total_price += service_fee
    prices.append(LabeledPrice(label=f"Xizmat haqqi ({SERVICE_FEE_PERCENT}%)", amount=service_fee * 100))
    address_text = f"🍽 Stol: {table_no}"

    if payment_type == "online":
        context.user_data["saved_location"] = address_text
        await context.bot.send_invoice(
            chat_id=update.effective_chat.id, title="Durger King (Zal)",
            description=f"Stol {table_no} to'lovi ({SERVICE_FEE_PERCENT}% xizmat haqqi bilan)",
            payload=f"order_{user_tg_id}", provider_token=PAYMENT_PROVIDER_TOKEN, currency="UZS", prices=prices,
            start_parameter="durger-order", need_name=False, need_phone_number=False, need_shipping_address=False, is_flexible=False
        )
        return

    conn = sqlite3.connect("db-evos.db")
    cur = conn.cursor()
    cur.execute("INSERT INTO orders (user_id, total_price, payment_method, delivery_address) VALUES (?, ?, ?, ?)",
                (db_user['id'], total_price, "Naqd pul", address_text))
    order_id = cur.lastrowid
    conn.commit()
    conn.close()

    if ADMIN_ID and order_id:
        keyboard = [[InlineKeyboardButton("✅ Qabul qilish (Oshxonaga)", callback_data=f"admin_accept_{order_id}")],
                    [InlineKeyboardButton("❌ Bekor qilish", callback_data=f"admin_cancel_{order_id}")]]
        await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=f"🍽 <b>YANGI ZAL BUYURTMASI #{order_id}</b>\n\n👤 Mijoz: {db_user['first_name']}\n🪑 Stol: {table_no}\n📥 Tarkib:\n{text}\n💰 Jami (xizmat haqqi bilan): {total_price:,} so'm",
            parse_mode="HTML", reply_markup=InlineKeyboardMarkup(keyboard)
        )
    context.user_data["carts"] = {}
    await update.message.reply_text("✅ <b>Buyurtmangiz oshxonaga uzatildi!</b>\nTez orada ofitsiant xizmat ko'rsatadi.", parse_mode="HTML")
    await methods.send_main_menu(context, user_tg_id, db_user['lang_id'])

# ================= KURYER UCHUN LOKATSIYA VA ONLAYN TO'LOV YAKUNI =================
async def location_handler(update, context):
    try:
        user_tg_id = update.effective_user.id
        location = update.message.location
        carts = context.user_data.get("carts", {})
        payment_type = context.user_data.get("payment_type", "cash")

        if not carts:
            await update.message.reply_text("Savatchangiz bo'sh. /menu orqali taom tanlang.")
            return
        db_user = db.get_user_by_chat_id(user_tg_id)

        if payment_type == "online":
            context.user_data["saved_location"] = location
            prices = []
            for prod_id, qty in carts.items():
                product = db.get_product_for_cart(int(prod_id))
                if product:
                    price = float(dict(product).get('price', 0))
                    prod_name = dict(product).get('name_uz', 'Taom')
                    prices.append(LabeledPrice(label=f"{prod_name} x{qty}", amount=int(price * int(qty) * 100)))
            prices.append(LabeledPrice(label="Yetkazib berish", amount=100000))

            await context.bot.send_invoice(
                chat_id=update.effective_chat.id, title="Durger King Buyurtmasi", description="Kuryer orqali yetkazish.",
                payload=f"order_{user_tg_id}", provider_token=PAYMENT_PROVIDER_TOKEN, currency="UZS", prices=prices,
                start_parameter="durger-order", need_name=False, need_phone_number=False, need_shipping_address=False, is_flexible=False
            )
            return

        total_price = 0
        text = ""
        for cart, val in carts.items():
            product = db.get_product_for_cart(int(cart))
            if product:
                price = float(dict(product).get('price', 0))
                prod_name = dict(product).get('name_uz', 'Taom')
                total_price += price * int(val)
                text += f"{val} x {prod_name}\n"

        address_text = f"Lokatsiya: {location.latitude}, {location.longitude}"
        conn = sqlite3.connect("db-evos.db")
        cur = conn.cursor()
        cur.execute("INSERT INTO orders (user_id, total_price, payment_method, delivery_address) VALUES (?, ?, ?, ?)",
                    (db_user['id'], total_price, "Naqd pul", address_text))
        order_id = cur.lastrowid
        conn.commit()
        conn.close()

        if ADMIN_ID and order_id:
            keyboard = [[InlineKeyboardButton("✅ Qabul qilish (Oshxonaga)", callback_data=f"admin_accept_{order_id}")],
                        [InlineKeyboardButton("❌ Bekor qilish", callback_data=f"admin_cancel_{order_id}")]]
            await context.bot.send_location(chat_id=ADMIN_ID, latitude=location.latitude, longitude=location.longitude)
            await context.bot.send_message(
                chat_id=ADMIN_ID, text=f"💵 <b>YANGI BUYURTMA (Naqd) #{order_id}</b>\n\n👤 Mijoz: {db_user['first_name']}\n📞 Tel: {db_user['phone_number']}\n📥 Tarkib:\n{text}\n💰 Jami: {total_price:,} so'm",
                parse_mode="HTML", reply_markup=InlineKeyboardMarkup(keyboard)
            )

        context.user_data["carts"] = {}
        await update.message.reply_text("✅ <b>Buyurtmangiz qabul qilindi!</b>", parse_mode="HTML")
        await methods.send_main_menu(context, user_tg_id, db_user['lang_id'])
    except Exception as e:
        print(f"Xato: {e}")

async def precheckout_callback(update, context):
    query = update.pre_checkout_query
    if query.invoice_payload.startswith("order_"): await query.answer(ok=True)
    else: await query.answer(ok=False, error_message="To'lov xatosi.")

async def successful_payment_callback(update, context):
    payment = update.message.successful_payment
    saved_loc = context.user_data.get("saved_location")
    
    if hasattr(saved_loc, 'latitude'):
        address_text = f"Lokatsiya: {saved_loc.latitude}, {saved_loc.longitude}"
        is_dinein = False
    else:
        address_text = str(saved_loc) if saved_loc else "Manzil topilmadi"
        is_dinein = "Stol:" in address_text

    total_sum = payment.total_amount // 100
    user_tg_id = update.message.from_user.id
    order_id = None

    conn = sqlite3.connect("db-evos.db")
    cur = conn.cursor()
    cur.execute("SELECT id FROM users WHERE chat_id = ?", (user_tg_id,))
    u_id = cur.fetchone()[0]
    cur.execute("INSERT INTO orders (user_id, total_price, payment_method, delivery_address) VALUES (?, ?, ?, ?)",
                (u_id, total_sum, "Payme / Click", address_text))
    order_id = cur.lastrowid
    conn.commit()
    conn.close()

    await update.message.reply_text("✅ <b>To'lov muvaffaqiyatli! Buyurtma qabul qilindi.</b>", parse_mode="HTML")

    if ADMIN_ID and order_id:
        keyboard = [[InlineKeyboardButton("✅ Qabul qilish (Oshxonaga)", callback_data=f"admin_accept_{order_id}")],
                    [InlineKeyboardButton("❌ Bekor qilish", callback_data=f"admin_cancel_{order_id}")]]
        
        msg = f"💳 <b>YANGI BUYURTMA (Onlayn) #{order_id}</b>\n\n📍 Manzil/Stol: {address_text}\n💰 Jami: {total_sum:,} so'm"
        if not is_dinein and hasattr(saved_loc, 'latitude'):
            await context.bot.send_location(chat_id=ADMIN_ID, latitude=saved_loc.latitude, longitude=saved_loc.longitude)
        await context.bot.send_message(chat_id=ADMIN_ID, text=msg, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(keyboard))
        
    context.user_data.pop("carts", None)
    context.user_data.pop("saved_location", None)
    context.user_data.pop("payment_type", None)

# ================= ADMIN VA KURYER VA OFITSIANT NAVBATI (ROUND-ROBIN) =================
async def admin_callback_handler(update, context):
    query = update.callback_query
    await query.answer()
    parts = query.data.split("_")
    action = parts[1]
    order_id = int(parts[2])

    # database is locked xatosini oldini olish uchun timeout=20 qo'shildi
    conn = sqlite3.connect("db-evos.db", timeout=20)
    cur = conn.cursor()
    cur.execute("SELECT user_id, total_price, delivery_address FROM orders WHERE id = ?", (order_id,))
    order = cur.fetchone()
    if not order: 
        conn.close()
        return

    user_id, t_price, d_addr = order
    cur.execute("SELECT chat_id FROM users WHERE id = ?", (user_id,))
    client_chat_id = cur.fetchone()[0]
    original_text = query.message.text_html
    reply_markup = None

    is_dinein = "Stol:" in str(d_addr)

    if action == "accept":
        status_text = "✅ Qabul qilindi (Oshxonada)"
        client_msg = f"👨‍🍳 <b>#{order_id} buyurtmangiz</b> tayyorlanmoqda!"
        cur.execute("UPDATE orders SET status = 1 WHERE id = ?", (order_id,))
        
        btn = InlineKeyboardButton("🤵 Ofitsiantga tayyor", callback_data=f"admin_waiter_{order_id}") if is_dinein else InlineKeyboardButton("🛵 Kuryerga berish", callback_data=f"admin_courier_{order_id}")
        reply_markup = InlineKeyboardMarkup([[btn], [InlineKeyboardButton("❌ Bekor qilish", callback_data=f"admin_cancel_{order_id}")]])

    elif action == "courier":
        status_text = "⏳ Kuryerlar guruhiga yo'naltirildi"
        client_msg = "⏳ Kuryer qidirilmoqda..."
        cur.execute("UPDATE orders SET status = 2 WHERE id = ?", (order_id,))
        if COURIER_ID:
            if "Lokatsiya:" in d_addr:
                lat, lon = d_addr.replace("Lokatsiya:", "").split("|")[0].split(",")
                await context.bot.send_location(chat_id=COURIER_ID, latitude=float(lat), longitude=float(lon))
            await context.bot.send_message(chat_id=COURIER_ID, text=f"📦 <b>YETKAZIB BERISH #{order_id}</b>\n\n📍 Manzil: {d_addr}\n💰 Summa: {t_price:,} so'm", parse_mode="HTML", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🙋‍♂️ Men yetkazaman", callback_data=f"courier_accept_{order_id}")]]))
            
    elif action in ["waiter", "reassign"]:
        # AVTOMATIK NAVBAT: Agar reassign bo'lsa, navbatdagi KEYINGI ofitsiantni topadi
        cur.execute("SELECT chat_id, name, id FROM waiters WHERE is_active = 1 ORDER BY last_assigned ASC LIMIT 1")
        waiter = cur.fetchone()
        
        if waiter:
            w_chat_id, w_name, w_id = waiter
            cur.execute("UPDATE waiters SET last_assigned = CURRENT_TIMESTAMP WHERE id = ?", (w_id,))
            cur.execute("UPDATE orders SET status = 2 WHERE id = ?", (order_id,))
            
            status_text = f"✅ {w_name} ofitsiantga yo'naltirildi"
            client_msg = f"⏳ Taom tayyor! Ofitsiant {w_name} olib bormoqda..."
            
            # ADMINGA QUTQARUV TUGMASI QOLDIRILADI
            reply_markup = InlineKeyboardMarkup([
                [InlineKeyboardButton("🔄 Boshqasiga o'tkazish", callback_data=f"admin_reassign_{order_id}")]
            ])
            
            w_keyboard = [[InlineKeyboardButton("✅ Mijozga topshirdim", callback_data=f"waiter_finish_{order_id}")]]
            try:
                await context.bot.send_message(
                    chat_id=w_chat_id, 
                    text=f"🍽 <b>TAYYOR BUYURTMA #{order_id}</b>\n\n🪑 Manzil: {d_addr}\n💰 Summa: {t_price:,} so'm\n\n👇 Taomni mijozga bergach, quyidagi tugmani bosing.",
                    parse_mode="HTML", reply_markup=InlineKeyboardMarkup(w_keyboard)
                )
            except Exception as e:
                print(f"Ofitsiantga xabar yuborishda xato: {e}")
        else:
            status_text = "⚠️ XATO: Smenada (faol) ofitsiantlar yo'q!"
            client_msg = "⏳ Taom tayyor! Ofitsiant kutilmoqda..."
            reply_markup = InlineKeyboardMarkup([
                [InlineKeyboardButton("🔄 Qayta urinib ko'rish", callback_data=f"admin_waiter_{order_id}")]
            ])

    elif action == "cancel":
        status_text = "❌ Bekor qilindi"
        client_msg = f"❌ <b>#{order_id} buyurtmangiz</b> bekor qilindi."
        cur.execute("UPDATE orders SET status = 4 WHERE id = ?", (order_id,))

    conn.commit()
    conn.close()

    clean_text = original_text.split("\n\n📌 <b>Holat:")[0]
    await query.edit_message_text(text=f"{clean_text}\n\n📌 <b>Holat:</b> {status_text}", parse_mode="HTML", reply_markup=reply_markup)
    
    # Mijozga ortiqcha xabar bormasligi uchun faqat birinchi yo'naltirishda xabar beramiz
    if action != "reassign":
        try: await context.bot.send_message(chat_id=client_chat_id, text=client_msg, parse_mode="HTML")
        except: pass

async def courier_callback_handler(update, context):
    query = update.callback_query
    await query.answer()
    parts = query.data.split("_")
    action, order_id = parts[1], int(parts[2])
    name = update.effective_user.first_name

    conn = sqlite3.connect("db-evos.db")
    cur = conn.cursor()
    cur.execute("SELECT chat_id FROM users WHERE id = (SELECT user_id FROM orders WHERE id = ?)", (order_id,))
    client_chat = cur.fetchone()[0]

    original_text = query.message.text_html
    if action == "accept":
        cur.execute("UPDATE orders SET status = 3 WHERE id = ?", (order_id,))
        await query.edit_message_text(text=f"{original_text}\n\n✅ Kuryer {name}", parse_mode="HTML", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("📍 Yetib keldim", callback_data=f"courier_arrived_{order_id}"), InlineKeyboardButton("❌ Qaytarish", callback_data=f"courier_return_{order_id}")]]))
        try: await context.bot.send_message(chat_id=client_chat, text=f"🛵 #{order_id} buyurtma yo'lda (Kuryer: {name})")
        except: pass
    elif action == "arrived":
        await query.edit_message_reply_markup(reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("✅ Topshirdim", callback_data=f"courier_finish_{order_id}")]]))
        try: await context.bot.send_message(chat_id=client_chat, text=f"📍 Kuryer manzilda! Iltimos qabul qilib oling.")
        except: pass
    elif action == "finish":
        cur.execute("UPDATE orders SET status = 5 WHERE id = ?", (order_id,))
        clean = original_text.split("\n\n✅ Kuryer")[0]
        await query.edit_message_text(text=f"{clean}\n\n🎉 Yetkazildi (Kuryer: {name})", parse_mode="HTML")
        try: await context.bot.send_message(chat_id=client_chat, text=f"🍔 #{order_id} yetkazildi. Yoqimli ishtaha!")
        except: pass
    elif action == "return":
        cur.execute("UPDATE orders SET status = 2 WHERE id = ?", (order_id,))
        clean = original_text.split("\n\n✅ Kuryer")[0]
        await query.edit_message_text(text=clean, parse_mode="HTML", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🙋‍♂️ Men yetkazaman", callback_data=f"courier_accept_{order_id}")]]))
    conn.commit()
    conn.close()

async def waiter_callback_handler(update, context):
    query = update.callback_query
    await query.answer()
    parts = query.data.split("_")
    action, order_id = parts[1], int(parts[2])
    name = update.effective_user.first_name

    conn = sqlite3.connect("db-evos.db")
    cur = conn.cursor()
    cur.execute("SELECT chat_id FROM users WHERE id = (SELECT user_id FROM orders WHERE id = ?)", (order_id,))
    client_chat = cur.fetchone()[0]

    original_text = query.message.text_html
    if action == "finish":
        cur.execute("UPDATE orders SET status = 5 WHERE id = ?", (order_id,))
        await query.edit_message_text(text=f"{original_text}\n\n🎉 Mijozga topshirildi! (Ofitsiant: {name})", parse_mode="HTML")
        try: await context.bot.send_message(chat_id=client_chat, text=f"🍽 #{order_id} taomingiz yetkazildi. Yoqimli ishtaha!")
        except: pass
    conn.commit()
    conn.close()

def main():
    setup_database() # Tizim ishlashidan oldin ofitsiantlar jadvalini yaratadi
    
    request = HTTPXRequest(connect_timeout=30.0, read_timeout=30.0, write_timeout=30.0)
    application = Application.builder().token(TOKEN).request(request).build()

    # Admin panel handlerlari
    application.add_handler(CommandHandler('admin', admin.admin_menu))
    application.add_handler(admin.product_conv_handler)
    application.add_handler(CallbackQueryHandler(admin.list_products, pattern="^admin_list_products$"))
    application.add_handler(CallbackQueryHandler(admin.admin_stats, pattern="^admin_stats$"))

    application.add_handler(PreCheckoutQueryHandler(precheckout_callback))
    application.add_handler(MessageHandler(filters.SUCCESSFUL_PAYMENT, successful_payment_callback))
    
    application.add_handler(CommandHandler('start', start_handler))
    application.add_handler(CommandHandler('shift', shift_handler)) # SMENA BUYRUG'I
    application.add_handler(CommandHandler('menu', menu_handler))
    application.add_handler(CommandHandler('help', help_handler))
    application.add_handler(CommandHandler('about', about_handler))

    application.add_handler(MessageHandler(filters.StatusUpdate.WEB_APP_DATA, webapp_data_handler))
    application.add_handler(MessageHandler(filters.CONTACT, contact_handler))
    application.add_handler(MessageHandler(filters.LOCATION, location_handler))

    application.add_handler(CallbackQueryHandler(order_type_handler, pattern="^type_"))
    application.add_handler(CallbackQueryHandler(payment_choice_handler, pattern="^pay_"))
    application.add_handler(CallbackQueryHandler(admin_callback_handler, pattern="^admin_(accept|cancel|waiter|reassign)_"))
    application.add_handler(CallbackQueryHandler(courier_callback_handler, pattern="^courier_"))
    application.add_handler(CallbackQueryHandler(waiter_callback_handler, pattern="^waiter_"))
    
    application.add_handler(CallbackQueryHandler(inline_handler))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, custom_text_handler))

    application.run_polling()

if __name__ == '__main__':
    main()
