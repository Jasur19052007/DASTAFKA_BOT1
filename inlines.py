from telegram import InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton
import methods
from database import Database
import globals

db = Database("db-evos.db")


async def inline_handler(update, context):
    query = update.callback_query
    await query.answer()  # Tugma aylanib qotib qolmasligi uchun muhim
    
    data_sp = str(query.data).split("_")
    db_user = db.get_user_by_chat_id(query.message.chat_id)
    lang_id = db_user["lang_id"] if db_user else 1

    # 1. Kategoriya bo'yicha navigatsiya
    if data_sp[0] == "category":
        if data_sp[1] == "product":
            if data_sp[2] == "back":
                await query.message.delete()
                cat_id = int(data_sp[3])
                products = db.get_products_by_category(category_id=cat_id)
                buttons = methods.send_product_buttons(products=products, lang_id=lang_id)

                clicked_btn = db.get_category_parent(cat_id)
                if clicked_btn and clicked_btn['parent_id']:
                    buttons.append([InlineKeyboardButton(text="⬅️ Back", callback_data=f"category_back_{clicked_btn['parent_id']}")])
                else:
                    buttons.append([InlineKeyboardButton(text="⬅️ Back", callback_data="category_back")])

                await query.message.reply_text(
                    text=globals.TEXT_ORDER[lang_id],
                    reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
                )

            else:
                # Mahsulot sonini savatga qo'shish (category_product_{id}_{count})
                if len(data_sp) == 4:
                    await query.message.delete()
                    prod_id = str(data_sp[2])
                    count = int(data_sp[3])

                    carts = context.user_data.get("carts", {})
                    carts[prod_id] = carts.get(prod_id, 0) + count
                    context.user_data["carts"] = carts

                    categories = db.get_categories_by_parent()
                    buttons = methods.send_category_buttons(categories=categories, lang_id=lang_id)

                    text = f"{globals.AT_KORZINKA[lang_id]}:\n\n"
                    lang_code = globals.LANGUAGE_CODE.get(lang_id, "uz")
                    total_price = 0

                    for c_id, val in carts.items():
                        product = db.get_product_for_cart(int(c_id))
                        if product:
                            cat_name = product[f'cat_name_{lang_code}'] or ""
                            prod_name = product[f'name_{lang_code}'] or ""
                            text += f"{val} x {cat_name} {prod_name}\n"
                            total_price += product['price'] * val

                    text += f"\n{globals.ALL[lang_id]}: {total_price} {globals.SUM[lang_id]}"
                    buttons.append([InlineKeyboardButton(text=globals.BTN_KORZINKA[lang_id], callback_data="cart")])

                    await query.message.reply_text(
                        text=text,
                        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
                    )

                # Mahsulot kartochkasi va sonini tanlash
                else:
                    product = db.get_product_by_id(int(data_sp[2]))
                    if not product:
                        return

                    await query.message.delete()
                    lang_code = globals.LANGUAGE_CODE.get(lang_id, "uz")
                    desc = product[f"description_{lang_code}"] or ""
                    
                    caption = (
                        f"<b>{product[f'name_{lang_code}']}</b>\n\n"
                        f"{globals.TEXT_PRODUCT_PRICE[lang_id]} {product['price']} {globals.SUM[lang_id]}\n"
                        f"{globals.TEXT_PRODUCT_DESC[lang_id]} {desc}"
                    )

                    buttons = [
                        [
                            InlineKeyboardButton(text="1️⃣", callback_data=f"category_product_{data_sp[2]}_1"),
                            InlineKeyboardButton(text="2️⃣", callback_data=f"category_product_{data_sp[2]}_2"),
                            InlineKeyboardButton(text="3️⃣", callback_data=f"category_product_{data_sp[2]}_3"),
                        ],
                        [
                            InlineKeyboardButton(text="4️⃣", callback_data=f"category_product_{data_sp[2]}_4"),
                            InlineKeyboardButton(text="5️⃣", callback_data=f"category_product_{data_sp[2]}_5"),
                            InlineKeyboardButton(text="6️⃣", callback_data=f"category_product_{data_sp[2]}_6"),
                        ],
                        [
                            InlineKeyboardButton(text="⬅️ Back", callback_data=f"category_product_back_{product['category_id']}")
                        ]
                    ]

                    # Rasm bo'lsa rasm bilan, bo'lmasa oddiy matn bilan jo'natish
                    if product['image']:
                        try:
                            await query.message.reply_photo(
                                photo=open(product['image'], "rb"),
                                caption=caption,
                                parse_mode="HTML",
                                reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
                            )
                        except Exception:
                            await query.message.reply_text(
                                text=caption,
                                parse_mode="HTML",
                                reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
                            )
                    else:
                        await query.message.reply_text(
                            text=caption,
                            parse_mode="HTML",
                            reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
                        )

        # Orqaga qaytish logikasi
        elif data_sp[1] == "back":
            parent_id = int(data_sp[2]) if len(data_sp) == 3 else None
            categories = db.get_categories_by_parent(parent_id=parent_id)
            buttons = methods.send_category_buttons(categories=categories, lang_id=lang_id)

            if parent_id:
                clicked_btn = db.get_category_parent(parent_id)
                if clicked_btn and clicked_btn['parent_id']:
                    buttons.append([InlineKeyboardButton(text="⬅️ Back", callback_data=f"category_back_{clicked_btn['parent_id']}")])
                else:
                    buttons.append([InlineKeyboardButton(text="⬅️ Back", callback_data="category_back")])

            await query.message.edit_reply_markup(reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons))

        else:
            cat_id = int(data_sp[1])
            categories = db.get_categories_by_parent(parent_id=cat_id)
            if categories:
                buttons = methods.send_category_buttons(categories=categories, lang_id=lang_id)
            else:
                products = db.get_products_by_category(category_id=cat_id)
                buttons = methods.send_product_buttons(products=products, lang_id=lang_id)

            clicked_btn = db.get_category_parent(cat_id)
            if clicked_btn and clicked_btn['parent_id']:
                buttons.append([InlineKeyboardButton(text="⬅️ Back", callback_data=f"category_back_{clicked_btn['parent_id']}")])
            else:
                buttons.append([InlineKeyboardButton(text="⬅️ Back", callback_data="category_back")])

            await query.message.edit_reply_markup(reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons))

    # 2. Savatcha boshqaruvi
    elif data_sp[0] == "cart":
        if len(data_sp) == 2 and data_sp[1] == "clear":
            context.user_data.pop("carts", None)
            categories = db.get_categories_by_parent()
            buttons = methods.send_category_buttons(categories=categories, lang_id=lang_id)
            
            await query.message.edit_text(
                text=globals.TEXT_ORDER[lang_id],
                reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
            )

        elif len(data_sp) == 2 and data_sp[1] == "back":
            categories = db.get_categories_by_parent()
            buttons = methods.send_category_buttons(categories=categories, lang_id=lang_id)
            carts = context.user_data.get("carts", {})

            if carts:
                text = f"{globals.AT_KORZINKA[lang_id]}:\n\n"
                lang_code = globals.LANGUAGE_CODE.get(lang_id, "uz")
                total_price = 0
                for c_id, val in carts.items():
                    product = db.get_product_for_cart(int(c_id))
                    if product:
                        cat_name = product[f'cat_name_{lang_code}'] or ""
                        prod_name = product[f'name_{lang_code}'] or ""
                        text += f"{val} x {cat_name} {prod_name}\n"
                        total_price += product['price'] * val
                text += f"\n{globals.ALL[lang_id]}: {total_price} {globals.SUM[lang_id]}"
                buttons.append([InlineKeyboardButton(text=globals.BTN_KORZINKA[lang_id], callback_data="cart")])
            else:
                text = globals.TEXT_ORDER[lang_id]

            await query.message.edit_text(
                text=text,
                reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
            )

        else:
            buttons = [
                [
                    InlineKeyboardButton(text="✅ Buyurtma berish", callback_data="order"),
                    InlineKeyboardButton(text="🗑 Savatni tozalash", callback_data="cart_clear")
                ],
                [InlineKeyboardButton(text="⬅️ Orqaga", callback_data="cart_back")]
            ]
            await query.message.edit_reply_markup(reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons))

    # 3. Buyurtma berish va to'lov usulini tanlash
    elif data_sp[0] == "order":
        if len(data_sp) > 1 and data_sp[1] == "payment":
            context.user_data['payment_type'] = "cash" if data_sp[2] == "1" else "card"
            await query.message.delete()
            await query.message.reply_text(
                text=globals.SEND_LOCATION[lang_id],
                reply_markup=ReplyKeyboardMarkup(
                    [[KeyboardButton(text=globals.SEND_LOCATION[lang_id], request_location=True)]],
                    resize_keyboard=True
                )
            )
        else:
            buttons = [
                [
                    InlineKeyboardButton(text="💵 Naqd pul", callback_data="order_payment_1"),
                    InlineKeyboardButton(text="💳 Karta orqali", callback_data="order_payment_2")
                ]
            ]
            await query.message.edit_reply_markup(reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons))
