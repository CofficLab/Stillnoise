#!/bin/bash
# 回归测试：校验元数据 / 本地化检查脚本与 CI 版本脚本的关键行为。
set -uo pipefail

ROOT="${ROOT_OVERRIDE:-$(cd "$(dirname "$0")/../.." && pwd)}"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
fail=0

# 1) 仓库内元数据与本地化文件应通过校验。
if ! python3 "$ROOT/scripts/check-metadata.py" "$ROOT" > "$TMP/metadata.log" 2>&1; then
    echo "❌ 仓库元数据校验失败"
    cat "$TMP/metadata.log"
    fail=1
fi
if ! python3 "$ROOT/scripts/check-localizations.py" "$ROOT" > "$TMP/localizations.log" 2>&1; then
    echo "❌ 仓库本地化校验失败"
    cat "$TMP/localizations.log"
    fail=1
fi

# 2) 超长关键词应被拒绝。
mkdir -p "$TMP/bad-root/marketing/AppStoreMetadata"
python3 - "$TMP/bad-root/marketing/AppStoreMetadata/appstore-metadata.json" <<'PY'
import json
import pathlib
import sys

pathlib.Path(sys.argv[1]).write_text(json.dumps({
    "supportUrl": "https://example.com/",
    "marketingUrl": "https://example.com/",
    "privacyPolicyUrl": "https://example.com/privacy",
    "copyright": "© 2026-present Example",
    "locales": {
        "en-US": {
            "name": "Example",
            "subtitle": "Example",
            "keywords": "a" * 101,
            "promotionalText": "Example",
            "description": "Example",
        }
    },
}), encoding="utf-8")
PY
if python3 "$ROOT/scripts/check-metadata.py" "$TMP/bad-root" > /dev/null 2>&1; then
    echo "❌ 101 字符的关键词未被拒绝"
    fail=1
fi

# 3) 只覆盖部分语言的 catalog 应被拒绝。
mkdir -p "$TMP/bad-root/catalog"
cat > "$TMP/bad-root/catalog/Test.xcstrings" <<'JSON'
{
  "sourceLanguage": "en",
  "strings": {
    "Hello": {
      "localizations": {
        "en": { "stringUnit": { "state": "translated", "value": "Hello" } },
        "zh-Hans": { "stringUnit": { "state": "translated", "value": "你好" } }
      }
    }
  },
  "version": "1.1"
}
JSON
if python3 "$ROOT/scripts/check-localizations.py" "$TMP/bad-root" > /dev/null 2>&1; then
    echo "❌ 只覆盖两种语言的 catalog 未被拒绝"
    fail=1
fi

# 4) 没有 Packages 目录时，包测试脚本应跳过并以 0 退出。
mkdir -p "$TMP/empty-root/scripts"
cp "$ROOT/scripts/test-all-packages.sh" "$TMP/empty-root/scripts/"
if ! bash "$TMP/empty-root/scripts/test-all-packages.sh" > "$TMP/no-pkg.log" 2>&1; then
    echo "❌ 没有 Packages 目录时包测试脚本应成功退出"
    fail=1
fi
if ! grep -q "跳过" "$TMP/no-pkg.log"; then
    echo "❌ 没有输出跳过提示"
    fail=1
fi

# 5) calculate-version.sh 应基于 feat 提交把 v1.2.3 提升为 1.3.0。
VERSION_ROOT="$TMP/version-root"
mkdir -p "$VERSION_ROOT/.github/scripts" "$VERSION_ROOT/Stillnoise.xcodeproj"
cp "$ROOT/.github/scripts/bump-version.sh" "$ROOT/.github/scripts/calculate-version.sh" "$VERSION_ROOT/.github/scripts/"
printf '{\n  "MARKETING_VERSION": "1.2.3",\n}\n' > "$VERSION_ROOT/Stillnoise.xcodeproj/project.xcproj"
(
    cd "$VERSION_ROOT" || exit 1
    git init -q
    git config user.email test@example.com
    git config user.name test
    git add -A
    git commit -q -m "chore: init"
    git tag v1.2.3
    git commit -q --allow-empty -m "feat: new dashboard"
    bash .github/scripts/calculate-version.sh
) > "$TMP/version.log" 2>&1
actual="$(tail -1 "$TMP/version.log")"
if [ "$actual" != "1.3.0" ]; then
    echo "❌ calculate-version.sh 期望 1.3.0，实际 ${actual:-空}"
    cat "$TMP/version.log"
    fail=1
fi

if [ "$fail" -eq 0 ]; then
    echo "✅ 脚本行为测试通过"
fi
exit "$fail"
