# DASTAFKA_BOT1 — Telegram Delivery Bot & Web App

Fast-food yetkazib berish (dastavka) uchun ishlab chiqilgan loyiha. Repozitoriy **frontend** (Web App sahifalari) va **backend** (Telegram bot mantiqi va ma'lumotlar bazasi bilan ishlash) qismlariga ajratilgan.

## Loyiha tuzilmasi

```text
DASTAFKA_BOT1/
├── backend/
│   ├── images/          # Mahsulot / menyu rasmlari
│   ├── about.txt        # Loyiha / xizmat haqida matn
│   ├── admin.py         # Admin boshqaruv funksiyalari
│   ├── database.py      # Ma'lumotlar bazasi bilan ishlash
│   ├── globals.py       # Global o'zgaruvchilar va sozlamalar
│   ├── inlines.py       # Inline tugmalar
│   ├── main.py          # Botning asosiy ishga tushirish nuqtasi
│   ├── message.py       # Xabar yuborish / ishlov berish
│   ├── messages.py      # Matnli xabar shablonlari
│   ├── methods.py       # Yordamchi metodlar
│   ├── register.py      # Foydalanuvchini ro'yxatdan o'tkazish
│   └── seed_db.py       # Bazani boshlang'ich ma'lumotlar bilan to'ldirish
├── frontend/
│   ├── index.html       # Asosiy Web App sahifasi
│   └── structure.html   # Qo'shimcha interfeys / sahifa tuzilmasi
├── .gitignore           # Git kuzatmaydigan fayllar (.env, baza, muhit, arxivlar)
├── README.md            # Loyiha hujjati
└── requirements.txt     # Python kutubxonalari ro'yxati# Durger King - Telegram WebApp Delivery Bot
