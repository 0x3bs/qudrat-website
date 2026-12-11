#!/usr/bin/env bash
# تشغيل موقع قدرات — Linux / macOS
# الاستخدام:
#   ./start.sh            # المنفذ الافتراضي 8000 (أو أول منفذ متاح)
#   ./start.sh 8080       # منفذ مخصص

set -e
cd "$(dirname "$0")"

if command -v python3 >/dev/null 2>&1; then
  PY=python3
elif command -v python >/dev/null 2>&1; then
  PY=python
else
  echo "خطأ: Python 3 غير مثبت."
  echo "ثبّته من https://www.python.org/downloads/ ثم أعد المحاولة."
  exit 1
fi

exec "$PY" -u server.py "$@"
