from telegram import KeyboardButton, ReplyKeyboardMarkup, WebAppInfo
import globals

# methods.py

async def send_main_menu(context, chat_id, lang_id):
    webapp_url = "https://jasur19052007.github.io/durger-webapp/"
    
    keyboard = [
        [
            KeyboardButton(globals.ORDER_MINI_APP[lang_id], web_app=WebAppInfo(url=webapp_url))
        ],
        [
            KeyboardButton(text=globals.BTN_MY_ORDERS[lang_id]),
            KeyboardButton(text=globals.BTN_ABOUT_US[lang_id])
        ],
        [
            KeyboardButton(text=globals.BTN_SETTINGS[lang_id])
        ]
    ]
    
    await context.bot.send_message(
        chat_id=chat_id,
        text=globals.TEXT_MAIN_MENU[lang_id],
        reply_markup=ReplyKeyboardMarkup(
            keyboard=keyboard,
            resize_keyboard=True
        )
    )

def get_name(row, lang_code):
    key = f"name_{lang_code}"
    if key in row.keys() and row[key]:
        return row[key]
    return row["name_uz"]

def send_category_buttons(categories, lang_id):
    from telegram import InlineKeyboardButton
    lang_code = globals.LANGUAGE_CODE[lang_id]
    buttons = []
    for cat in categories:
        buttons.append([
            InlineKeyboardButton(
                text=get_name(cat, lang_code),
                callback_data=f"category_{cat['id']}"
            )
        ])
    return buttons

def send_product_buttons(products, lang_id):
    from telegram import InlineKeyboardButton
    lang_code = globals.LANGUAGE_CODE[lang_id]
    buttons = []
    for prod in products:
        buttons.append([
            InlineKeyboardButton(
                text=get_name(prod, lang_code),
                callback_data=f"category_product_{prod['id']}"
            )
        ])
    return buttons
