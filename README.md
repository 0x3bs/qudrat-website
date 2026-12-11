# قدرات — بنك الأسئلة | Qudrat Question Bank

موقع محلي لبنك أسئلة القدرات، يعمل على **Python + SQLite** بدون أي مكتبات خارجية.
يحتوي على **5,531 سؤالاً** موزعة على **316 قسماً**، مع البحث، والمجلدات، والامتحانات، والقطع، وإجاباتك المحفوظة.

**العربية** | [English](#english)

---

<a id="العربية"></a>
## العربية

### التنزيل من GitHub

1. افتح صفحة المشروع: <https://github.com/0x3bs/qudrat-website>
2. اضغط الزر الأخضر **Code** ← **Download ZIP**.
3. فك ضغط الملف (Extract All)، ثم اتبع خطوات Windows بالأسفل.

> لا تحتاج إلى حساب GitHub لتنزيل ZIP من مستودع عام.

### التشغيل السريع

#### Windows
1. ثبّت **Python 3** من <https://www.python.org/downloads/> وفعّل خيار **Add Python to PATH**.
2. فك ضغط ملف ZIP أولاً (لا تشغّل من داخل الملف المضغوط).
3. افتح مجلد المشروع.
4. انقر مزدوجاً على **`start.bat`**.
5. افتح المتصفح على: <http://localhost:8000>
   - إذا لم يفتح `localhost`، استخدم <http://127.0.0.1:8000>.
   - إذا كان المنفذ 8000 مشغولاً، افتح المنفذ الآخر الذي يطبعه السيرفر (مثل 8001).

#### macOS / Linux
```bash
cd qudrat-website
./start.sh
```

أو يدوياً:

```bash
cd qudrat-website
python3 server.py
```

ثم افتح: <http://localhost:8000>

> **أول تشغيل** ينشئ ملف قاعدة البيانات `qudrat.db` تلقائياً من ملفات `data/`، فلا تحتاج إلى أي إعداد إضافي.
> الشرح الكامل خطوة بخطوة: **[INSTALL.md](INSTALL.md)**

### المزايا
- بحث في الأسئلة والقطع.
- تصفح الأقسام (1 → 316)، بما فيها أقسام **«الأكثر تكراراً»** 302–316.
- مجلدات لحفظ الأسئلة، وامتحانات مخصصة.
- حفظ الإجابات والملاحظات في قاعدة بيانات SQLite.
- فتح الموقع من الجوال/التابلت على نفس شبكة Wi-Fi.
- روابط Google Forms الأصلية لكل قسم، وصفحة `/links` لفتح الاختبارات دفعة واحدة.

### المتطلبات
- **Python 3.9 أو أحدث** (يُفضّل 3.10+).
- متصفح حديث (Chrome / Edge / Firefox / Safari).
- لا حاجة إلى `pip install` ولا إلى إنترنت بعد تحميل المشروع (الخطوط فقط تُحمّل من Google Fonts إن توفر الإنترنت).

### هيكل المشروع
```
qudrat-website/
├── index.html              # واجهة الموقع
├── server.py               # سيرفر Python + SQLite + API
├── start.sh                # تشغيل Linux / macOS
├── start.command           # تشغيل macOS بالنقر المزدوج
├── start.bat               # تشغيل Windows
├── requirements.txt        # لا توجد مكتبات خارجية
├── README.md               # هذا الملف
├── INSTALL.md              # دليل التثبيت المفصّل
├── data/
│   ├── questions.json      # بنك الأسئلة
│   ├── sections.json       # الأقسام
│   ├── legacy_answers.json # إجابات محفوظة سابقاً (اختياري)
│   └── platform_quizzes.json # روابط صفحة /links
└── images/                 # صور صفحات الأقسام 1–50 (اختياري)
```

### البيانات وإعادة الضبط
- قاعدة البيانات تُنشأ تلقائياً في `qudrat.db`.
- هذه النسخة **لا تتضمن إجابات المعلم أو شروحاته**؛ تم الاحتفاظ بإجاباتك المحفوظة فقط (`data/legacy_answers.json`).
- تبدأ النسخة بمجلد افتراضي فارغ فقط (`مجلدي`) — **لا توجد أسئلة محفوظة داخل أي مجلد** للمستخدم الجديد.
- لا تنسخ `qudrat.db` القديم إلى هذه النسخة إذا كنت تريد إزالة إجابات المعلم؛ لأنه قد يحتوي عليها.
- لإعادة ضبط كل شيء: أوقف السيرفر، ثم احذف `qudrat.db` (وملفات `qudrat.db-wal` و`qudrat.db-shm` إن وُجدت)، وأعد التشغيل.
- لأخذ نسخة احتياطية: انسخ `qudrat.db` بعد إيقاف السيرفر.
- يمكن تصدير SQL من: `http://localhost:8000/api/export.sql`
- ويمكن تصدير الإجابات CSV من: `http://localhost:8000/api/export/answers.csv`

### ملاحظات مهمة
- **GitHub Pages لا يشغّل Python.** رفع المشروع على GitHub مفيد لحفظ الكود ومشاركته، لكن تشغيل الموقع يحتاج Python (جهازك أو استضافة تدعم Python). التفاصيل في [INSTALL.md](INSTALL.md).
- مجلد `images/` حجمه حوالي **50 MB**. لو أردت مستودعاً أصغر يمكن حذفه، وسيظل بنك الأسئلة يعمل، لكن معاينة صور الصفحات للأقسام 1–50 لن تعمل.
- النسخة المنشورة لا تتضمن `qudrat.db` الخاص بك؛ تُنشأ قاعدة جديدة تلقائياً عند أول تشغيل من ملفات `data/`.
- لا ترفع `qudrat.db` إلى GitHub إن كان يحتوي إجاباتك الشخصية؛ ملف `.gitignore` يستبعده تلقائياً.

---

<a id="english"></a>
## English

A local Qudrat question-bank website built with **Python + SQLite** and **zero third-party dependencies**.
It ships with **5,531 questions** across **316 sections**, including the 15 **“most repeated”** sections (302–316).

### Download from GitHub

1. Open the project page: <https://github.com/0x3bs/qudrat-website>
2. Click the green **Code** button → **Download ZIP**.
3. Extract the ZIP, then follow the Windows steps below.

> No GitHub account is needed to download a ZIP from a public repository.

### Quick start

#### Windows
1. Install **Python 3** from <https://www.python.org/downloads/> and enable **Add Python to PATH**.
2. Extract the ZIP first (**do not run from inside the ZIP**).
3. Open the project folder.
4. Double-click **`start.bat`**.
5. Open <http://localhost:8000>.
   - If `localhost` does not open, use <http://127.0.0.1:8000>.
   - If port 8000 is busy, use the other port printed by the server (for example 8001).

#### macOS / Linux
```bash
cd qudrat-website
./start.sh
```

Or run it manually:

```bash
cd qudrat-website
python3 server.py
```

Then open <http://localhost:8000>.

> On the **first run**, `qudrat.db` is created automatically from the files in `data/`. No extra setup is required.
> Full step-by-step guide: **[INSTALL.md](INSTALL.md)**

### Requirements
- **Python 3.9+** (3.10+ recommended).
- A modern browser.
- No `pip install` needed. No internet needed after downloading (except optional Google Fonts).

### Features
- Search questions and passages.
- Browse all 316 sections, including “most repeated” sections 302–316.
- Save questions into folders and create custom exams.
- Answers and notes are stored in SQLite.
- Access from a phone/tablet on the same Wi-Fi.
- Original Google Forms link for every section, plus a `/links` page.

### Important notes
- **GitHub Pages cannot run Python.** Use GitHub to host the source; run the site on a Python-capable machine or hosting service.
- The optional `images/` folder is about **50 MB**. You may delete it for a smaller repository; the question bank still works, but page-image previews for sections 1–50 will not.
- This release **does not include teacher answers or explanations**; only your saved answers are kept (`data/legacy_answers.json`).
- New users start with a single empty default folder (`مجلدي`) — **no questions are preloaded into any folder**.
- The published package does **not** include your personal `qudrat.db`; a fresh database is created automatically on first run from `data/`.
- Do **not** commit `qudrat.db` if it contains personal answers. It is already excluded by `.gitignore`.

---

## License / الترخيص

No license file is included. Add one before publishing publicly if you want to grant reuse rights.
