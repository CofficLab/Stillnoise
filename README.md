# Stillnoise

Stillnoise is a focused macOS white-noise app: real-time generated white, pink and brown noise for focus and sleep — no audio files, no loops, no gaps.

📖 [中文版](README_zh.md) | English

[![Swift](https://img.shields.io/badge/Swift-6.0+-orange.svg)](https://swift.org)
[![macOS](https://img.shields.io/badge/macOS-14.0+-blue.svg)](https://developer.apple.com/macos/)
[![License](https://img.shields.io/badge/License-GPLv3-blue.svg)](LICENSE)

## ✨ Features

- **Real-time synthesis**: Noise is generated frame by frame with `AVAudioEngine`, so there is no audio file to loop and no seam to hear.
- **Three-track mixer**: Toggle white, pink and brown noise independently and blend them with per-track volume.
- **Sleep timer**: Auto-stop after 15 / 30 / 60 minutes with a live countdown.
- **Plays along your music**: Mixes with other apps' audio without interrupting what you are already listening to.
- **Route-change recovery**: Playback resumes automatically after an output-device or sample-rate change, and the UI stays in sync when it cannot.
- **Local by design**: Nothing is recorded, stored or uploaded — the noise is computed on your Mac and nowhere else.
- **38 languages**: The interface ships in 38 languages, including right-to-left layouts.

## 📋 Requirements

- macOS 14.0+
- Xcode 27.0+ (the project uses the Xcode 27 `project.xcproj` format)
- Swift 6.0+

## 🛠 Development

```sh
open Stillnoise.xcodeproj   # select the Stillnoise scheme and run
```

### Project layout

- `StillnoiseApp/` — app target, `Stillnoise-Info.plist`, assets, brand manifest and the `Core` string catalog
- `Packages/PluginWhiteNoise/` — vendored plugin package (noise engine, mixer UI, about and manual views)
- `marketing/` — App Store metadata and icon sources
- `scripts/check-localizations.py` — verifies every string catalog covers all 38 languages
- `scripts/render-screenshots.py` — renders the App Store screenshots from the string catalog (output is not committed)
- `scripts/asc-publish.py` — pushes metadata, screenshots, pricing, availability and age rating to App Store Connect and stops at "ready to submit"

### Tests

```sh
cd Packages/PluginWhiteNoise && swift test
```

The route-change suite starts a real audio engine and plays noise through the default output device, so it is skipped by default. Run it with:

```sh
STILLNOISE_AUDIO_TESTS=1 swift test
```

## 🔒 Privacy

Stillnoise generates noise locally in real time. No audio is recorded, stored or sent anywhere.
