#!/usr/bin/env python3
"""把 Stillnoise 推到 App Store Connect 的「待提交审核」状态。

脚本只做准备工作：注册 Bundle ID、校验 App 记录、创建 1.0 版本、写入 39 种语言的
名称/副标题/关键词/描述/促销文本、上传截图、设为免费、开放全部地区、填写年龄分级、
绑定构建，最后创建 reviewSubmission 并把版本加入其中。

**它不会提交审核**：reviewSubmission 保持 submitted=false，提交按钮留给人工点击。

用法：
    export ASC_KEY_ID=...            # App Store Connect API Key ID
    export ASC_ISSUER_ID=...         # Issuer ID
    export ASC_PRIVATE_KEY_FILE=...  # AuthKey_XXXX.p8 路径（也可用 ASC_PRIVATE_KEY）
    python3 scripts/asc-publish.py

可选环境变量（审核联系方式，缺省则跳过该步骤）：
    ASC_REVIEW_FIRST_NAME / ASC_REVIEW_LAST_NAME / ASC_REVIEW_PHONE / ASC_REVIEW_EMAIL
    ASC_REVIEW_NOTES

注意：App 记录本身无法通过 API 创建（/v1/apps 只有 GET/PATCH），必须先在
App Store Connect 网页里用 com.coffic.stillnoise 建好 App，脚本才能继续。
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
METADATA = ROOT / "marketing/AppStoreMetadata/appstore-metadata.json"
SCREENSHOTS = ROOT / "marketing/AppStoreScreenshots"
BASE = "https://api.appstoreconnect.apple.com"
SCREENSHOT_DISPLAY_TYPE = "APP_DESKTOP"
PLATFORM = "MAC_OS"
BASE_TERRITORY = "USA"

AGE_RATING_NONE = {
    "alcoholTobaccoOrDrugUseOrReferences": "NONE",
    "contests": "NONE",
    "gamblingSimulated": "NONE",
    "gunsOrOtherWeapons": "NONE",
    "medicalOrTreatmentInformation": "NONE",
    "profanityOrCrudeHumor": "NONE",
    "sexualContentGraphicAndNudity": "NONE",
    "sexualContentOrNudity": "NONE",
    "horrorOrFearThemes": "NONE",
    "matureOrSuggestiveThemes": "NONE",
    "violenceCartoonOrFantasy": "NONE",
    "violenceRealisticProlongedGraphicOrSadistic": "NONE",
    "violenceRealistic": "NONE",
}
AGE_RATING_FALSE = {
    "advertising": False,
    "datingAndRelationships": False,
    "gambling": False,
    "healthOrWellnessTopics": False,
    "lootBox": False,
    "messagingAndChat": False,
    "parentalControls": False,
    "ageAssurance": False,
    "sharedLocation": False,
    "socialMedia": False,
    "socialMediaAgeRestricted": False,
    "unrestrictedWebAccess": False,
    "userGeneratedContent": False,
}


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def der_to_raw(der: bytes) -> bytes:
    index = 2
    if der[1] & 0x80:
        index = 2 + (der[1] & 0x7F)

    def read_int(pos: int) -> tuple[bytes, int]:
        if der[pos] != 0x02:
            raise ValueError("unexpected DER structure")
        length = der[pos + 1]
        start = pos + 2
        return der[start:start + length], start + length

    r, index = read_int(index)
    s, _ = read_int(index)
    return r.lstrip(b"\x00").rjust(32, b"\x00") + s.lstrip(b"\x00").rjust(32, b"\x00")


class ASCError(Exception):
    def __init__(self, status: int, method: str, path: str, detail: str) -> None:
        super().__init__("HTTP %s %s %s\n%s" % (status, method, path, detail))
        self.status = status
        self.detail = detail


class ASC:
    def __init__(self) -> None:
        self.key_id = os.environ["ASC_KEY_ID"]
        self.issuer_id = os.environ["ASC_ISSUER_ID"]
        key_file = os.environ.get("ASC_PRIVATE_KEY_FILE")
        if key_file:
            self.private_key = pathlib.Path(key_file).read_text(encoding="utf-8")
        else:
            self.private_key = os.environ["ASC_PRIVATE_KEY"].replace("\\n", "\n")
        self._token = ""
        self._token_expiry = 0.0

    def token(self) -> str:
        now = time.time()
        if self._token and now < self._token_expiry:
            return self._token
        header = b64url(json.dumps({"alg": "ES256", "kid": self.key_id, "typ": "JWT"}).encode())
        payload = b64url(json.dumps({
            "iss": self.issuer_id,
            "iat": int(now),
            "exp": int(now) + 900,
            "aud": "appstoreconnect-v1",
        }).encode())
        signing_input = ("%s.%s" % (header, payload)).encode()
        with tempfile.NamedTemporaryFile("w", suffix=".p8", delete=False) as handle:
            handle.write(self.private_key)
            key_path = handle.name
        try:
            der = subprocess.run(
                ["openssl", "dgst", "-sha256", "-sign", key_path],
                input=signing_input,
                capture_output=True,
                check=True,
            ).stdout
        finally:
            os.unlink(key_path)
        self._token = "%s.%s" % (signing_input.decode(), b64url(der_to_raw(der)))
        self._token_expiry = now + 600
        return self._token

    def request(self, method: str, path: str, body: dict | None = None, params: dict | None = None) -> dict:
        url = BASE + path
        if params:
            url += "?" + urllib.parse.urlencode(params, doseq=True)
        data = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(
            url,
            data=data,
            method=method,
            headers={
                "Authorization": "Bearer " + self.token(),
                "Content-Type": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=180) as response:
                payload = response.read()
                return json.loads(payload) if payload else {}
        except urllib.error.HTTPError as error:
            detail = error.read().decode()[:4000]
            raise ASCError(error.code, method, path, detail)

    def get(self, path: str, params: dict | None = None) -> dict:
        return self.request("GET", path, params=params)

    def post(self, path: str, body: dict) -> dict:
        return self.request("POST", path, body)

    def patch(self, path: str, body: dict) -> dict:
        return self.request("PATCH", path, body)

    def paginate(self, path: str, params: dict | None = None) -> list[dict]:
        items: list[dict] = []
        query = dict(params or {})
        query.setdefault("limit", 200)
        while True:
            page = self.get(path, query)
            items.extend(page.get("data", []))
            next_link = page.get("links", {}).get("next")
            if not next_link:
                return items
            parsed = urllib.parse.urlparse(next_link)
            query = {k: v for k, v in urllib.parse.parse_qsl(parsed.query)}

    def upload(self, url: str, method: str, headers: list[dict], chunk: bytes) -> None:
        request = urllib.request.Request(
            url,
            data=chunk,
            method=method,
            headers={item["name"]: item["value"] for item in headers},
        )
        with urllib.request.urlopen(request, timeout=300):
            pass


def log(message: str) -> None:
    print(message, flush=True)


def relationship(kind: str, identifier: str) -> dict:
    return {"data": {"type": kind, "id": identifier}}


def ensure_bundle_id(asc: ASC, identifier: str) -> None:
    found = asc.get("/v1/bundleIds", {"filter[identifier]": identifier}).get("data", [])
    if found:
        log("Bundle ID 已存在：%s" % identifier)
        return
    asc.post("/v1/bundleIds", {
        "data": {
            "type": "bundleIds",
            "attributes": {"name": "Stillnoise", "platform": "MAC_OS", "identifier": identifier},
        }
    })
    log("已注册 Bundle ID：%s" % identifier)


def find_app(asc: ASC, bundle_id: str, app_id: str | None) -> dict:
    if app_id:
        return asc.get("/v1/apps/%s" % app_id)["data"]
    found = asc.get("/v1/apps", {"filter[bundleId]": bundle_id, "limit": 1}).get("data", [])
    if not found:
        raise SystemExit(
            "App Store Connect 里还没有 %s 的 App 记录。\n"
            "App 记录无法通过 API 创建，请先在 https://appstoreconnect.apple.com/apps 新建 App：\n"
            "  平台：macOS；名称：Stillnoise；Bundle ID：%s；SKU：stillnoise；主语言：English (U.S.)\n"
            "建好后重新运行本脚本。" % (bundle_id, bundle_id)
        )
    return found[0]


def ensure_version(asc: ASC, app_id: str, version_string: str, copyright_text: str) -> dict:
    versions = asc.get("/v1/apps/%s/appStoreVersions" % app_id, {
        "filter[platform]": PLATFORM,
        "filter[versionString]": version_string,
        "limit": 1,
    }).get("data", [])
    if versions:
        version = versions[0]
    else:
        version = asc.post("/v1/appStoreVersions", {
            "data": {
                "type": "appStoreVersions",
                "attributes": {"platform": PLATFORM, "versionString": version_string},
                "relationships": {"app": relationship("apps", app_id)},
            }
        })["data"]
        log("已创建版本 %s" % version_string)
    if version["attributes"].get("copyright") != copyright_text:
        asc.patch("/v1/appStoreVersions/%s" % version["id"], {
            "data": {
                "type": "appStoreVersions",
                "id": version["id"],
                "attributes": {"copyright": copyright_text},
            }
        })
    return version


def app_info_id(asc: ASC, app_id: str) -> str:
    infos = asc.get("/v1/apps/%s/appInfos" % app_id, {"limit": 1}).get("data", [])
    if not infos:
        raise SystemExit("找不到 appInfo，App 记录可能尚未初始化完成。")
    return infos[0]["id"]


def ensure_info_localizations(asc: ASC, info_id: str, meta: dict) -> None:
    existing = {
        item["attributes"]["locale"]: item
        for item in asc.paginate("/v1/appInfos/%s/appInfoLocalizations" % info_id)
    }
    for locale, entry in meta["locales"].items():
        attributes = {
            "name": entry["name"],
            "subtitle": entry["subtitle"],
            "privacyPolicyUrl": meta["privacyPolicyUrl"],
        }
        if locale in existing:
            asc.patch("/v1/appInfoLocalizations/%s" % existing[locale]["id"], {
                "data": {
                    "type": "appInfoLocalizations",
                    "id": existing[locale]["id"],
                    "attributes": attributes,
                }
            })
        else:
            asc.post("/v1/appInfoLocalizations", {
                "data": {
                    "type": "appInfoLocalizations",
                    "attributes": dict(attributes, locale=locale),
                    "relationships": {"appInfo": relationship("appInfos", info_id)},
                }
            })
    log("名称/副标题/隐私政策链接已写入 %d 种语言" % len(meta["locales"]))


def ensure_version_localizations(asc: ASC, version_id: str, meta: dict) -> dict[str, str]:
    existing = {
        item["attributes"]["locale"]: item
        for item in asc.paginate("/v1/appStoreVersions/%s/appStoreVersionLocalizations" % version_id)
    }
    ids: dict[str, str] = {}
    for locale, entry in meta["locales"].items():
        attributes = {
            "description": entry["description"],
            "keywords": entry["keywords"],
            "promotionalText": entry["promotionalText"],
            "supportUrl": meta["supportUrl"],
            "marketingUrl": meta["marketingUrl"],
        }
        if locale in existing:
            localization_id = existing[locale]["id"]
            asc.patch("/v1/appStoreVersionLocalizations/%s" % localization_id, {
                "data": {
                    "type": "appStoreVersionLocalizations",
                    "id": localization_id,
                    "attributes": attributes,
                }
            })
        else:
            localization_id = asc.post("/v1/appStoreVersionLocalizations", {
                "data": {
                    "type": "appStoreVersionLocalizations",
                    "attributes": {"locale": locale, "supportUrl": meta["supportUrl"]},
                    "relationships": {"appStoreVersion": relationship("appStoreVersions", version_id)},
                }
            })["data"]["id"]
            asc.patch("/v1/appStoreVersionLocalizations/%s" % localization_id, {
                "data": {
                    "type": "appStoreVersionLocalizations",
                    "id": localization_id,
                    "attributes": attributes,
                }
            })
        ids[locale] = localization_id
    log("描述/关键词/促销文本已写入 %d 种语言" % len(meta["locales"]))
    return ids


def ensure_screenshot_set(asc: ASC, localization_id: str) -> str:
    sets = asc.paginate("/v1/appStoreVersionLocalizations/%s/appScreenshotSets" % localization_id)
    for item in sets:
        if item["attributes"]["screenshotDisplayType"] == SCREENSHOT_DISPLAY_TYPE:
            return item["id"]
    return asc.post("/v1/appScreenshotSets", {
        "data": {
            "type": "appScreenshotSets",
            "attributes": {"screenshotDisplayType": SCREENSHOT_DISPLAY_TYPE},
            "relationships": {
                "appStoreVersionLocalization": relationship("appStoreVersionLocalizations", localization_id),
            },
        }
    })["data"]["id"]


def upload_screenshot(asc: ASC, set_id: str, path: pathlib.Path) -> None:
    payload = path.read_bytes()
    created = asc.post("/v1/appScreenshots", {
        "data": {
            "type": "appScreenshots",
            "attributes": {"fileName": path.name, "fileSize": len(payload)},
            "relationships": {"appScreenshotSet": relationship("appScreenshotSets", set_id)},
        }
    })["data"]
    for operation in created["attributes"]["uploadOperations"]:
        chunk = payload[operation["offset"]:operation["offset"] + operation["length"]]
        asc.upload(operation["url"], operation["method"], operation.get("requestHeaders", []), chunk)
    asc.patch("/v1/appScreenshots/%s" % created["id"], {
        "data": {
            "type": "appScreenshots",
            "id": created["id"],
            "attributes": {"uploaded": True, "sourceFileChecksum": hashlib.md5(payload).hexdigest()},
        }
    })


def ensure_screenshots(asc: ASC, localization_ids: dict[str, str]) -> None:
    total = 0
    for locale, localization_id in localization_ids.items():
        directory = SCREENSHOTS / locale
        if not directory.is_dir():
            continue
        set_id = ensure_screenshot_set(asc, localization_id)
        uploaded = {
            item["attributes"]["fileName"]
            for item in asc.paginate("/v1/appScreenshotSets/%s/appScreenshots" % set_id)
        }
        for path in sorted(directory.glob("*.png")):
            if path.name in uploaded:
                continue
            upload_screenshot(asc, set_id, path)
            total += 1
    log("截图上传完成，本次新增 %d 张" % total)


def ensure_price(asc: ASC, app_id: str) -> None:
    existing = asc.get("/v1/apps/%s/appPriceSchedule" % app_id)
    if existing.get("data"):
        log("价格已设置，跳过")
        return
    points = asc.paginate("/v1/apps/%s/appPricePoints" % app_id, {
        "filter[territory]": BASE_TERRITORY,
        "fields[appPricePoints]": "customerPrice",
        "limit": 200,
    })
    free = [p for p in points if float(p["attributes"]["customerPrice"]) == 0.0]
    if not free:
        raise SystemExit("找不到免费价格点，请手动在 App Store Connect 设置价格。")
    asc.post("/v1/appPriceSchedules", {
        "data": {
            "type": "appPriceSchedules",
            "relationships": {
                "app": relationship("apps", app_id),
                "baseTerritory": relationship("territories", BASE_TERRITORY),
                "manualPrices": {"data": [{"type": "appPrices", "id": "${price1}"}]},
            },
        },
        "included": [
            {
                "type": "appPrices",
                "id": "${price1}",
                "attributes": {"startDate": None, "endDate": None},
                "relationships": {"appPricePoint": relationship("appPricePoints", free[0]["id"])},
            },
            {"type": "territories", "id": BASE_TERRITORY},
        ],
    })
    log("价格已设为免费（基准地区 %s）" % BASE_TERRITORY)


def ensure_availability(asc: ASC, app_id: str) -> None:
    existing = asc.get("/v1/apps/%s/appAvailabilityV2" % app_id)
    if existing.get("data"):
        log("地区可用性已存在，跳过（请在网页确认没有遗漏地区）")
        return
    territories = [item["id"] for item in asc.paginate("/v1/territories")]
    references = []
    included = []
    for index, code in enumerate(territories):
        local_id = "${availability-%d}" % index
        references.append({"type": "territoryAvailabilities", "id": local_id})
        included.append({
            "type": "territoryAvailabilities",
            "id": local_id,
            "attributes": {"available": True},
            "relationships": {"territory": relationship("territories", code)},
        })
    asc.post("/v2/appAvailabilities", {
        "data": {
            "type": "appAvailabilities",
            "attributes": {"availableInNewTerritories": True},
            "relationships": {
                "app": relationship("apps", app_id),
                "territoryAvailabilities": {"data": references},
            },
        },
        "included": included,
    })
    log("已开放 %d 个地区（含未来新增地区）" % len(territories))


def ensure_age_rating(asc: ASC, info_id: str) -> None:
    declaration = asc.get("/v1/appInfos/%s/ageRatingDeclaration" % info_id).get("data")
    if not declaration:
        log("年龄分级声明不存在，跳过（请在网页填写）")
        return
    asc.patch("/v1/ageRatingDeclarations/%s" % declaration["id"], {
        "data": {
            "type": "ageRatingDeclarations",
            "id": declaration["id"],
            "attributes": dict(AGE_RATING_NONE, **AGE_RATING_FALSE),
        }
    })
    log("年龄分级已填为无敏感内容")


def ensure_review_detail(asc: ASC, version_id: str) -> None:
    contact = {
        "contactFirstName": os.environ.get("ASC_REVIEW_FIRST_NAME"),
        "contactLastName": os.environ.get("ASC_REVIEW_LAST_NAME"),
        "contactPhone": os.environ.get("ASC_REVIEW_PHONE"),
        "contactEmail": os.environ.get("ASC_REVIEW_EMAIL"),
        "notes": os.environ.get("ASC_REVIEW_NOTES"),
        "demoAccountRequired": False,
    }
    if not all(contact[key] for key in ("contactFirstName", "contactLastName", "contactPhone", "contactEmail")):
        log("未提供审核联系方式（ASC_REVIEW_*），跳过；提交前需在网页补齐")
        return
    attributes = {key: value for key, value in contact.items() if value is not None}
    existing = asc.get("/v1/appStoreVersions/%s/appStoreReviewDetail" % version_id).get("data")
    if existing:
        asc.patch("/v1/appStoreReviewDetails/%s" % existing["id"], {
            "data": {"type": "appStoreReviewDetails", "id": existing["id"], "attributes": attributes},
        })
    else:
        asc.post("/v1/appStoreReviewDetails", {
            "data": {
                "type": "appStoreReviewDetails",
                "attributes": attributes,
                "relationships": {"appStoreVersion": relationship("appStoreVersions", version_id)},
            }
        })
    log("审核联系方式已写入")


def upload_build(asc: ASC, app_id: str, pkg: pathlib.Path, short_version: str, build_version: str) -> None:
    payload = pkg.read_bytes()
    upload = asc.post("/v1/buildUploads", {
        "data": {
            "type": "buildUploads",
            "attributes": {
                "cfBundleShortVersionString": short_version,
                "cfBundleVersion": build_version,
                "platform": PLATFORM,
            },
            "relationships": {"app": relationship("apps", app_id)},
        }
    })["data"]
    upload_file = asc.post("/v1/buildUploadFiles", {
        "data": {
            "type": "buildUploadFiles",
            "attributes": {
                "assetType": "ASSET",
                "fileName": pkg.name,
                "fileSize": len(payload),
                "uti": "com.apple.pkg",
            },
            "relationships": {"buildUpload": relationship("buildUploads", upload["id"])},
        }
    })["data"]
    for operation in upload_file["attributes"]["uploadOperations"]:
        chunk = payload[operation["offset"]:operation["offset"] + operation["length"]]
        asc.upload(operation["url"], operation["method"], operation.get("requestHeaders", []), chunk)
    checksum = hashlib.md5(payload).hexdigest()
    asc.patch("/v1/buildUploadFiles/%s" % upload_file["id"], {
        "data": {
            "type": "buildUploadFiles",
            "id": upload_file["id"],
            "attributes": {
                "uploaded": True,
                "sourceFileChecksums": {
                    "file": {"hash": checksum, "algorithm": "MD5"},
                    "composite": {"hash": checksum, "algorithm": "MD5"},
                },
            },
        }
    })
    log("已上传 %s（%.1f MB），等待 Apple 处理…" % (pkg.name, len(payload) / 1024 / 1024))
    for _ in range(180):
        state = asc.get("/v1/buildUploads/%s" % upload["id"])["data"]["attributes"]["state"]
        if state.get("state") == "COMPLETE":
            log("构建处理完成")
            return
        if state.get("state") == "FAILED":
            raise SystemExit("构建处理失败：%s" % json.dumps(state, ensure_ascii=False))
        time.sleep(20)
    raise SystemExit("构建处理超时，稍后重新运行脚本以绑定构建")


def bind_build(asc: ASC, app_id: str, version_id: str) -> str | None:
    builds = asc.get("/v1/apps/%s/builds" % app_id, {
        "sort": "-uploadedDate",
        "limit": 10,
        "fields[builds]": "version,processingState,uploadedDate",
    }).get("data", [])
    usable = [b for b in builds if b["attributes"].get("processingState") == "VALID"]
    if not usable:
        log("还没有可用构建：请先用 Xcode 或 altool 上传 .pkg，再重新运行本脚本")
        return None
    build = usable[0]
    asc.patch("/v1/appStoreVersions/%s/relationships/build" % version_id, relationship("builds", build["id"]))
    log("已绑定构建 %s（%s）" % (build["attributes"]["version"], build["id"]))
    return build["id"]


def ensure_category(asc: ASC, info_id: str, category_id: str) -> None:
    asc.patch("/v1/appInfos/%s" % info_id, {
        "data": {
            "type": "appInfos",
            "id": info_id,
            "relationships": {"primaryCategory": relationship("appCategories", category_id)},
        }
    })
    log("主分类已设为 %s" % category_id)


def ensure_content_rights(asc: ASC, app_id: str) -> None:
    asc.patch("/v1/apps/%s" % app_id, {
        "data": {
            "type": "apps",
            "id": app_id,
            "attributes": {"contentRightsDeclaration": "DOES_NOT_USE_THIRD_PARTY_CONTENT"},
        }
    })
    log("内容版权声明已设为不使用第三方内容")


def ensure_review_submission(asc: ASC, app_id: str, version_id: str) -> str:
    for submission in asc.paginate("/v1/apps/%s/reviewSubmissions" % app_id, {"filter[platform]": PLATFORM}):
        items = asc.paginate("/v1/reviewSubmissions/%s/items" % submission["id"])
        if any(item.get("relationships", {}).get("appStoreVersion", {}).get("data", {}).get("id") == version_id
               for item in items):
            return submission["id"]
    submission = asc.post("/v1/reviewSubmissions", {
        "data": {
            "type": "reviewSubmissions",
            "attributes": {"platform": PLATFORM},
            "relationships": {"app": relationship("apps", app_id)},
        }
    })["data"]
    asc.post("/v1/reviewSubmissionItems", {
        "data": {
            "type": "reviewSubmissionItems",
            "relationships": {
                "reviewSubmission": relationship("reviewSubmissions", submission["id"]),
                "appStoreVersion": relationship("appStoreVersions", version_id),
            },
        }
    })
    return submission["id"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--bundle-id", default="com.coffic.stillnoise")
    parser.add_argument("--app-id", default=os.environ.get("ASC_APP_ID"))
    parser.add_argument("--version", default="1.0")
    parser.add_argument("--pkg", help="要上传的 App Store .pkg；提供后先上传构建再绑定")
    parser.add_argument("--build-version", default="1")
    parser.add_argument("--skip-screenshots", action="store_true")
    parser.add_argument("--skip-price", action="store_true")
    parser.add_argument("--skip-availability", action="store_true")
    parser.add_argument("--category", default="HEALTH_AND_FITNESS")
    args = parser.parse_args()

    meta = json.loads(METADATA.read_text(encoding="utf-8"))
    asc = ASC()

    try:
        ensure_bundle_id(asc, args.bundle_id)
        app = find_app(asc, args.bundle_id, args.app_id)
        app_id = app["id"]
        log("App：%s（%s）" % (app["attributes"].get("name"), app_id))

        version = ensure_version(asc, app_id, args.version, meta["copyright"])
        version_id = version["id"]
        info_id = app_info_id(asc, app_id)

        ensure_category(asc, info_id, args.category)
        ensure_content_rights(asc, app_id)
        ensure_info_localizations(asc, info_id, meta)
        localization_ids = ensure_version_localizations(asc, version_id, meta)
        if not args.skip_screenshots:
            ensure_screenshots(asc, localization_ids)
        if not args.skip_price:
            ensure_price(asc, app_id)
        if not args.skip_availability:
            ensure_availability(asc, app_id)
        ensure_age_rating(asc, info_id)
        ensure_review_detail(asc, version_id)
        if args.pkg:
            upload_build(asc, app_id, pathlib.Path(args.pkg).resolve(), args.version, args.build_version)
        bind_build(asc, app_id, version_id)
        submission_id = ensure_review_submission(asc, app_id, version_id)
    except ASCError as error:
        if "APP_DATA_USAGES_REQUIRED" in error.detail:
            raise SystemExit(
                "App 隐私问卷尚未发布。App Privacy 只能在 App Store Connect 网页填写：\n"
                "  App → App 隐私 → 本 App 不收集数据 → 保存并发布，然后重新运行本脚本。"
            )
        raise SystemExit(str(error))

    log("")
    log("已到「待提交审核」状态，未提交。")
    log("App Store Connect：https://appstoreconnect.apple.com/apps/%s/distribution/macos/version" % app_id)
    log("reviewSubmission：%s" % submission_id)
    log("仍需人工完成：App 隐私（网页）、出口合规问答（如提示）、点击「提交以供审核」。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
