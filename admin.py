import sqlite3
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup
from telegram.ext import ConversationHandler, MessageHandler, filters, CallbackQueryHandler, CommandHandler
from database import Database

db = Database("db-evos.db")

# Bosqichlar uchun holatlar (States)
ADD_NAME, ADD_PRICE = range(2)


# Admin panel bosh menyusi uchun tugmalar
async def admin_menu(update, context):
    keyboard = [
        [InlineKeyboardButton("➕ Taom qo'shish", callback_data="admin_add_product")],
        [InlineKeyboardButton("📋 Taomlar ro'yxati", callback_data="admin_list_products")],
        [InlineKeyboardButton("📊 Statistika", callback_data="admin_stats")]
    ]
    await update.message.reply_text(
        "🛠 <b>Admin panelga xush kelibsiz!</b>\n\nKerakli amalni tanlang:",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def start_add_product(update, context):
    query = update.callback_query
    await query.answer()
    await query.message.reply_text("🍔 Yangi taom nomini kiriting (masalan: Burger Double):")
    return ADD_NAME


async def receive_product_name(update, context):
    context.user_data["new_prod_name"] = update.message.text
    await update.message.reply_text("💰 Endi taomning narxini kiriting (faqat raqamda, masalan: 35000):")
    return ADD_PRICE


async def receive_product_price(update, context):
    try:
        price = float(update.message.text)
        name = context.user_data["new_prod_name"]

        # Bazaga saqlash
        conn = sqlite3.connect("db-evos.db")
        cur = conn.cursor()
        cur.execute("INSERT INTO products (name_uz, price) VALUES (?, ?)", (name, price))
        conn.commit()
        conn.close()

        await update.message.reply_text(f"✅ Muvaffaqiyatli qo'shildi!\n\n🍔 Nomi: {name}\n💰 Narxi: {price:,.0f} so'm")
    except ValueError:
        await update.message.reply_text("❌ Narx faqat raqamlardan iborat bo'lishi kerak. Qaytadan /admin ni bosing.")

    return ConversationHandler.END


async def cancel_add(update, context):
    await update.message.reply_text("❌ Amal bekor qilindi.")
    return ConversationHandler.END


# Taomlar ro'yxatini ko'rsatish
async def list_products(update, context):
    query = update.callback_query
    await query.answer()

    conn = sqlite3.connect("db-evos.db")
    cur = conn.cursor()
    cur.execute("SELECT id, name_uz, price FROM products")
    products = cur.fetchall()
    conn.close()

    if not products:
        await query.message.reply_text("📋 Hozircha bazada taomlar mavjud emas.")
        return

    text = "📋 <b>Mavjud taomlar ro'yxati:</b>\n\n"
    for p in products:
        p_id, name, price = p
        text += f"🆔 <b>ID: {p_id}</b> | 🍔 {name} — 💰 {price:,.0f} so'm\n"

    await query.message.reply_text(text, parse_mode="HTML")


# Statistika
async def admin_stats(update, context):
    query = update.callback_query
    await query.answer()

    conn = sqlite3.connect("db-evos.db")
    cur = conn.cursor()

    cur.execute("SELECT COUNT(*) FROM users")
    users_count = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*), SUM(total_price) FROM orders")
    order_data = cur.fetchone()
    orders_count = order_data[0] if order_data[0] else 0
    total_revenue = order_data[1] if order_data[1] else 0

    conn.close()

    text = (
        "📊 <b>Bot statistikasi:</b>\n\n"
        f"👤 Jami foydalanuvchilar: <b>{users_count} ta</b>\n"
        f"📦 Jami buyurtmalar: <b>{orders_count} ta</b>\n"
        f"💰 Umumiy tushum: <b>{total_revenue:,.0f} so'm</b>"
    )

    await query.message.reply_text(text, parse_mode="HTML")


# ConversationHandler ni yaratamiz
product_conv_handler = ConversationHandler(
    entry_points=[CallbackQueryHandler(start_add_product, pattern="^admin_add_product$")],
    states={
        ADD_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_product_name)],
        ADD_PRICE: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_product_price)],
    },
    fallbacks=[CommandHandler('cancel', cancel_add)],
    per_message=False
)