# Smart Library — مشروع كامل (Frontend + Backend + Database)

## هيكل المشروع
```
smart_library/
├── app.py            ← سيرفر Flask (الـ API + بيقدّم صفحات الفرونت)
├── schema.sql        ← جداول الداتا بيز
├── seed.py           ← الـ 20 كتاب
├── requirements.txt
├── test_api.py       ← اختبار كل الـ endpoints
└── static/           ← الفرونت كله (home, login, register, dashboard, catalogue ...)
    └── books/        ← حطي هنا ملفات PDF باسم <رقم الكتاب>.pdf (مثلاً 1.pdf = Clean Code)
```

## التشغيل (خطوة بخطوة)
1. افتحي Terminal جوه فولدر `smart_library`.
2. نفّذي:
   ```
   pip install -r requirements.txt
   python app.py
   ```
3. افتحي المتصفح على: http://localhost:10000
   الداتا بيز `smart_library.db` بتتعمل تلقائي أول مرة ومعاها الـ 20 كتاب.

مفيش حاجة تتعدل في `config.js` — سيبيه فاضي طول ما الفرونت والباك على نفس السيرفر.

## الرفع على Railway (خطوة بخطوة)
1. ارفعي فولدر `smart_library` على GitHub (ملف `.gitignore` جاهز).
2. في Railway: **New Project → Deploy from GitHub repo** واختاري الريبو.
   هيتعرف على `Procfile` لوحده ويشغّل `gunicorn`.
3. من تبويب **Variables** ضيفي:
   - `SECRET_KEY` = أي نص طويل عشوائي (توليده: `python -c "import secrets; print(secrets.token_hex(32))"`)
   - `DATABASE_PATH` = `/data/smart_library.db`
4. ضيفي **Volume** (زرار **+ New → Volume**) واعمليله Mount Path = `/data`
   — من غيره SQLite بتتمسح مع كل Deploy.
5. من **Settings → Networking** اضغطي **Generate Domain** وافتحي اللينك.

مفيش حاجة تتعدل في `config.js` (سيبيه فاضي) لأن الفرونت والباك على نفس السيرفر.

## جداول الداتا بيز
| الجدول | الغرض |
|---|---|
| users | الحسابات (الباسورد متشفّر) |
| books | الـ 20 كتاب |
| user_books | "My Books" (user ↔ book) |
| favorites | "Favorite List" (user ↔ book) |
| payments | سجل المدفوعات |

## الـ API
| Method | Path | الاستخدام |
|---|---|---|
| POST | /api/auth/register | إنشاء حساب |
| POST | /api/auth/login | تسجيل دخول |
| GET/PUT | /api/me | بيانات الحساب |
| GET | /api/books?category=slug | كتب الكتالوج |
| GET/POST | /api/me/books | كتبي / إضافة كتاب (`book_id`) |
| DELETE | /api/me/books/<id> | حذف كتاب |
| GET/POST | /api/me/favorites | المفضلة |
| DELETE | /api/me/favorites/<id> | حذف من المفضلة |
| GET | /api/me/payments | سجل الدفع |
