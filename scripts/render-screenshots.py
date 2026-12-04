#!/usr/bin/env python3
"""渲染 App Store 截图海报（每种 ASC 语言 5 张，2560x1600）。

文案全部取自 Packages/PluginWhiteNoise/Resources/Localizable.xcstrings，
不在本脚本里硬编码翻译，因此截图语言与 App 内语言保持一致。

用法：
    python3 scripts/render-screenshots.py            # 全部语言
    python3 scripts/render-screenshots.py en-US ja   # 指定 ASC 语言
"""

from __future__ import annotations

import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parent.parent
CATALOG = ROOT / "Packages/PluginWhiteNoise/Resources/Localizable.xcstrings"
ICON = ROOT / "marketing/src/assets/stillnoise-icon.png"
OUTPUT = ROOT / "marketing/AppStoreScreenshots"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

WIDTH, HEIGHT, SCALE = 1280, 800, 2

# ASC 语言 -> catalog 语言
LOCALE_MAP = {
    "ar-SA": "ar",
    "ca": "ca",
    "cs": "cs",
    "da": "da",
    "de-DE": "de",
    "el": "el",
    "en-AU": "en",
    "en-CA": "en",
    "en-GB": "en",
    "en-US": "en",
    "es-ES": "es",
    "es-MX": "es-419",
    "fi": "fi",
    "fr-CA": "fr-CA",
    "fr-FR": "fr",
    "he": "he",
    "hi": "hi",
    "hr": "hr",
    "hu": "hu",
    "id": "id",
    "it": "it",
    "ja": "ja",
    "ko": "ko",
    "ms": "ms",
    "nl-NL": "nl",
    "no": "nb",
    "pl": "pl",
    "pt-BR": "pt-BR",
    "pt-PT": "pt-PT",
    "ro": "ro",
    "ru": "ru",
    "sk": "sk",
    "sv": "sv",
    "th": "th",
    "tr": "tr",
    "uk": "uk",
    "vi": "vi",
    "zh-Hans": "zh-Hans",
    "zh-Hant": "zh-Hant",
}

RTL = {"ar", "he"}

CSS = """
*{box-sizing:border-box;margin:0;padding:0}
html{background:#0A0F22}
html,body{width:%(w)dpx;height:%(h)dpx;overflow:hidden}
body{
  font-family:-apple-system,"SF Pro Display","PingFang SC","Hiragino Sans","Apple SD Gothic Neo",
    "Noto Sans","Noto Sans Arabic","Noto Sans Devanagari","Noto Sans Thai",sans-serif;
  color:#F3F5FF;
  background-color:#0A0F22;
  background-image:
    radial-gradient(900px 520px at 78%% 8%%, rgba(124,140,255,.34), transparent 62%%),
    radial-gradient(760px 520px at 8%% 96%%, rgba(86,204,242,.20), transparent 60%%),
    linear-gradient(160deg,#0A0F22 0%%,#131A36 52%%,#0B1024 100%%);
  display:flex;align-items:center;justify-content:center;
  padding:64px 72px;
}
.frame{width:100%%;height:100%%;display:flex;align-items:center;gap:56px}
.frame.hero{flex-direction:column;justify-content:center;gap:26px;text-align:center}
.copy{flex:1 1 0;min-width:0;display:flex;flex-direction:column;gap:20px}
.kicker{font-size:19px;letter-spacing:.14em;text-transform:uppercase;color:#8E9BFF;font-weight:600}
h1{font-size:%(h1)dpx;line-height:1.12;font-weight:700;letter-spacing:-.01em}
.hero h1{font-size:76px}
p.sub{font-size:%(sub)dpx;line-height:1.45;color:#B4BCE0;max-width:560px}
.hero p.sub{max-width:820px;margin:0 auto}
.icon{width:196px;height:196px;border-radius:44px;box-shadow:0 28px 70px rgba(0,0,0,.45)}
.pills{display:flex;gap:14px;flex-wrap:wrap;justify-content:center}
.pill{padding:11px 22px;border-radius:999px;background:rgba(255,255,255,.08);
  border:1px solid rgba(255,255,255,.14);font-size:20px;color:#DDE3FF}
.window{flex:0 0 512px;background:rgba(15,20,40,.86);border:1px solid rgba(255,255,255,.10);
  border-radius:22px;padding:22px;display:flex;flex-direction:column;gap:14px;
  box-shadow:0 34px 90px rgba(0,0,0,.5)}
.card{background:#1B2343;border-radius:16px;padding:18px;display:flex;flex-direction:column;gap:14px}
.card.tight{gap:10px}
.row{display:flex;align-items:center;gap:12px}
.dot{width:34px;height:34px;border-radius:10px;background:linear-gradient(140deg,#7C8CFF,#56CCF2);flex:0 0 auto}
.dot.muted{background:linear-gradient(140deg,#5A6388,#3C4468)}
.title{font-size:19px;font-weight:600}
.caption{font-size:15px;color:#A9B1D6}
.spacer{flex:1 1 auto}
.btn{background:linear-gradient(140deg,#7C8CFF,#5B6CF0);border-radius:11px;padding:12px 0;
  text-align:center;font-size:17px;font-weight:600}
.meter{display:flex;align-items:center;gap:10px}
.meter .caption{font-size:14px}
.bar{flex:1 1 auto;height:7px;border-radius:99px;background:rgba(255,255,255,.12);overflow:hidden}
.bar i{display:block;height:100%%;border-radius:99px;background:linear-gradient(90deg,#7C8CFF,#56CCF2)}
.toggle{width:46px;height:27px;border-radius:99px;background:rgba(255,255,255,.16);position:relative;flex:0 0 auto}
.toggle.on{background:#7C8CFF}
.toggle::after{content:"";position:absolute;top:3px;left:3px;width:21px;height:21px;border-radius:50%%;background:#fff}
.toggle.on::after{left:22px}
.wave{display:flex;align-items:flex-end;gap:5px;height:76px}
.wave span{flex:1 1 auto;border-radius:4px;background:linear-gradient(180deg,#56CCF2,#7C8CFF);opacity:.85}
.seg{display:flex;gap:8px}
.seg span{flex:1 1 0;text-align:center;padding:10px 0;border-radius:10px;font-size:15px;
  background:rgba(255,255,255,.07);color:#C6CDEE}
.seg span.on{background:#7C8CFF;color:#fff;font-weight:600}
.count{font-size:17px;color:#C6CDEE;font-variant-numeric:tabular-nums}
""" % {"w": WIDTH, "h": HEIGHT, "h1": 52, "sub": 23}

WAVE_HEIGHTS = [18, 34, 52, 28, 64, 42, 74, 50, 30, 58, 82, 46, 26, 62, 38, 70, 44, 24, 56, 36, 66, 30, 48, 22]


def load_catalog() -> dict:
    return json.loads(CATALOG.read_text(encoding="utf-8"))


def make_translator(catalog: dict, lang: str):
    def t(key: str, *args: int) -> str:
        entry = catalog["strings"][key]
        value = entry["localizations"].get(lang, entry["localizations"]["en"])["stringUnit"]["value"]
        for arg in args:
            value = value.replace("%lld", str(arg))
        return value

    return t


def html(body: str, lang: str, direction: str) -> str:
    return (
        "<!doctype html><html lang=\"%s\" dir=\"%s\"><head><meta charset=\"utf-8\">"
        "<style>%s</style></head><body>%s</body></html>" % (lang, direction, CSS, body)
    )


def frame_hero(t) -> str:
    return """
<div class="frame hero">
  <img class="icon" src="icon.png">
  <h1>Stillnoise</h1>
  <p class="sub">%s</p>
  <div class="pills"><span class="pill">%s</span><span class="pill">%s</span><span class="pill">%s</span></div>
</div>""" % (t("Real-time generated white, pink and brown noise for focus and sleep."),
             t("White Noise"), t("Pink Noise"), t("Brown Noise"))


def master_card(t, percent: int = 70) -> str:
    return """
<div class="card">
  <div class="row">
    <div class="dot"></div>
    <div><div class="title">%s</div><div class="caption">%s</div></div>
    <div class="spacer"></div>
  </div>
  <div class="btn">%s</div>
  <div class="meter"><span class="caption">%s</span><div class="bar"><i style="width:%d%%"></i></div><span class="caption">%d%%</span></div>
</div>""" % (t("White Noise"), t("Playing"), t("Stop"), t("Master Volume"), percent, percent)


def frame_synthesis(t) -> str:
    bars = "".join('<span style="height:%dpx"></span>' % h for h in WAVE_HEIGHTS)
    return """
<div class="frame">
  <div class="copy">
    <div class="kicker">Stillnoise</div>
    <h1>%s</h1>
    <p class="sub">%s</p>
  </div>
  <div class="window">%s<div class="wave">%s</div></div>
</div>""" % (t("Real-time Synthesis"),
             t("Frame-by-frame generation via AVAudioEngine, no audio files, truly seamless."),
             master_card(t), bars)


def frame_mixer(t) -> str:
    rows = []
    for name, desc, percent in (
        ("White Noise", "Equal energy across all frequencies", 82),
        ("Pink Noise", "Equal energy per octave, softer", 54),
        ("Brown Noise", "Deeper, low-frequency rumble", 38),
    ):
        rows.append("""
<div class="card tight">
  <div class="row">
    <div><div class="title">%s</div><div class="caption">%s</div></div>
    <div class="spacer"></div>
    <div class="toggle on"></div>
  </div>
  <div class="bar"><i style="width:%d%%"></i></div>
</div>""" % (t(name), t(desc), percent))
    return """
<div class="frame">
  <div class="copy">
    <div class="kicker">Stillnoise</div>
    <h1>%s</h1>
    <p class="sub">%s</p>
  </div>
  <div class="window">%s</div>
</div>""" % (t("Three-track Mixer"),
             t("Toggle white, pink and brown noise independently and blend with per-track volume."),
             "".join(rows))


def frame_timer(t) -> str:
    segs = "".join(
        '<span class="%s">%s</span>' % ("on" if minutes == 30 else "", t("%lld min", minutes) if minutes else t("Off"))
        for minutes in (15, 30, 60, 0)
    )
    return """
<div class="frame">
  <div class="copy">
    <div class="kicker">Stillnoise</div>
    <h1>%s</h1>
    <p class="sub">%s</p>
  </div>
  <div class="window">
    %s
    <div class="card">
      <div class="row"><div class="dot"></div><div class="title">%s</div><div class="spacer"></div><div class="count">29:59</div></div>
      <div class="seg">%s</div>
    </div>
  </div>
</div>""" % (t("Sleep Timer"),
             t("Auto-stop after 15 / 30 / 60 minutes with a countdown."),
             master_card(t, 55), t("Sleep Timer"), segs)


def frame_music(t) -> str:
    bars = "".join('<span style="height:%dpx"></span>' % h for h in WAVE_HEIGHTS[::-1])
    return """
<div class="frame">
  <div class="copy">
    <div class="kicker">Stillnoise</div>
    <h1>%s</h1>
    <p class="sub">%s</p>
  </div>
  <div class="window">
    %s
    <div class="card tight">
      <div class="row"><div class="dot muted"></div><div class="caption">%s</div></div>
      <div class="wave">%s</div>
    </div>
  </div>
</div>""" % (t("Plays Along Your Music"),
             t("Mixes with other apps' audio without interrupting your music."),
             master_card(t, 60), t("Playing"), bars)


FRAMES = [
    ("01-hero", frame_hero),
    ("02-realtime-synthesis", frame_synthesis),
    ("03-three-track-mixer", frame_mixer),
    ("04-sleep-timer", frame_timer),
    ("05-plays-along-your-music", frame_music),
]


def render(locale: str, catalog: dict, workdir: pathlib.Path) -> list[pathlib.Path]:
    lang = LOCALE_MAP[locale]
    translator = make_translator(catalog, lang)
    direction = "rtl" if lang in RTL else "ltr"
    out_dir = OUTPUT / locale
    out_dir.mkdir(parents=True, exist_ok=True)
    icon_copy = workdir / "icon.png"
    if not icon_copy.exists():
        shutil.copyfile(ICON, icon_copy)
    profile = workdir / ("chrome-%s" % locale)
    written = []
    for name, builder in FRAMES:
        page = workdir / ("%s-%s.html" % (locale, name))
        page.write_text(html(builder(translator), lang, direction), encoding="utf-8")
        target = out_dir / ("%s.png" % name)
        subprocess.run(
            [
                CHROME,
                "--headless=new",
                "--disable-gpu",
                "--hide-scrollbars",
                "--no-first-run",
                "--run-all-compositor-stages-before-draw",
                "--virtual-time-budget=3000",
                "--user-data-dir=%s" % profile,
                "--force-device-scale-factor=%d" % SCALE,
                "--window-size=%d,%d" % (WIDTH, HEIGHT),
                "--screenshot=%s" % target,
                "file://%s" % page,
            ],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        if not target.exists():
            raise RuntimeError("渲染失败：%s" % target)
        written.append(target)
    return written


def main() -> int:
    if not pathlib.Path(CHROME).exists():
        print("未找到 Google Chrome：%s" % CHROME)
        return 1
    catalog = load_catalog()
    locales = sys.argv[1:] or list(LOCALE_MAP)
    unknown = [locale for locale in locales if locale not in LOCALE_MAP]
    if unknown:
        print("未知 ASC 语言：%s" % ", ".join(unknown))
        return 1
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="stillnoise-shots-") as tmp:
        workdir = pathlib.Path(tmp)
        with ThreadPoolExecutor(max_workers=3) as pool:
            results = list(pool.map(lambda locale: render(locale, catalog, workdir), locales))
    count = sum(len(items) for items in results)
    print("已渲染 %d 种语言，共 %d 张截图 -> %s" % (len(locales), count, OUTPUT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
