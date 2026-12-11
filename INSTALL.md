# دليل التثبيت والتشغيل | Installation Guide

**قدرات — بنك الأسئلة** — موقع يعمل على Python + SQLite.

- [العربية](#العربية)
- [English](#english)

---

<a id="العربية"></a>
## العربية

### 1) المتطلبات

| المتطلب | التفاصيل |
|---|---|
| Python | **3.9 أو أحدث** (يُفضّل 3.10+) |
| المتصفح | Chrome / Edge / Firefox / Safari حديث |
| المكتبات | **لا شيء** — لا تحتاج `pip install` |
| نظام التشغيل | Windows / macOS / Linux |

للتأكد من إصدار Python:

```bash
python3 --version
```

في Windows قد يكون الأمر:

```bat
python --version
```

أو:

```bat
py -3 --version
```

---

### 2) التثبيت على Windows

1. نزّل Python من <https://www.python.org/downloads/>.
2. أثناء التثبيت فعّل خيار **Add Python to PATH**.
3. فك ضغط مجلد المشروع في أي مكان، مثلاً:
   `C:\Users\YourName\Desktop\qudrat-website`
4. افتح المجلد وانقر مزدوجاً على **`start.bat`**.
5. افتح المتصفح على:

```
http://localhost:8000
```

إذا لم يفتح `localhost`، استخدم:

```
http://127.0.0.1:8000
```

> **مهم:** لا تشغّل `start.bat` من داخل ملف ZIP المضغوط. اضغط عليه بزر الفأرة الأيمن ثم **Extract All** أولاً، ثم شغّله من المجلد المستخرج.

> إذا كان المنفذ `8000` مشغولاً، سيطبع السيرفر منفذاً آخر (مثل `8001`). افتح الرابط المطبوع في نافذة الأوامر.

إذا ظهرت رسالة من Windows Firewall، اختر **Allow access** للشبكات الخاصة (Private networks) حتى تستطيع فتح الموقع من الجوال.

> إذا ظهرت رسالة **Windows protected your PC**، اضغط **More info** ثم **Run anyway** (بعد التأكد أنك حمّلت الملفات من مصدر تثق به).
>
> إذا فتح أمر `python` متجر Microsoft بدلاً من تشغيل Python، ثبّت Python من python.org وفعّل **py launcher**، أو عطّل اختصار `python.exe` من **Manage app execution aliases** في إعدادات Windows.

#### التشغيل من Command Prompt

```bat
cd C:\Users\YourName\Desktop\qudrat-website
python server.py
```

أو:

```bat
py -3 server.py
```

لإيقاف السيرفر: اضغط `Ctrl + C` أو أغلق نافذة الأوامر.

---

### 3) التثبيت على macOS

1. تأكد من وجود Python 3:

```bash
python3 --version
```

إذا لم يكن مثبتاً، ثبّته من <https://www.python.org/downloads/> أو عبر Homebrew:

```bash
brew install python
```

2. افتح Terminal داخل مجلد المشروع:

```bash
cd /path/to/qudrat-website
```

3. اجعل السكربت قابلاً للتنفيذ (مرة واحدة):

```bash
chmod +x start.sh start.command
```

4. شغّل:

```bash
./start.sh
```

أو انقر مزدوجاً على `start.command`.

5. افتح المتصفح على:

```
http://localhost:8000
```

> إذا منع macOS تشغيل `start.command`، اضغط عليه بزر الفأرة الأيمن ثم **Open**، أو شغّل `./start.sh` من Terminal.

---

### 4) التثبيت على Linux

1. تأكد من وجود Python 3:

```bash
python3 --version
```

على Ubuntu / Debian إن لم يكن موجوداً:

```bash
sudo apt update
sudo apt install python3
```

2. افتح Terminal داخل مجلد المشروع:

```bash
cd /path/to/qudrat-website
```

3. اجعل السكربت قابلاً للتنفيذ:

```bash
chmod +x start.sh
```

4. شغّل:

```bash
./start.sh
```

أو يدوياً:

```bash
python3 server.py
```

5. افتح:

```
http://localhost:8000
```

---

### 5) ماذا يحدث في أول تشغيل؟

- يُنشئ السيرفر ملف قاعدة البيانات:

```
qudrat.db
```

- يقرأ الأسئلة والأقسام من:

```
data/questions.json
data/sections.json
```

- يستورد أيضاً (إن وُجدت):
  - `data/legacy_answers.json` — إجاباتك المحفوظة سابقاً.
  - `data/platform_quizzes.json` — روابط صفحة `/links`.

> هذه النسخة لا تتضمن ملف إجابات المعلم (`answer_key.json`)؛ تم حذفه والاحتفاظ بإجاباتك المحفوظة فقط.
> كما لا توجد مجلدات جاهزة أو أسئلة محفوظة داخل المجلدات؛ يبدأ المستخدم الجديد بمجلد افتراضي فارغ فقط.

> **أول تشغيل قد يستغرق 10–30 ثانية** (إنشاء قاعدة البيانات). انتظر حتى تظهر رسالة **«السيرفر يعمل الآن»** قبل فتح المتصفح، ولا تغلق نافذة الأوامر.

بعد ذلك تظهر لك روابط الدخول في نافذة الأوامر:

```
🖥️  على هذا الجهاز : http://localhost:8000
🖥️  مباشرة          : http://127.0.0.1:8000
📱 على نفس الشبكة : http://192.168.x.x:8000
```

---

### 6) فتح الموقع من الجوال أو التابلت

1. تأكد أن الجوال والكمبيوتر على **نفس شبكة Wi-Fi**.
2. شغّل السيرفر.
3. خذ عنوان الشبكة الذي يطبعه السيرفر، مثل:

```
http://192.168.1.25:8000
```

4. افتحه في متصفح الجوال.

إذا لم يفتح:

- اسمح للبرنامج في جدار الحماية (Windows / macOS).
- على Linux مع `ufw`:

```bash
sudo ufw allow 8000/tcp
```

- تأكد أن شبكة الـ Wi-Fi ليست شبكة ضيوف (Guest) تعزل الأجهزة عن بعضها.

---

### 7) تغيير المنفذ

المنفذ الافتراضي هو `8000`، وإذا كان مشغولاً يجرّب السيرفر `8001` ثم `8002` ... تلقائياً.

لتحديد منفذ يدوياً:

```bash
python3 server.py 8080
```

أو:

```bash
./start.sh 8080
```

وفي Windows:

```bat
start.bat 8080
```

ثم افتح:

```
http://localhost:8080
```

---

### 8) البيانات والنسخ الاحتياطي وإعادة الضبط

#### أين تُحفظ البيانات؟

كل الإجابات والمجلدات والإعدادات تُحفظ في:

```
qudrat.db
```

داخل مجلد المشروع.

#### نسخة احتياطية

أوقف السيرفر أولاً، ثم انسخ:

```
qudrat.db
```

إلى مكان آمن. يمكنك أيضاً تصدير SQL من:

```
http://localhost:8000/api/export.sql
```

وتصدير الإجابات CSV من:

```
http://localhost:8000/api/export/answers.csv
```

#### إعادة الضبط من الصفر

1. أوقف السيرفر.
2. احذف `qudrat.db` (وملفات `qudrat.db-wal` و`qudrat.db-shm` إن وُجدت).
3. شغّل السيرفر مرة أخرى.

سيُعاد إنشاء قاعدة البيانات من ملفات `data/`.

#### استخدام قاعدة بيانات في مكان آخر (اختياري)

```bash
QUDRA_DB=/path/to/my-qudrat.db python3 server.py
```

في Windows PowerShell:

```powershell
$env:QUDRA_DB="C:\path\to\my-qudrat.db"
python server.py
```

---

### 9) رفع المشروع على GitHub

> ارفع **محتويات** مجلد `qudrat-website`، وليس المجلد الأب.

من داخل المجلد:

```bash
cd qudrat-website
git init
git add .
git commit -m "Initial commit: Qudrat question bank"
git branch -M main
git remote add origin https://github.com/USERNAME/REPO.git
git push -u origin main
```

أو استخدم GitHub Desktop / واجهة GitHub لرفع الملفات.

#### ملاحظات GitHub

- ملف `.gitignore` موجود مسبقاً ويستبعد:
  - `qudrat.db` (لأنه يُنشأ تلقائياً وقد يحتوي إجابات شخصية).
  - النسخ الاحتياطية `*.bak_*`.
  - `__pycache__` وملفات النظام.
- **GitHub Pages لا يشغّل Python.** الرفع على GitHub يحفظ الكود، لكن لتشغيل الموقع فعلياً يحتاج المستخدم إلى Python على جهازه أو استضافة تدعم Python.
- مجلد `images/` حجمه حوالي **50 MB**. لو أردت مستودعاً أخف يمكن حذفه، وسيظل الموقع يعمل لكن صور الصفحات للأقسام 1–50 لن تظهر.

---

### 10) تشغيل الموقع على استضافة (اختياري)

الموقع يحتاج خادماً يشغّل Python، وليس استضافة ثابتة مثل GitHub Pages.

أمثلة:

- VPS (Ubuntu) مع `python3 server.py 8000`.
- Render / Railway / Fly.io مع أمر تشغيل مثل:

```bash
python3 server.py $PORT
```

مهم:

- استخدم **قرصاً دائماً (Persistent Disk)** لقاعدة `qudrat.db`، وإلا فقد تُفقد الإجابات عند إعادة النشر.
- الموقع **لا يحتوي نظام تسجيل دخول**. لا تعرضه على الإنترنت العام دون إضافة حماية، لأن أي شخص يستطيع تعديل الإجابات والمجلدات.
- للاستخدام الشخصي أو الشبكة المحلية، التشغيل المحلي هو الأسهل والأكثر أماناً.

---

### 11) استكشاف الأخطاء

| المشكلة | الحل |
|---|---|
| `python3: command not found` | ثبّت Python 3 وأعد فتح Terminal. |
| `'python' is not recognized` في Windows | فعّل **Add Python to PATH** أثناء التثبيت، أو استخدم `py -3 server.py`. |
| `start.bat` يفتح Microsoft Store | ثبّت Python من python.org وفعّل **py launcher**، أو عطّل اختصار `python.exe` من **Manage app execution aliases**. |
| Windows protected your PC | اضغط **More info** ثم **Run anyway** بعد التأكد من مصدر الملفات. |
| `localhost` لا يفتح | جرّب `http://127.0.0.1:8000` بدلاً منه. |
| `Permission denied` عند `./start.sh` | شغّله بـ `bash start.sh` أو نفّذ `chmod +x start.sh start.command`. |
| `Address already in use` | المنفذ مشغول. استخدم منفذاً آخر: `python3 server.py 8080`. |
| الصفحة لا تفتح | تأكد أن السيرفر يعمل، وأنك تستخدم نفس المنفذ المطبوع. |
| البيانات لا تُحفظ | تأكد أن مجلد المشروع قابل للكتابة، وأن السيرفر يعمل من داخل المجلد. |
| `database is locked` | لا تشغّل أكثر من نسخة من السيرفر على نفس `qudrat.db`. |
| الموقع لا يفتح من الجوال | نفس الشبكة + السماح في الجدار الناري + `sudo ufw allow 8000/tcp` على Linux. |
| الصور لا تظهر | تأكد من وجود مجلد `images/`، أو أعد تحميل المشروع كاملاً. |
| العربية تظهر مشوّهة في نافذة Windows | استخدم `start.bat` (يضبط UTF-8)، أو شغّل `chcp 65001` قبل التشغيل. |

---

<a id="english"></a>
## English

### Requirements

- **Python 3.9+** (3.10+ recommended)
- A modern browser
- **No third-party packages** — no `pip install` needed
- Windows, macOS, or Linux

Check Python:

```bash
python3 --version
```

On Windows, `python --version` or `py -3 --version` may be the right command.

### Windows

1. Install Python from <https://www.python.org/downloads/> and enable **Add Python to PATH**.
2. Extract the project folder (**do not run `start.bat` from inside the ZIP**; right-click → **Extract All** first).
3. Double-click **`start.bat`**.
4. Open <http://localhost:8000> (or `http://127.0.0.1:8000` if `localhost` does not open).
5. If port `8000` is busy, the server prints another port (for example `8001`) — open the printed link.

Or from Command Prompt:

```bat
cd C:\path\to\qudrat-website
python server.py
```

### macOS / Linux

```bash
cd /path/to/qudrat-website
chmod +x start.sh
./start.sh
```

Or:

```bash
python3 server.py
```

Then open <http://localhost:8000>.

### First run

The server creates `qudrat.db` automatically and seeds it from:

- `data/questions.json` (required)
- `data/sections.json` (required)
- `data/legacy_answers.json` (optional)
- `data/platform_quizzes.json` (optional, for `/links`)

> This release does not include the teacher answer key (`answer_key.json`); only your saved answers are kept.
> It also has no preloaded folders or folder contents; a new user starts with one empty default folder.

> **The first run may take 10–30 seconds** while the database is created. Wait for **“server is running”** before opening the browser, and keep the command window open.

### Access from a phone/tablet

Use the LAN URL printed by the server, for example:

```
http://192.168.1.25:8000
```

Both devices must be on the same Wi-Fi. Allow Python through the firewall. On Linux with `ufw`:

```bash
sudo ufw allow 8000/tcp
```

### Custom port

```bash
python3 server.py 8080
# or
./start.sh 8080
```

### Backup and reset

- All data lives in `qudrat.db`.
- To back up: stop the server and copy `qudrat.db`.
- To reset: stop the server, delete `qudrat.db` (and `qudrat.db-wal` / `qudrat.db-shm` if present), then start again.
- Optional custom database path:

```bash
QUDRA_DB=/path/to/my-qudrat.db python3 server.py
```

### Publish to GitHub

Upload the **contents** of the `qudrat-website` folder (not its parent folder).

```bash
cd qudrat-website
git init
git add .
git commit -m "Initial commit: Qudrat question bank"
git branch -M main
git remote add origin https://github.com/USERNAME/REPO.git
git push -u origin main
```

Notes:

- `.gitignore` excludes `qudrat.db`, backups, and Python caches.
- **GitHub Pages cannot run Python.** Use GitHub for source hosting; run the site on a Python-capable machine or service.
- The optional `images/` folder is about **50 MB**. Remove it for a smaller repository; the question bank still works, but page-image previews for sections 1–50 will not.

### Hosting (optional)

Use a Python-capable host and a start command such as:

```bash
python3 server.py $PORT
```

Use a **persistent disk** for `qudrat.db`, otherwise answers can be lost on redeploy.

> **Security:** there is no login/authentication. Do not expose this site to the public internet without adding protection. Local or private-network use is recommended.

### Troubleshooting

| Problem | Fix |
|---|---|
| `python3: command not found` | Install Python 3 and reopen the terminal. |
| `'python' is not recognized` on Windows | Enable **Add Python to PATH**, or use `py -3 server.py`. |
| `start.bat` opens Microsoft Store | Install Python from python.org with **py launcher**, or disable the `python.exe` alias in **Manage app execution aliases**. |
| Windows protected your PC | Click **More info** → **Run anyway** after verifying the source. |
| `localhost` does not open | Try `http://127.0.0.1:8000` instead. |
| `Permission denied` on `./start.sh` | Run `bash start.sh`, or `chmod +x start.sh start.command`. |
| `Address already in use` | Pick another port: `python3 server.py 8080`. |
| Page does not open | Make sure the server is running and use the printed port. |
| Data is not saved | Ensure the project folder is writable and the server runs from it. |
| `database is locked` | Do not run multiple server instances against the same `qudrat.db`. |
| Cannot open from phone | Same Wi-Fi + firewall rule (`sudo ufw allow 8000/tcp` on Linux). |
| Images missing | Make sure the `images/` folder exists. |
| Arabic looks garbled in Windows console | Use `start.bat` (sets UTF-8), or run `chcp 65001` first. |
