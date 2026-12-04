#!/usr/bin/env python3
"""校验 App Store 元数据文件的硬性限制。

App Store Connect 的字段上限：名称 30、副标题 30、关键词 100、促销文本 170、
描述 4000。关键词用半角逗号分隔，逗号后的空格同样计入 100 字符上限。

用法：python3 scripts/check-metadata.py [根目录]
"""

import json
import pathlib
import sys

DEFAULT_ROOT = pathlib.Path(__file__).resolve().parent.parent
ROOT = pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else DEFAULT_ROOT
METADATA = ROOT / "marketing" / "AppStoreMetadata" / "appstore-metadata.json"

LIMITS = {
    "name": 30,
    "subtitle": 30,
    "keywords": 100,
    "promotionalText": 170,
    "description": 4000,
}
URL_FIELDS = ("supportUrl", "marketingUrl", "privacyPolicyUrl")


def main() -> int:
    if not METADATA.exists():
        print("ERROR: 缺少元数据文件 %s" % METADATA.relative_to(ROOT))
        return 1

    data = json.loads(METADATA.read_text(encoding="utf-8"))
    errors = []

    for field in URL_FIELDS:
        value = data.get(field, "")
        if not value.startswith("https://"):
            errors.append("%s: 必须以 https:// 开头，当前 %r" % (field, value))
    if not data.get("copyright", "").strip():
        errors.append("copyright: 为空")

    locales = data.get("locales", {})
    if not locales:
        errors.append("locales: 为空")

    for locale, fields in sorted(locales.items()):
        for field, limit in LIMITS.items():
            value = fields.get(field, "")
            if not value.strip():
                errors.append("%s.%s: 为空" % (locale, field))
                continue
            if len(value) > limit:
                errors.append("%s.%s: %d 个字符，超过 %d 上限" % (locale, field, len(value), limit))
        keywords = fields.get("keywords", "")
        if "，" in keywords:
            errors.append("%s.keywords: 使用了全角逗号" % locale)
        if ", " in keywords:
            errors.append("%s.keywords: 逗号后带空格，会额外占用字符" % locale)

    if errors:
        for error in errors:
            print("ERROR: %s" % error)
        return 1
    print("App Store 元数据校验通过（%d 种语言）" % len(locales))
    return 0


if __name__ == "__main__":
    sys.exit(main())
