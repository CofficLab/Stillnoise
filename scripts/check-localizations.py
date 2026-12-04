#!/usr/bin/env python3
"""校验仓库内所有 String Catalog 的语言覆盖完整。

Stillnoise 承诺 38 种界面语言。每条文案必须同时提供全部语言标签，
缺失任何一种都会让对应地区的用户看到英文回退。

用法：python3 scripts/check-localizations.py [根目录]
"""

import json
import pathlib
import sys

LANGUAGES = {
    "en", "ar", "ca", "cs", "da", "de", "el", "es", "es-419", "fi", "fr",
    "fr-CA", "he", "hi", "hr", "hu", "id", "it", "ja", "ko", "ms", "nb",
    "nl", "pl", "pt-BR", "pt-PT", "ro", "ru", "sk", "sv", "th", "tr", "uk",
    "vi", "zh-Hans", "zh-Hant", "zh-HK", "zh-TW",
}

DEFAULT_ROOT = pathlib.Path(__file__).resolve().parent.parent
ROOT = pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else DEFAULT_ROOT

IGNORED_PARTS = {".build", ".swiftpm", "build", "temp", "_PluginsArchive"}


def catalogs():
    for path in ROOT.rglob("*.xcstrings"):
        if IGNORED_PARTS & set(path.parts):
            continue
        yield path


def main():
    errors = []
    for path in catalogs():
        relative = path.relative_to(ROOT)
        data = json.loads(path.read_text(encoding="utf-8"))
        strings = data.get("strings", {})
        if not strings:
            continue
        for key, entry in strings.items():
            tags = set(entry.get("localizations", {}))
            unexpected = sorted(tags - LANGUAGES)
            if unexpected:
                errors.append(f"{relative}: {key!r} 含未预期语言 {unexpected}")
            missing = sorted(LANGUAGES - tags)
            if missing:
                errors.append(f"{relative}: {key!r} 缺少语言 {missing}")
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        print(f"{len(errors)} 处语言覆盖不完整")
        return 1
    print(f"所有 catalog 覆盖 {len(LANGUAGES)} 种语言")
    return 0


if __name__ == "__main__":
    sys.exit(main())
