# وكيل «ثواب» التلقائي لإنستغرام

نظام أتمتة مجاني يعمل عبر **GitHub Actions + Python** ليصمّم كل يوم صورة **1080×1080** بالخط العربي الكلاسيكي (خلفية عاجية هادئة، إطار ذهبي رفيع، **ثواب** أعلى اليمين، **أفي السنة شك؟** أعلى اليسار، النص في المنتصف مع المصدر) وينشرها تلقائيًا على حساب إنستغرام [@thoab28](https://www.instagram.com/thoab28/).

---

## مكونات المشروع

- `data/quotes.json`: خطة متسلسلة من **30 يومًا (30 اقتباسًا موثّقًا)** (آيات، أحاديث، وحكم) مستخرجة من كتاب **«أفي السنة شك؟»** مع المصدر ورقم الصفحة والكابشن الجاهز. يمكنك إضافة أي عدد جديد من الاقتباسات لاحقًا بنفس التنسيق.
- `data/state.json`: يسجّل أرقام الاقتباسات المنشورة لتفادي التكرار. عند انتهاء القائمة يبدأ دورة جديدة تلقائيًا.
- `src/renderer.py`: يرسم الصورة بدقة `1080×1080` وبخط `Noto Naskh Arabic` مع دعم التشكيل الكامل والاتجاه من اليمين إلى اليسار.
- `src/publisher.py`: ينشر الصورة عبر واجهة **Instagram Graph API v21.0** الرسمية.
- `src/main.py`: ينسّق اختيار الاقتباس ← توليد الصورة ← النشر ← تحديث `state.json`.
- `.github/workflows/daily_post.yml`: الجدولة التلقائية اليومية (الساعة **09:00 صباحًا** بتوقيت `UTC+3` — مكة المكرمة / تركيا).

---

## الخطوة 1: تحويل حساب «ثواب» إلى حساب احترافي وربطه بصفحة فيسبوك

واجهة إنستغرام الرسمية لا تسمح بالنشر التلقائي للحسابات الشخصية العادية، لذلك يلزم التحويل مرة واحدة فقط:

1. افتح تطبيق **Instagram** ← **الإعدادات والنشاط (Settings and activity)**.
2. ادخل إلى **نوع الحساب والأدوات (Account type and tools)** ← **التبديل إلى حساب احترافي (Switch to professional account)**.
3. اختر **Business (أعمال)** أو **Creator (منشئ محتوى)** وأكمل الخطوات.
4. افتح **تعديل الملف الشخصي (Edit profile)** ← **الصفحة (Page)** ← اربط الحساب بـ **صفحة فيسبوك** تملكها (أو أنشئ صفحة بسيطة باسم «ثواب»).

---

## الخطوة 2: استخراج `IG_USER_ID` و `IG_ACCESS_TOKEN` من Meta

1. ادخل إلى [Meta for Developers](https://developers.facebook.com/) وسجّل بحساب فيسبوك المربوط بالصفحة.
2. أنشئ تطبيقًا جديدًا (**Create App**) من نوع **Business** وأضف منتج **Instagram Graph API**.
3. افتح أداة **Graph API Explorer**، واختر تطبيقك، ثم أضف الصلاحيات التالية:
   - `instagram_basic`
   - `instagram_content_publish`
   - `pages_show_list`
   - `pages_read_engagement`
4. اضغط **Generate Access Token** ووافق على ربط صفحة فيسبوك وحساب إنستغرام «ثواب».
5. لجلب معرّف حساب إنستغرام (`IG_USER_ID`) نفّذ الطلب التالي في المتصفح أو Graph API Explorer:
   ```text
   GET /me/accounts?fields=name,instagram_business_account
   ```
   ستجد الرقم المطلوب داخل `instagram_business_account.id`.
6. حوّل التوكن المؤقت إلى **Long-Lived Token** (صالح 60 يومًا) عبر **Access Token Tool** في لوحة مطوّري Meta، حتى يعمل البوت شهرين متتاليين دون تجديد (أو أنشئ System User Token دائمًا من Meta Business Suite).

---

## الخطوة 3: رفع المشروع إلى GitHub وتفعيل الأتمتة

1. أنشئ مستودعًا جديدًا داخل حسابك [github.com/wisgoold](https://github.com/wisgoold) (يُفضّل أن يكون **Public** حتى تستطيع خوادم Meta قراءة صورة `output/latest.png` مباشرةً عبر `raw.githubusercontent.com` دون الحاجة لاستضافة خارجية مدفوعة).
2. ارفع جميع ملفات هذا المجلد إلى المستودع (على فرع `main`).
3. ادخل إلى **Settings → Secrets and variables → Actions → New repository secret** وأضف:
   - `IG_USER_ID`: معرّف حساب إنستغرام الاحترافي.
   - `IG_ACCESS_TOKEN`: التوكن طويل الأجل من Meta.
   - *(اختياري فقط إذا كان المستودع Private)*: `IMAGE_PUBLIC_URL` لرابط الصورة العام.
4. ادخل إلى تبويب **Actions** ← **Daily Thawab Instagram Post** ← **Run workflow**:
   - جرّب أولًا مع خيار `dry_run = true` للتأكد من نجاح رسم الصورة دون نشر.
   - بعدها اجعله `false` ليبدأ النشر اليومي التلقائي الساعة 9 صباحًا يوميًا!

---

## التجربة محليًا (اختياري)

```bash
pip install -r requirements.txt
python -m unittest discover -s tests
python -m src.main --dry-run
```

ستجد الصورة الناتجة في `output/latest.png`.
