#!/usr/bin/env bash
set -euo pipefail

# Enforce 'use client' directive on all .tsx files under app/ directory
# Event: PostToolUse | Matcher: Write|Edit | Action: SOFT REMIND
#
# Exception: the server-component page.tsx of a dynamic route (a [param] directory)
# that exports generateStaticParams(). Next.js rejects that export from a 'use client'
# file under `output: 'export'`, so such a file must NOT start with 'use client'.

source "$(dirname "$0")/_lib.sh"

FILE_PATH=$(get_file_path)

if [ -z "$FILE_PATH" ]; then
  exit 0
fi

# Only check .tsx files under app/ directory
case "$FILE_PATH" in
  *.tsx) ;;
  *) exit 0 ;;
esac

case "$FILE_PATH" in
  */app/*) ;;
  *) exit 0 ;;
esac

# Skip non-source directories
if is_skip_path "$FILE_PATH"; then
  exit 0
fi

# Skip server component files (layouts at any nesting level, not-found)
BASENAME=$(basename "$FILE_PATH")
case "$BASENAME" in
  layout.tsx|not-found.tsx) exit 0 ;;
esac

if [ ! -f "$FILE_PATH" ]; then
  exit 0
fi

# Check if the file starts with 'use client' (allowing leading whitespace/newlines)
FIRST_CODE_LINE=$(grep -m1 -v '^\s*$' "$FILE_PATH" 2>/dev/null || echo "")

HAS_USE_CLIENT=0
case "$FIRST_CODE_LINE" in
  *"'use client'"*|*'"use client"'*) HAS_USE_CLIENT=1 ;;
esac

# Narrow exception: <...>/app/**/[param]/**/page.tsx exporting generateStaticParams
IS_STATIC_PARAMS_PAGE=0
if [ "$BASENAME" = "page.tsx" ]; then
  case "$FILE_PATH" in
    */app/*\[*\]*/page.tsx)
      if grep -Eq '^[[:space:]]*export[[:space:]]+(async[[:space:]]+)?(function|const)[[:space:]]+generateStaticParams\b' "$FILE_PATH"; then
        IS_STATIC_PARAMS_PAGE=1
      fi
      ;;
  esac
fi

if [ "$IS_STATIC_PARAMS_PAGE" = "1" ]; then
  if [ "$HAS_USE_CLIENT" = "1" ]; then
    emit_context "⚠️ ProtoForge: 匯出 generateStaticParams() 的動態路由 page.tsx 必須是 server component，請移除 'use client'，並把畫面移到另一個 'use client' 的 View 元件（見 PAGE_PATTERNS.md → Detail Page）。"
  fi
  exit 0
fi

if [ "$HAS_USE_CLIENT" = "1" ]; then
  exit 0
fi

emit_context "⚠️ ProtoForge: 此檔案缺少 'use client' 指令。Prototype 中 app/ 下的 .tsx 頁面/元件必須以 'use client' 開頭，否則 Next.js App Router 會將其視為 server component，使用 useState/useCallback 時會 runtime crash。（例外：動態路由中匯出 generateStaticParams() 的 page.tsx 為 server component，不可加 'use client'。）"

exit 0
