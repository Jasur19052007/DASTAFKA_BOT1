import sqlite3
from datetime import datetime

DB_NAME = "db-evos.db"


def get_connection():
    """Ma'lumotlar bazasiga ulanish yaratadi."""
    conn = sqlite3.connect(DB_NAME, timeout=10, check_same_thread=False)
    conn.row_factory = sqlite3.Row  # Natijalarni dict kabi ustun nomi bilan olish imkonini beradi
    return conn


def init_db():
    """Barcha jadvallarni yaratish va dastlabki sozlash."""
    conn = get_connection()
    cursor = conn.cursor()

    # 1. Foydalanuvchilar jadvali
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        chat_id INTEGER UNIQUE NOT NULL,
        first_name TEXT,
        last_name TEXT,
        lang_id INTEGER DEFAULT 1,
        phone_number TEXT
    )""")

    # 2. Kategoriyalar jadvali (ichma-ich kategoriyalar uchun parent_id bilan)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS categories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name_uz TEXT NOT NULL,
        name_ru TEXT NOT NULL,
        parent_id INTEGER,
        FOREIGN KEY (parent_id) REFERENCES categories (id) ON DELETE SET NULL
    )""")

    # 3. Mahsulotlar jadvali (is_available taom tugab qolganda o'chirish uchun)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        category_id INTEGER NOT NULL,
        name_uz TEXT NOT NULL,
        name_ru TEXT NOT NULL,
        price INTEGER NOT NULL,
        description_uz TEXT,
        description_ru TEXT,
        image TEXT,
        is_available BOOLEAN DEFAULT 1,
        FOREIGN KEY (category_id) REFERENCES categories (id) ON DELETE CASCADE
    )""")

    # 4. Buyurtmalar jadvali
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        total_price INTEGER NOT NULL,
        status INTEGER DEFAULT 0, -- 0: yangi, 1: tayyorlanmoqda, 2: yo'lda, 3: yetkazildi, 4: bekor qilindi
        payment_method TEXT DEFAULT 'cash', -- 'cash', 'click', 'payme'
        delivery_address TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
    )""")

    # 5. Buyurtma tarkibi jadvali (narx o'zgarganda hisobot buzilmasligi uchun price_at_order bilan)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS order_products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL,
        product_id INTEGER NOT NULL,
        amount INTEGER NOT NULL,
        price_at_order INTEGER NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (order_id) REFERENCES orders (id) ON DELETE CASCADE,
        FOREIGN KEY (product_id) REFERENCES products (id) ON DELETE CASCADE
    )""")

    # 6. Fikr va takliflar jadvali
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS suggestions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        message TEXT NOT NULL,
        status INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
    )""")

    conn.commit()
    conn.close()


# ==========================================================
# FOYDALANUVCHILAR BILAN ISHLASH
# ==========================================================

def get_user(chat_id: int):
    """Foydalanuvchini chat_id bo'yicha qidirish."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE chat_id = ?", (chat_id,))
    user = cursor.fetchone()
    conn.close()
    return user


def add_user(chat_id: int, first_name: str, last_name: str, lang_id: int = 1, phone_number: str = None):
    """Yangi foydalanuvchi qo'shish yoki mavjudini yangilash."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO users (chat_id, first_name, last_name, lang_id, phone_number)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(chat_id) DO UPDATE SET
            first_name = excluded.first_name,
            last_name = excluded.last_name,
            phone_number = COALESCE(excluded.phone_number, users.phone_number)
    """, (chat_id, first_name, last_name, lang_id, phone_number))
    conn.commit()
    conn.close()


def update_user_lang(chat_id: int, lang_id: int):
    """Foydalanuvchi tilini yangilash."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET lang_id = ? WHERE chat_id = ?", (lang_id, chat_id))
    conn.commit()
    conn.close()


def update_user_phone(chat_id: int, phone_number: str):
    """Foydalanuvchi telefon raqamini yangilash."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET phone_number = ? WHERE chat_id = ?", (phone_number, chat_id))
    conn.commit()
    conn.close()


# ==========================================================
# KATEGORIYA VA MAHSULOTLAR
# ==========================================================

def get_categories(parent_id: int = None):
    """Kategoriyalarni olish (asosiy yoki ichki kategoriyalar)."""
    conn = get_connection()
    cursor = conn.cursor()
    if parent_id is None:
        cursor.execute("SELECT * FROM categories WHERE parent_id IS NULL")
    else:
        cursor.execute("SELECT * FROM categories WHERE parent_id = ?", (parent_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows


def get_products_by_category(category_id: int):
    """Kategoriya bo'yicha sotuvda mavjud mahsulotlarni olish."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM products 
        WHERE category_id = ? AND is_available = 1
    """, (category_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows


def get_product(product_id: int):
    """Bitta mahsulot ma'lumotini olish."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM products WHERE id = ?", (product_id,))
    row = cursor.fetchone()
    conn.close()
    return row


# ==========================================================
# BUYURTMALAR (ORDERS)
# ==========================================================

def create_order(user_id: int, cart_items: list, payment_method: str = 'cash', delivery_address: str = None):
    """
    Yangi buyurtma yaratish va uning tarkibini tranzaksiya bilan saqlash.
    cart_items: [{'product_id': 1, 'amount': 2, 'price': 30000}, ...]
    """
    conn = get_connection()
    cursor = conn.cursor()
    try:
        # Jami summani hisoblash
        total_price = sum(item['price'] * item['amount'] for item in cart_items)

        # Asosiy buyurtmani kiritish
        cursor.execute("""
            INSERT INTO orders (user_id, total_price, payment_method, delivery_address)
            VALUES (?, ?, ?, ?)
        """, (user_id, total_price, payment_method, delivery_address))
        
        order_id = cursor.lastrowid

        # Har bir mahsulotni order_products jadvaliga qo'shish
        for item in cart_items:
            cursor.execute("""
                INSERT INTO order_products (order_id, product_id, amount, price_at_order)
                VALUES (?, ?, ?, ?)
            """, (order_id, item['product_id'], item['amount'], item['price']))

        conn.commit()
        return order_id
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()
def get_user_orders(self, user_id: int):
        return get_user_orders(user_id)


def get_user_orders(user_id: int):
    """Foydalanuvchining barcha buyurtmalarini olish."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM orders WHERE user_id = ? ORDER BY created_at DESC", (user_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows


# ==========================================================
# FIKR VA TAKLIFLAR (SUGGESTIONS)
# ==========================================================

def add_suggestion(user_id: int, message: str):
    """Fikr yoki taklif qoldirish."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO suggestions (user_id, message) VALUES (?, ?)", (user_id, message))
    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    print("Baza jadvallari muvaffaqiyatli tekshirildi va yaratildi.")



# database.py faylining oxiriga qo'shing:

class Database:
    def __init__(self, db_name="db-evos.db"):
        self.db_name = db_name

    def get_user_by_chat_id(self, chat_id: int):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE chat_id = ?", (chat_id,))
        user = cursor.fetchone()
        conn.close()
        return user

    def create_user(self, chat_id: int):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT OR IGNORE INTO users (chat_id) VALUES (?)", (chat_id,))
        conn.commit()
        conn.close()

    def update_user_data(self, chat_id: int, key: str, value):
        # SQL Injection'dan himoyalangan ruxsat etilgan ustunlar
        allowed_columns = ["first_name", "last_name", "lang_id", "phone_number"]
        if key not in allowed_columns:
            return
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(f"UPDATE users SET {key} = ? WHERE chat_id = ?", (value, chat_id))
        conn.commit()
        conn.close()

    def get_categories_by_parent(self, parent_id: int = None):
        return get_categories(parent_id)
    def get_product_by_id(self, product_id: int):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM products WHERE id = ?", (product_id,))
        prod = cursor.fetchone()
        conn.close()
        return prod

    def get_category_parent(self, category_id: int):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM categories WHERE id = ?", (category_id,))
        cat = cursor.fetchone()
        conn.close()
        return cat

    def get_products_by_category(self, category_id: int):
        return get_products_by_category(category_id)

    def get_product_for_cart(self, product_id: int):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT p.*, 
                   c.name_uz as cat_name_uz, 
                   c.name_ru as cat_name_ru
            FROM products p
            LEFT JOIN categories c ON p.category_id = c.id
            WHERE p.id = ?
        """, (product_id,))
        row = cursor.fetchone()
        conn.close()
        return row
    def create_order(self, user_id: int, carts: dict, payment_method: str = "cash", location=None):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            total_price = 0
            order_items = []
            
            # carts: {"1": 2, "3": 1} ko'rinishida bo'ladi
            for prod_id, amount in carts.items():
                cursor.execute("SELECT price FROM products WHERE id = ?", (int(prod_id),))
                prod = cursor.fetchone()
                if prod:
                    price = prod['price']
                    total_price += price * int(amount)
                    order_items.append((int(prod_id), int(amount), price))

            loc_str = f"{location.latitude},{location.longitude}" if location else None

            cursor.execute("""
                INSERT INTO orders (user_id, total_price, payment_method, delivery_address)
                VALUES (?, ?, ?, ?)
            """, (user_id, total_price, payment_method or 'cash', loc_str))
            
            order_id = cursor.lastrowid

            for item in order_items:
                cursor.execute("""
                    INSERT INTO order_products (order_id, product_id, amount, price_at_order)
                    VALUES (?, ?, ?, ?)
                """, (order_id, item[0], item[1], item[2]))

            conn.commit()
            return order_id
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()
