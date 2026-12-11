#!/usr/bin/env bash
# macOS: يمكن النقر المزدوج على هذا الملف لتشغيل الموقع.
cd "$(dirname "$0")"
exec ./start.sh "$@"
