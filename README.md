# CineMatch — kino katalog sayti

Django asosidagi filmlar va seriallar katalogi (Kinopoisk uslubida): tavsif, treyler, aktyorlar, reyting, izohlar, sevimlilar, admin panel va Google uchun SEO.

## Imkoniyatlar

- **Admin panel** (`/admin/`): filmlarni qo'shish, tahrirlash, yashirish, bosh sahifa slayderiga qo'yish, izohlarni boshqarish
- **TMDBdan bir bosishda import**: Admin → Filmlar → "TMDBdan qo'shish". Tavsif (o'zbekcha → ruscha → inglizcha), poster, fon rasmi, treyler, janrlar, aktyorlar, yosh chegarasi avtomatik olinadi
- "O'zbek kinolari" bo'limi (`/ozbek-kinolar/`)
- Bosh sahifa: slayder, "Yangi", "Ommabop", "Eng yuqori reyting", "Seriallar" va janrlar bo'yicha qatorlar
- Filmlar ro'yxati: janr, yil va saralash filtrlari, sahifalash
- Film sahifasi: treyler (YouTube), "Qayerda ko'rish mumkin" havolalari, aktyorlar, o'xshash filmlar, baho va izohlar
- Jonli qidiruv (nomi, asl nomi yoki aktyor bo'yicha)
- Ro'yxatdan o'tish, kirish, sevimlilar, shaxsiy sahifa
- SEO: har bir filmga alohida URL (`/film/avatar-2009/`), `sitemap.xml`, `robots.txt`, canonical, Open Graph, schema.org (Movie, BreadcrumbList, WebSite qidiruvi)

> Video qo'shish: "Video havolasi" maydoniga faqat ko'rsatishga huquqingiz bor filmni qo'ying (o'zingizning, litsenziyali yoki bepul tarqatiladigan). Boshqalarning filmlarini ruxsatsiz joylash sayt bloklanishiga olib keladi.

## Lokal ishga tushirish

```bash
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Mac/Linux
pip install -r requirements.txt
copy .env.example .env         # va ichiga TMDB_API_KEY yozing
python manage.py migrate
python manage.py createsuperuser
python manage.py import_tmdb --kind both --category popular --pages 3 --feature 5
python manage.py runserver
```

Sayt: http://127.0.0.1:8000, admin: http://127.0.0.1:8000/admin/

## Bepul serverga joylash (Render + Neon)

1. **TMDB kalit**: https://www.themoviedb.org da ro'yxatdan o'ting → Settings → API → "API Read Access Token" ni nusxalang.
2. **Baza (Neon, bepul, muddatsiz)**: https://neon.tech → New project → Connection string (`postgresql://...`) ni nusxalang.
3. **Render**: https://render.com ga GitHub bilan kiring → New → Blueprint → shu repozitoriyani tanlang. So'ralgan qiymatlarni kiriting:
   - `DATABASE_URL` — Neon havolasi
   - `TMDB_API_KEY` — TMDB tokeni
   - `DJANGO_SUPERUSER_USERNAME`, `DJANGO_SUPERUSER_PASSWORD` — admin login/parol
   - `SITE_URL` — masalan `https://cinematch.onrender.com`
4. Deploy tugagach `https://<nom>.onrender.com/admin/` ga kiring va TMDBdan filmlar qo'shing.

Eslatma: Render'ning bepul serveri 15 daqiqa ishlatilmasa "uxlaydi", keyingi birinchi ochilish ~30-50 soniya oladi.

## Domen ulash

1. Domen sotib oling (masalan `.uz` — cctld.uz ro'yxatidagi registratorlar orqali, yoki `.com`).
2. Render → Settings → Custom Domains → domeningizni qo'shing va ko'rsatilgan DNS yozuvlarini registrator panelida kiriting.
3. Render'dagi muhit o'zgaruvchilarini yangilang:
   - `SITE_URL=https://kinosayt.uz`
   - `ALLOWED_HOSTS=kinosayt.uz,www.kinosayt.uz`
   - `CSRF_TRUSTED_ORIGINS=https://kinosayt.uz,https://www.kinosayt.uz`

## Google'ga chiqarish

1. https://search.google.com/search-console → "URL prefix" → sayt manzilini kiriting.
2. "HTML tag" usulini tanlang, `content="..."` ichidagi kodni Render'da `GOOGLE_SITE_VERIFICATION` ga qo'ying, qayta deploy qiling va "Verify" bosing.
3. Sitemaps bo'limiga `sitemap.xml` ni qo'shing.

## Filmlarni ommaviy qo'shish (GitHub Actions)

1. Repo → **Settings → Secrets and variables → Actions → New repository secret**:
   - `DATABASE_URL` — Neon havolasi
   - `TMDB_API_KEY` — TMDB tokeni
2. **Actions → TMDB import → Run workflow**. Standart sozlama: ommabop va eng yuqori reytingli filmlar va seriallar (100 sahifadan) hamda barcha o'zbek kinolari.
3. Har kuni soat 03:17 da avtomatik: hafta trendlari (slayder yangilanadi), kinoteatrdagi va kutilayotgan filmlar, efirdagi seriallar, yangi o'zbek kinolari.

## Foydali buyruqlar

```bash
python manage.py import_tmdb --kind both --category popular --category top_rated --pages 50
python manage.py import_tmdb --kind both --category uzbek --category uzbek_lang   # o'zbek kinolari
python manage.py import_tmdb --category trending --pages 1 --feature 6           # slayderni yangilash
python manage.py import_tmdb --id 550 --id 27205                                 # aniq TMDB ID lar
python manage.py test                                                            # testlar
```

Film ma'lumotlari [TMDB](https://www.themoviedb.org) dan olinadi. Bu mahsulot TMDB API'dan foydalanadi, lekin TMDB tomonidan tasdiqlanmagan.

Yaratuvchi: Turayev Quvonchbek
