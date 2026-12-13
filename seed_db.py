import sqlite3

DB_NAME = "db-evos.db"

def seed():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    categories = [
        (1, "Burgerlar", "Бургеры", None),
        (2, "Setlar", "Сеты", None),
        (3, "Gazaklar", "Снеки", None),
        (4, "Ichimliklar", "Напитки", None),
        (5, "Souslar", "Соусы", None),
        (6, "Desertlar", "Десерты", None),
    ]
    cursor.executemany("""
        INSERT OR REPLACE INTO categories (id, name_uz, name_ru, parent_id)
        VALUES (?, ?, ?, ?)
    """, categories)

    products = [
        (1, 1, "King Double Burger", "Кинг Дабл Бургер", 38000, "Ikki qavatli go'sht va maxsus pishloq", "Двойная котлета и фирменный сыр", None, 1),
        (2, 1, "Classic Cheeseburger", "Классический Чизбургер", 26000, "Klassik ta'm va erigan pishloq", "Классический вкус и тающий сыр", None, 1),
        (3, 1, "Crispy Chicken Burger", "Криспи Чикен Бургер", 28000, "Qarsildoq tovuq go'shti", "Хрустящая курочка", None, 1),
        (4, 1, "Mushroom Swiss Burger", "Машрум Свисс Бургер", 34000, "Qo'ziqorin va sous uyg'unligi", "Сочные грибы и сыр", None, 1),
        (5, 1, "BBQ Bacon Burger", "Барбекю Бекон Бургер", 36000, "Dudlangan bekon va BBQ sousi", "Копченый бекон и BBQ соус", None, 1),
        (6, 2, "Mega King Set", "Мега Кинг Сет", 65000, "Katta burger, fri va kola", "Большой бургер, фри и кола", None, 1),
        (7, 2, "Junior Box Set", "Джуниор Бокс Сет", 42000, "Bolalar uchun maxsus to'plam", "Детский набор", None, 1),
        (8, 2, "Chicken Wings Set", "Чикен Вингс Сет", 55000, "Qarsildoq qanotlar to'plami", "Хрустящие крылышки", None, 1),
        (9, 3, "French Fries (Big)", "Картофель фри (Большой)", 12000, "Qarsildoq kartoshka fri", "Хрустящий картофель фри", None, 1),
        (10, 3, "Chicken Nuggets (9 pcs)", "Куриные наггетсы (9 шт)", 25000, "9 dona tovuq naggetslari", "9 шт нежных наггетсов", None, 1),
        (11, 3, "Onion Rings", "Луковые кольца", 15000, "Qovurilgan piyoz halqalari", "Жареные луковые кольца", None, 1),
        (12, 3, "Mozzarella Sticks", "Сырные палочки", 22000, "Erigan motzarella pishlog'i", "Тающая моцарелла", None, 1),
        (13, 4, "Coca-Cola 0.5L", "Coca-Cola 0.5л", 9000, "Muzdek Coca-Cola", "Освежающая кола", None, 1),
        (14, 4, "Fanta 0.5L", "Fanta 0.5л", 9000, "Apelsinli gazli ichimlik", "Апельсиновая фанта", None, 1),
        (15, 4, "Sprite 0.5L", "Sprite 0.5л", 9000, "Limonli salqinlik", "Лимонный спрайт", None, 1),
        (16, 4, "Hot Americano", "Горячий Американо", 14000, "Yangi damlangan kofe", "Свежесваренный кофе", None, 1),
        (17, 5, "Cheese Sauce", "Сырный соус", 4000, "Pishloqli sous", "Классический сырный", None, 1),
        (18, 5, "Garlic Sauce", "Чесночный соус", 4000, "Sarimsoqli sous", "Чесночный соус", None, 1),
        (19, 5, "BBQ Sauce", "BBQ соус", 4000, "Barbekyu sousi", "Ароматный барбекю", None, 1),
        (20, 6, "King Ice Cream", "Мороженое Кинг", 15000, "Muzqaymoq", "Сливочное мороженое", None, 1),
        (21, 6, "Chocolate Donut", "Шоколадный пончик", 12000, "Shokoladli ponchik", "Пончик с шоколадом", None, 1),
        (22, 6, "Strawberry Cheesecake", "Клубничный чизкейк", 24000, "Qulupnayli chizkeyk", "Нежный чизкейк", None, 1),
    ]

    cursor.executemany("""
        INSERT OR REPLACE INTO products 
        (id, category_id, name_uz, name_ru, price, description_uz, description_ru, image, is_available)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, products)

    conn.commit()
    conn.close()
    print("Kategoriyalar va mahsulotlar muvaffaqiyatli bazaga kiritildi!")

if __name__ == "__main__":
    seed()
