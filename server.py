#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
قدرات — سيرفر محلي + قاعدة بيانات SQLite
==========================================
- يقدّم الموقع (index.html + images) على الشبكة المحلية.
- يحفظ الأسئلة والأقسام والمجلدات والإجابات في قاعدة بيانات SQL واحدة
  (qudrat.db) لذلك تظهر نفس البيانات من أي متصفح أو جهاز.

التشغيل:
    python3 server.py            # المنفذ 8000 (أو أول منفذ متاح)
    python3 server.py 8080       # منفذ مخصص

لا يحتاج أي مكتبات خارجية — Python 3 فقط.
"""

import csv
import io
import json
import os
import re
import socket
import sqlite3
import sys
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get("QUDRA_DB", BASE_DIR / "qudrat.db"))
DATA_DIR = BASE_DIR / "data"
QUESTIONS_JSON = DATA_DIR / "questions.json"
SECTIONS_JSON = DATA_DIR / "sections.json"
ANSWER_KEY_JSON = DATA_DIR / "answer_key.json"
FOLDERS_SEED_JSON = DATA_DIR / "folders_seed.json"
LEGACY_ANSWERS_JSON = DATA_DIR / "legacy_answers.json"
PLATFORM_QUIZZES_JSON = DATA_DIR / "platform_quizzes.json"

DB_LOCK = threading.Lock()


# ---------------------------------------------------------------------------
# قاعدة البيانات
# ---------------------------------------------------------------------------
SCHEMA = """
PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;

CREATE TABLE IF NOT EXISTS sections (
    section_num      INTEGER PRIMARY KEY,
    section_label    TEXT,
    section_name     TEXT,
    section_short    TEXT,
    questions_count  INTEGER DEFAULT 0,
    passages_count   INTEGER DEFAULT 0,
    page             INTEGER,
    google_form_url  TEXT,
    source           TEXT,
    verified         INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS questions (
    id              INTEGER PRIMARY KEY,
    section_num     INTEGER NOT NULL REFERENCES sections(section_num),
    page            INTEGER,
    type            TEXT,
    question        TEXT NOT NULL,
    passage_id      TEXT,
    passage_text    TEXT,
    google_form_url TEXT,
    correct         TEXT,
    explanation     TEXT
);
CREATE INDEX IF NOT EXISTS idx_questions_section ON questions(section_num);
CREATE INDEX IF NOT EXISTS idx_questions_type    ON questions(type);

CREATE TABLE IF NOT EXISTS options (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    question_id INTEGER NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    label       TEXT NOT NULL,
    text        TEXT NOT NULL,
    position    INTEGER NOT NULL,
    UNIQUE(question_id, label)
);
CREATE INDEX IF NOT EXISTS idx_options_question ON options(question_id);

CREATE TABLE IF NOT EXISTS folders (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS folder_questions (
    folder_id   INTEGER NOT NULL REFERENCES folders(id) ON DELETE CASCADE,
    question_id INTEGER NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    added_at    TEXT NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (folder_id, question_id)
);

CREATE TABLE IF NOT EXISTS answers (
    question_id INTEGER PRIMARY KEY REFERENCES questions(id) ON DELETE CASCADE,
    answer      TEXT,
    note        TEXT,
    updated_at  TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS settings (
    key   TEXT PRIMARY KEY,
    value TEXT
);
"""


def db():
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


@contextmanager
def db_conn():
    """اتصال يُغلق دائماً بعد الاستخدام (مع commit/rollback تلقائي)."""
    conn = db()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def to_int(value, default=None):
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return default


def clean_correct(value):
    """'None' النصية في الملفات القديمة تعني: لا توجد إجابة معلم."""
    if value is None:
        return None
    text = str(value).strip()
    if text.lower() in ("", "none", "null", "nan"):
        return None
    return text


def ensure_question_columns(conn):
    """إضافة أعمدة إجابة المعلم والشرح لقواعد البيانات القديمة."""
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(questions)")}
    if "correct" not in cols:
        conn.execute("ALTER TABLE questions ADD COLUMN correct TEXT")
    if "explanation" not in cols:
        conn.execute("ALTER TABLE questions ADD COLUMN explanation TEXT")


def seed_answer_key(conn):
    """إجابات المعلم + الشروحات من النسخة السابقة."""
    if not ANSWER_KEY_JSON.exists():
        return 0
    data = json.loads(ANSWER_KEY_JSON.read_text(encoding="utf-8"))
    count = 0
    for qid, value in data.items():
        correct = clean_correct(value.get("correct"))
        explanation = (value.get("explanation") or "").strip() or None
        if not correct and not explanation:
            continue
        qid = to_int(qid)
        if qid is None:
            continue
        cur = conn.execute(
            "UPDATE questions SET correct=?, explanation=? WHERE id=?",
            (correct, explanation, qid))
        count += cur.rowcount
    return count


def seed_folders(conn):
    """المجلدات القديمة (مجلدي، 1-50، 50-100، ...)."""
    if not FOLDERS_SEED_JSON.exists():
        return 0, 0
    data = json.loads(FOLDERS_SEED_JSON.read_text(encoding="utf-8"))
    links = 0
    for name, ids in data.items():
        name = str(name).strip()[:60]
        if not name:
            continue
        conn.execute("INSERT OR IGNORE INTO folders(name) VALUES (?)", (name,))
        row = conn.execute("SELECT id FROM folders WHERE name=?", (name,)).fetchone()
        if not row:
            continue
        fid = row["id"]
        for qid in ids or []:
            qid = to_int(qid)
            if qid is None:
                continue
            if not conn.execute("SELECT 1 FROM questions WHERE id=?", (qid,)).fetchone():
                continue
            cur = conn.execute(
                "INSERT OR IGNORE INTO folder_questions(folder_id, question_id) VALUES (?,?)",
                (fid, qid))
            links += cur.rowcount
    return len(data), links


def seed_legacy_answers(conn):
    """إجاباتك المحفوظة سابقاً في localStorage."""
    if not LEGACY_ANSWERS_JSON.exists():
        return 0
    data = json.loads(LEGACY_ANSWERS_JSON.read_text(encoding="utf-8"))
    count = 0
    for qid, value in data.items():
        correct = clean_correct(value.get("correct"))
        explanation = (value.get("explanation") or "").strip() or None
        if not correct and not explanation:
            continue
        qid = to_int(qid)
        if qid is None:
            continue
        if not conn.execute("SELECT 1 FROM questions WHERE id=?", (qid,)).fetchone():
            continue
        cur = conn.execute(
            """INSERT OR IGNORE INTO answers(question_id, answer, note, updated_at)
               VALUES (?,?,?,datetime('now'))""",
            (qid, correct, explanation))
        count += cur.rowcount
    return count


def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with DB_LOCK, db_conn() as conn:
        conn.executescript(SCHEMA)
        ensure_question_columns(conn)

        # مجلد افتراضي
        conn.execute("INSERT OR IGNORE INTO folders(name) VALUES ('مجلدي')")

        seeded = conn.execute("SELECT COUNT(*) AS c FROM questions").fetchone()["c"]
        if not seeded:
            print("⏳ تهيئة قاعدة البيانات من data/questions.json و data/sections.json ...")
            sections = json.loads(SECTIONS_JSON.read_text(encoding="utf-8"))
            questions = json.loads(QUESTIONS_JSON.read_text(encoding="utf-8"))

            for s in sections:
                conn.execute(
                    """INSERT OR REPLACE INTO sections
                       (section_num, section_label, section_name, section_short,
                        questions_count, passages_count, page, google_form_url, source, verified)
                       VALUES (?,?,?,?,?,?,?,?,?,?)""",
                    (
                        to_int(s.get("section_num")),
                        s.get("section_label"),
                        s.get("section_name"),
                        s.get("section_short"),
                        to_int(s.get("questions_count"), 0),
                        to_int(s.get("passages_count"), 0),
                        to_int(s.get("page")),
                        s.get("google_form_url"),
                        s.get("source"),
                        1 if s.get("verified") else 0,
                    ),
                )

            for q in questions:
                qid = to_int(q.get("id"))
                sec = to_int(q.get("section_num"))
                if qid is None or sec is None:
                    continue
                conn.execute(
                    """INSERT OR REPLACE INTO questions
                       (id, section_num, page, type, question, passage_id,
                        passage_text, google_form_url)
                       VALUES (?,?,?,?,?,?,?,?)""",
                    (
                        qid,
                        sec,
                        to_int(q.get("page"), 0),
                        q.get("type"),
                        q.get("question") or "",
                        None if q.get("passage_id") is None else str(q.get("passage_id")),
                        q.get("passage_text"),
                        q.get("google_form_url"),
                    ),
                )
                for pos, opt in enumerate(q.get("options") or [], start=1):
                    label = str(opt.get("label") or "").strip()
                    if not label:
                        continue
                    conn.execute(
                        """INSERT OR REPLACE INTO options(question_id, label, text, position)
                           VALUES (?,?,?,?)""",
                        (qid, label, opt.get("text") or "", pos),
                    )
            conn.commit()
            print(f"✅ تم إدخال {len(questions)} سؤال و {len(sections)} قسم في {DB_PATH.name}")
        else:
            print(f"ℹ️ قاعدة البيانات موجودة: {seeded} سؤال")

        answer_key_count = seed_answer_key(conn)
        if answer_key_count:
            print(f"✅ إجابات المعلم/الشروحات: {answer_key_count} سؤال")

        folder_count, folder_links = seed_folders(conn)
        if folder_count:
            print(f"✅ المجلدات: {folder_count} مجلد و {folder_links} رابط سؤال")

        legacy_count = seed_legacy_answers(conn)
        if legacy_count:
            print(f"✅ إجاباتك القديمة: {legacy_count} سؤال")

        conn.commit()


# ---------------------------------------------------------------------------
# استعلامات الـ API
# ---------------------------------------------------------------------------
def fetch_bootstrap():
    with DB_LOCK, db_conn() as conn:
        sections = [dict(r) for r in conn.execute(
            "SELECT * FROM sections ORDER BY section_num")]
        section_names = {s["section_num"]: s["section_name"] for s in sections}
        questions = []
        opts_by_q = {}
        for r in conn.execute("SELECT * FROM options ORDER BY question_id, position, id"):
            opts_by_q.setdefault(r["question_id"], []).append(
                {"label": r["label"], "text": r["text"]})

        for r in conn.execute("SELECT * FROM questions ORDER BY id"):
            item = dict(r)
            item["options"] = opts_by_q.get(r["id"], [])
            item["section_name"] = section_names.get(r["section_num"])
            questions.append(item)

        folders = []
        for f in conn.execute("SELECT * FROM folders ORDER BY id"):
            ids = [r["question_id"] for r in conn.execute(
                "SELECT question_id FROM folder_questions WHERE folder_id=? ORDER BY added_at, question_id",
                (f["id"],))]
            folders.append({"id": f["id"], "name": f["name"], "question_ids": ids})

        answers = {}
        for r in conn.execute("SELECT * FROM answers"):
            answers[str(r["question_id"])] = {
                "correct": r["answer"] or "",
                "explanation": r["note"] or "",
                "updated_at": r["updated_at"],
            }

        stats = {
            "questions": conn.execute("SELECT COUNT(*) c FROM questions").fetchone()["c"],
            "sections": conn.execute("SELECT COUNT(*) c FROM sections").fetchone()["c"],
            "answers": conn.execute("SELECT COUNT(*) c FROM answers").fetchone()["c"],
            "folders": conn.execute("SELECT COUNT(*) c FROM folders").fetchone()["c"],
        }

    return {
        "sections": sections,
        "questions": questions,
        "folders": folders,
        "answers": answers,
        "stats": stats,
    }


def upsert_answer(question_id, correct, explanation):
    correct = clean_correct(correct) or ""
    explanation = (explanation or "").strip()
    with DB_LOCK, db_conn() as conn:
        if not correct and not explanation:
            conn.execute("DELETE FROM answers WHERE question_id=?", (question_id,))
            conn.commit()
            return None
        conn.execute(
            """INSERT INTO answers(question_id, answer, note, updated_at)
               VALUES (?,?,?,?)
               ON CONFLICT(question_id) DO UPDATE SET
                 answer=excluded.answer,
                 note=excluded.note,
                 updated_at=excluded.updated_at""",
            (question_id, correct or None, explanation or None,
             datetime.now(timezone.utc).isoformat(timespec="seconds")),
        )
        conn.commit()
        r = conn.execute("SELECT * FROM answers WHERE question_id=?", (question_id,)).fetchone()
    return {
        "correct": r["answer"] or "",
        "explanation": r["note"] or "",
        "updated_at": r["updated_at"],
    }


def list_folders():
    with DB_LOCK, db_conn() as conn:
        out = []
        for f in conn.execute("SELECT * FROM folders ORDER BY id"):
            ids = [r["question_id"] for r in conn.execute(
                "SELECT question_id FROM folder_questions WHERE folder_id=? ORDER BY added_at, question_id",
                (f["id"],))]
            out.append({"id": f["id"], "name": f["name"], "question_ids": ids})
    return out


def create_folder(name):
    name = (name or "").strip()[:60]
    if not name:
        raise ValueError("اسم المجلد مطلوب")
    with DB_LOCK, db_conn() as conn:
        exists = conn.execute("SELECT * FROM folders WHERE name=?", (name,)).fetchone()
        if exists:
            raise KeyError("المجلد موجود مسبقاً")
        cur = conn.execute("INSERT INTO folders(name) VALUES (?)", (name,))
        conn.commit()
        return {"id": cur.lastrowid, "name": name, "question_ids": []}


def delete_folder(folder_id):
    with DB_LOCK, db_conn() as conn:
        f = conn.execute("SELECT * FROM folders WHERE id=?", (folder_id,)).fetchone()
        if not f:
            raise KeyError("المجلد غير موجود")
        if f["name"] == "مجلدي":
            raise PermissionError("لا يمكن حذف المجلد الافتراضي")
        conn.execute("DELETE FROM folders WHERE id=?", (folder_id,))
        conn.commit()
    return {"deleted": folder_id}


def rename_folder(folder_id, name):
    name = (name or "").strip()[:60]
    if not name:
        raise ValueError("اسم المجلد مطلوب")
    with DB_LOCK, db_conn() as conn:
        f = conn.execute("SELECT * FROM folders WHERE id=?", (folder_id,)).fetchone()
        if not f:
            raise KeyError("المجلد غير موجود")
        if f["name"] == "مجلدي":
            raise PermissionError("لا يمكن تغيير اسم المجلد الافتراضي")
        conn.execute("UPDATE folders SET name=? WHERE id=?", (name, folder_id))
        conn.commit()
    return {"id": folder_id, "name": name}


def folder_add(folder_id, question_id):
    with DB_LOCK, db_conn() as conn:
        if not conn.execute("SELECT 1 FROM folders WHERE id=?", (folder_id,)).fetchone():
            raise KeyError("المجلد غير موجود")
        if not conn.execute("SELECT 1 FROM questions WHERE id=?", (question_id,)).fetchone():
            raise KeyError("السؤال غير موجود")
        conn.execute(
            "INSERT OR IGNORE INTO folder_questions(folder_id, question_id) VALUES (?,?)",
            (folder_id, question_id))
        conn.commit()
    return {"folder_id": folder_id, "question_id": question_id, "added": True}


def folder_remove(folder_id, question_id):
    with DB_LOCK, db_conn() as conn:
        conn.execute(
            "DELETE FROM folder_questions WHERE folder_id=? AND question_id=?",
            (folder_id, question_id))
        conn.commit()
    return {"folder_id": folder_id, "question_id": question_id, "removed": True}


def folder_clear(folder_id):
    with DB_LOCK, db_conn() as conn:
        conn.execute("DELETE FROM folder_questions WHERE folder_id=?", (folder_id,))
        conn.commit()
    return {"folder_id": folder_id, "cleared": True}


def dump_sql():
    with DB_LOCK, db_conn() as conn:
        return "\n".join(conn.iterdump())


def answers_csv():
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["question_id", "section_num", "page", "type", "answer", "note", "updated_at"])
    with DB_LOCK, db_conn() as conn:
        for r in conn.execute(
                """SELECT q.id, q.section_num, q.page, q.type,
                          a.answer, a.note, a.updated_at
                   FROM answers a JOIN questions q ON q.id = a.question_id
                   ORDER BY q.id"""):
            writer.writerow([r["id"], r["section_num"], r["page"], r["type"],
                             r["answer"] or "", r["note"] or "", r["updated_at"]])
    return "\ufeff" + buf.getvalue()  # BOM حتى تفتح العربية بشكل صحيح في Excel


# ---------------------------------------------------------------------------
# صفحة فتح روابط الاختبارات دفعة واحدة (/links)
# ---------------------------------------------------------------------------
def platform_links():
    """يرجع (روابط الأقسام المرقمة، روابط المراجعة) من ملف قائمة الاختبارات."""
    if not PLATFORM_QUIZZES_JSON.exists():
        return [], []
    quizzes = json.loads(PLATFORM_QUIZZES_JSON.read_text(encoding="utf-8"))
    seen, sections, review = set(), [], []
    for quiz in quizzes:
        topic_id = to_int(quiz.get("topic_id"))
        if topic_id is None or topic_id in seen:
            continue
        seen.add(topic_id)
        title = (quiz.get("title") or "").strip()
        link = ("https://hadafak-ehab.com/front/ar/dashboard/my-courses/"
                f"{quiz.get('course_id')}/chapters/{quiz.get('chapter_id')}"
                f"/classes/{quiz.get('class_id')}/quizzes/{topic_id}")
        num = None
        match = re.match(r"\s*(\d{1,3})", title)
        if match:
            num = int(match.group(1))
        elif title.startswith("قسم"):
            digits = "".join(ch for ch in title.split()[1] if ch.isdigit()) if len(title.split()) > 1 else ""
            num = to_int(digits)
        if num is not None:
            sections.append((num, link))
        else:
            review.append(link)
    sections.sort()
    return sections, review


LINKS_PER_BATCH = 10


def links_page(with_review=True):
    sections, review = platform_links()
    if not sections:
        return ("<html dir='rtl'><meta charset='utf-8'><body style='font-family:sans-serif'>"
                "<h2>لا توجد روابط محفوظة</h2><p>شغّل <code>python3 exam_links.py --refresh</code> أولاً.</p></body></html>")

    blocks = []
    for i in range(0, len(sections), LINKS_PER_BATCH):
        chunk = sections[i:i + LINKS_PER_BATCH]
        blocks.append((f"الأقسام {chunk[0][0]}–{chunk[-1][0]}", chunk))
    if with_review:
        for i in range(0, len(review), LINKS_PER_BATCH):
            chunk = review[i:i + LINKS_PER_BATCH]
            start = i + 1
            blocks.append((f"المراجعة {start}–{start + len(chunk) - 1}",
                           [(None, u) for u in chunk]))

    cards = []
    for idx, (title, chunk) in enumerate(blocks, start=1):
        links_html = "\n".join(
            f'<a class="lnk" href="{url}" target="_blank" rel="noopener">'
            f'{"" if num is None else str(num) + " — "}{url.split("/quizzes/")[-1]}</a>'
            for num, url in chunk)
        cards.append(f"""
        <section class="batch" id="b{idx}" data-key="{title}">
          <div class="head">
            <h2><span class="bno">{idx}</span> {title}</h2>
            <span class="count">{len(chunk)} روابط</span>
          </div>
          <div class="actions">
            <button class="primary" onclick="openBatch('b{idx}',0)">فتح الدفعة ({len(chunk)})</button>
            <button class="ghost" onclick="openBatch('b{idx}',3)">فتح 3</button>
            <button class="ghost mark" onclick="toggleDone('b{idx}')">تم ✓</button>
          </div>
          <div class="result"></div>
          <details><summary>عرض الروابط</summary>{links_html}</details>
        </section>""")

    total = len(sections) + (len(review) if with_review else 0)
    extra = "" if with_review else (
        "<p style=\"max-width:820px;margin:18px auto;font-size:.9rem\">"
        "<a href=\"/links?review=1\" style=\"color:var(--acc)\">"
        f"إظهار المراجعة وبنك الأسئلة ({len(review)} رابط)</a></p>")
    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>روابط الاختبارات — 10 في كل دفعة</title>
<style>
  :root{{--bg:#0f172a;--card:#1b2537;--line:#2c3a52;--txt:#e8eef8;--muted:#9fb0c9;--acc:#38bdf8;--ok:#22c55e;--warn:#f59e0b}}
  *{{box-sizing:border-box}}
  body{{margin:0;padding:16px;background:var(--bg);color:var(--txt);
        font-family:'IBM Plex Sans Arabic','Noto Naskh Arabic',system-ui,sans-serif}}
  header{{max-width:820px;margin:0 auto 16px}}
  h1{{font-size:1.3rem;margin:0 0 8px}}
  .hint{{background:var(--card);border:1px solid var(--line);border-radius:12px;
         padding:12px 14px;font-size:.9rem;line-height:1.9;color:var(--muted)}}
  .hint b{{color:var(--txt)}}
  .hint code{{background:#0b1220;padding:1px 5px;border-radius:5px;color:var(--acc)}}
  .topnav{{display:flex;gap:8px;flex-wrap:wrap;margin:0 0 12px;max-width:820px}}
  .topnav a,.topnav button{{background:var(--card);border:1px solid var(--line);color:var(--txt);
        border-radius:10px;padding:9px 13px;font-family:inherit;font-size:.88rem;font-weight:700;
        text-decoration:none;cursor:pointer}}
  .topnav a:hover,.topnav button:hover{{border-color:var(--acc)}}
  .progress{{max-width:820px;margin:0 auto 14px;background:var(--card);border:1px solid var(--line);
        border-radius:12px;padding:11px 14px;font-size:.9rem}}
  .pbar{{height:8px;background:#0b1220;border-radius:999px;overflow:hidden;margin-top:8px}}
  .pbar i{{display:block;height:100%;background:var(--ok);width:0;transition:width .25s}}
  .batch{{max-width:820px;margin:0 auto 14px;background:var(--card);
          border:1px solid var(--line);border-radius:14px;padding:14px;transition:.2s}}
  .batch.next{{border-color:var(--acc);box-shadow:0 0 0 2px rgba(56,189,248,.22)}}
  .batch.done{{opacity:.55;border-color:var(--ok)}}
  .head{{display:flex;justify-content:space-between;align-items:center;gap:8px}}
  .head h2{{font-size:1rem;margin:0;display:flex;align-items:center;gap:8px}}
  .bno{{display:inline-grid;place-items:center;width:1.7rem;height:1.7rem;border-radius:50%;
        background:var(--line);font-size:.8rem;flex-shrink:0}}
  .batch.done .bno{{background:var(--ok);color:#062a1c}}
  .count{{color:var(--muted);font-size:.82rem;white-space:nowrap}}
  .actions{{display:flex;gap:8px;margin-top:11px;flex-wrap:wrap}}
  button{{font-family:inherit;font-size:.95rem;font-weight:700;border-radius:10px;
          padding:12px 16px;border:1px solid transparent;cursor:pointer}}
  .primary{{background:var(--acc);color:#062033;flex:1;min-width:170px}}
  .ghost{{background:transparent;color:var(--txt);border-color:var(--line)}}
  .mark{{color:var(--ok);border-color:var(--ok)}}
  .batch.done .mark{{background:var(--ok);color:#062a1c}}
  .result{{font-size:.85rem;margin-top:8px;min-height:1.2em}}
  .result.ok{{color:var(--ok)}} .result.warn{{color:var(--warn)}}
  details{{margin-top:10px}}
  summary{{cursor:pointer;color:var(--acc);font-size:.88rem}}
  .lnk{{display:block;padding:9px 4px;color:var(--muted);text-decoration:none;
        border-bottom:1px dashed var(--line);font-size:.82rem;word-break:break-all}}
  .lnk:last-child{{border-bottom:none}}
  #toast.show{{opacity:1}}
</style>
</head>
<body>
<header>
  <h1>روابط الاختبارات — 10 في كل دفعة</h1>
  <div class="topnav">
    <a href="/">🏠 بنك الأسئلة والمجلدات</a>
    <button onclick="gotoNext()">⤵️ روح للدفعة الجاية</button>
    <button onclick="resetDone()">↺ تصفير التقدّم</button>
  </div>
  <div class="hint">
    <b>قبل ما تبدأ (مرة واحدة على التابلت):</b> اسمح بالنوافذ المنبثقة لهذا الموقع.<br>
    في Chrome: اضغط 🔒 أو ⚙️ جانب العنوان → <b>الأذونات</b> → <b>النوافذ المنبثقة وإعادة التوجيه</b> → <b>السماح</b>.<br>
    بعدها دوس <b>فتح الدفعة (10)</b> وهتفتح 10 تابات مرة واحدة. جرّب زرار <b>فتح 3</b> الأول للتجربة.
  </div>
</header>

<div class="progress">
  <div id="prog">خلصت 0 من {len(blocks)} دفعة</div>
  <div class="pbar"><i id="bar"></i></div>
</div>

{''.join(cards)}

<p style="max-width:820px;margin:18px auto;color:var(--muted);font-size:.84rem">
  الإجمالي: {total} رابط — {len(blocks)} دفعة (10 روابط لكل دفعة).
</p>
{extra}
<script>
const KEY = 'qudrat_links_done_v2';
const TOTAL = {len(blocks)};
let done = new Set(JSON.parse(localStorage.getItem(KEY) || '[]'));

function save() {{ localStorage.setItem(KEY, JSON.stringify([...done])); }}
function refresh() {{
  document.getElementById('prog').textContent = `خلصت ${{done.size}} من ${{TOTAL}} دفعة`;
  document.getElementById('bar').style.width = (TOTAL ? Math.round(done.size / TOTAL * 100) : 0) + '%';
  document.querySelectorAll('.batch').forEach(b => b.classList.toggle('done', done.has(b.dataset.key)));
  const next = document.querySelector('.batch:not(.done)');
  document.querySelectorAll('.batch').forEach(b => b.classList.toggle('next', b === next));
}}
function toggleDone(id) {{
  const box = document.getElementById(id);
  const k = box.dataset.key;
  if (done.has(k)) done.delete(k); else done.add(k);
  save(); refresh();
}}
function gotoNext() {{
  const next = document.querySelector('.batch:not(.done)');
  if (!next) {{ alert('خلصت كل الدفعات 🎉'); return; }}
  next.scrollIntoView({{behavior:'smooth', block:'center'}});
}}
function resetDone() {{
  if (!confirm('تصفير التقدّم؟ (الروابط مش هتتغير)')) return;
  done = new Set(); save(); refresh(); toast('اتصفّر التقدّم');
}}
function toast(msg) {{
  const el = document.getElementById('toast');
  el.textContent = msg; el.classList.add('show');
  setTimeout(() => el.classList.remove('show'), 1800);
}}
function openBatch(id, limit) {{
  const box = document.getElementById(id);
  const all = [...box.querySelectorAll('a.lnk')].map(a => a.href);
  let urls = limit ? all.slice(0, limit) : all;
  let opened = 0;
  urls.forEach(u => {{ const w = window.open(u, '_blank'); if (w) opened++; }});
  const out = box.querySelector('.result');
  if (opened < urls.length) {{
    out.className = 'result warn';
    out.textContent = `اتفتح ${{opened}} من ${{urls.length}} — المتصفح منع الباقي. اسمح بالنوافذ المنبثقة لهذا الموقع ثم أعد المحاولة.`;
  }} else {{
    out.className = 'result ok';
    out.textContent = `اتفتح ${{opened}} رابط ✅`;
    if (!limit) {{ done.add(box.dataset.key); save(); refresh(); }}
  }}
}}
refresh();
</script>
<div id="toast" style="position:fixed;bottom:1.3rem;left:50%;transform:translateX(-50%);
  background:var(--ok);color:#062a1c;padding:.6rem 1rem;border-radius:999px;font-weight:800;
  font-size:.85rem;opacity:0;transition:.25s;pointer-events:none"></div>
</body>
</html>"""


# ---------------------------------------------------------------------------
# HTTP
# ---------------------------------------------------------------------------
class Handler(SimpleHTTPRequestHandler):
    server_version = "QudratSQL/1.0"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(BASE_DIR), **kwargs)

    # ---- helpers ---------------------------------------------------------
    def send_json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_error_json(self, status, message):
        self.send_json({"ok": False, "error": message}, status=status)

    def read_json(self):
        length = to_int(self.headers.get("Content-Length"), 0) or 0
        raw = self.rfile.read(length) if length else b"{}"
        if not raw:
            return {}
        try:
            return json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise ValueError("JSON غير صالح")

    def log_message(self, fmt, *args):
        # اجعل السجل أقل إزعاجاً
        try:
            text = fmt % args
        except Exception:
            text = " ".join(str(a) for a in args)
        if "/api/" in text:
            return
        super().log_message(fmt, *args)

    # ---- GET -------------------------------------------------------------
    def do_GET(self):
        path = urlparse(self.path).path

        if path == "/api/health":
            return self.send_json({"ok": True, "db": str(DB_PATH), "time": datetime.now().isoformat()})
        if path == "/api/bootstrap":
            return self.send_json(fetch_bootstrap())
        if path == "/api/stats":
            return self.send_json(fetch_bootstrap()["stats"])
        if path == "/api/folders":
            return self.send_json({"folders": list_folders()})
        if path == "/api/answers":
            return self.send_json(fetch_bootstrap()["answers"])
        if path == "/api/export.sql":
            return self.send_text(dump_sql(), "qudrat.sql", "application/sql; charset=utf-8")
        if path == "/api/export/answers.csv":
            return self.send_text(answers_csv(), "answers.csv", "text/csv; charset=utf-8")
        if path in ("/links", "/links/"):
            query = urlparse(self.path).query
            return self.send_html(links_page(with_review="review=1" in query))

        # منع تحميل ملفات السيرفر/قاعدة البيانات
        if path.startswith("/data/") or path.endswith((".py", ".db", ".db-wal", ".db-shm")):
            return self.send_error(404, "Not found")

        return super().do_GET()

    def send_text(self, text, filename, content_type):
        body = text.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_html(self, html):
        body = html.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    # ---- POST ------------------------------------------------------------
    def do_POST(self):
        path = urlparse(self.path).path
        try:
            if path == "/api/folders":
                data = self.read_json()
                return self.send_json(create_folder(data.get("name")), status=201)

            parts = [p for p in path.split("/") if p]
            # /api/folders/<id>/questions
            if len(parts) == 4 and parts[:2] == ["api", "folders"] and parts[3] == "questions":
                data = self.read_json()
                return self.send_json(folder_add(int(parts[2]), int(data.get("question_id"))), status=201)

            return self.send_error_json(404, "المسار غير موجود")
        except ValueError as e:
            return self.send_error_json(400, str(e))
        except KeyError as e:
            return self.send_error_json(404, str(e).strip("'"))
        except Exception as e:  # noqa: BLE001
            return self.send_error_json(500, f"خطأ داخلي: {e}")

    # ---- PUT -------------------------------------------------------------
    def do_PUT(self):
        path = urlparse(self.path).path
        parts = [p for p in path.split("/") if p]
        try:
            if len(parts) == 3 and parts[:2] == ["api", "answers"]:
                qid = int(parts[2])
                data = self.read_json()
                saved = upsert_answer(qid, data.get("correct"), data.get("explanation"))
                return self.send_json({"ok": True, "answer": saved})

            if len(parts) == 3 and parts[:2] == ["api", "folders"]:
                data = self.read_json()
                return self.send_json(rename_folder(int(parts[2]), data.get("name")))

            return self.send_error_json(404, "المسار غير موجود")
        except ValueError as e:
            return self.send_error_json(400, str(e))
        except KeyError as e:
            return self.send_error_json(404, str(e).strip("'"))
        except PermissionError as e:
            return self.send_error_json(403, str(e))
        except Exception as e:  # noqa: BLE001
            return self.send_error_json(500, f"خطأ داخلي: {e}")

    # ---- DELETE ----------------------------------------------------------
    def do_DELETE(self):
        path = urlparse(self.path).path
        parts = [p for p in path.split("/") if p]
        try:
            if len(parts) == 3 and parts[:2] == ["api", "answers"]:
                with DB_LOCK, db_conn() as conn:
                    conn.execute("DELETE FROM answers WHERE question_id=?", (int(parts[2]),))
                    conn.commit()
                return self.send_json({"ok": True})

            if len(parts) == 3 and parts[:2] == ["api", "folders"]:
                return self.send_json(delete_folder(int(parts[2])))

            if len(parts) == 4 and parts[:2] == ["api", "folders"] and parts[3] == "questions":
                return self.send_json(folder_clear(int(parts[2])))

            if len(parts) == 5 and parts[:2] == ["api", "folders"] and parts[3] == "questions":
                return self.send_json(folder_remove(int(parts[2]), int(parts[4])))

            return self.send_error_json(404, "المسار غير موجود")
        except ValueError as e:
            return self.send_error_json(400, str(e))
        except KeyError as e:
            return self.send_error_json(404, str(e).strip("'"))
        except PermissionError as e:
            return self.send_error_json(403, str(e))
        except Exception as e:  # noqa: BLE001
            return self.send_error_json(500, f"خطأ داخلي: {e}")


def lan_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except OSError:
        return "127.0.0.1"


def pick_port(preferred):
    if preferred:
        return int(preferred)
    for port in range(8000, 8011):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                s.bind(("0.0.0.0", port))
                return port
            except OSError:
                continue
    return 8000


def main():
    init_db()
    port = pick_port(sys.argv[1] if len(sys.argv) > 1 else None)
    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    ip = lan_ip()
    print("")
    print("=" * 62)
    print("  ✅ قدرات — السيرفر يعمل الآن")
    print("=" * 62)
    print(f"  🖥️  على هذا الجهاز : http://localhost:{port}")
    print(f"  🖥️  مباشرة          : http://127.0.0.1:{port}")
    print(f"  📱 على نفس الشبكة : http://{ip}:{port}")
    print(f"  🗄️  قاعدة البيانات : {DB_PATH}")
    print("")
    print("  أوقف السيرفر بـ Ctrl+C")
    print("=" * 62)
    print("")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n👋 تم إيقاف السيرفر")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
