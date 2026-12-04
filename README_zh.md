# Noisecove

Noisecove 是一款专注的 macOS 白噪音应用：实时生成白、粉、棕三种噪音，助你专注与入睡——没有音频文件，没有循环接缝。

📖 [English](README.md) | 中文

[![Swift](https://img.shields.io/badge/Swift-6.0+-orange.svg)](https://swift.org)
[![macOS](https://img.shields.io/badge/macOS-14.0+-blue.svg)](https://developer.apple.com/macos/)
[![License](https://img.shields.io/badge/License-GPLv3-blue.svg)](LICENSE)

## ✨ 功能

- **实时合成**：用 `AVAudioEngine` 逐帧生成噪音，没有音频文件可循环，也就没有接缝。
- **三轨混音**：白、粉、棕噪音可独立开关，并按轨道调节音量自由混合。
- **睡眠定时**：15 / 30 / 60 分钟后自动停止，带实时倒计时。
- **与音乐共存**：与其他应用的音频混合播放，不会打断你正在听的内容。
- **路由变化自愈**：输出设备或采样率变化后自动恢复播放；无法恢复时界面会同步为停止态。
- **本地优先**：不录音、不存储、不上传——噪音只在你自己的 Mac 上计算。
- **38 种语言**：界面内置 38 种语言，包含从右到左的排版。

## 📋 环境要求

- macOS 14.0+
- Xcode 27.0+（工程使用 Xcode 27 的 `project.xcproj` 格式）
- Swift 6.0+

## 🛠 开发

```sh
open Stillnoise.xcodeproj   # 选择 Stillnoise scheme 运行
```

### 目录结构

- `StillnoiseApp/` — App 目标、`Stillnoise-Info.plist`、资源、品牌清单与 `Core` 字符串目录
- `Packages/PluginWhiteNoise/` — 插件包（噪音引擎、混音界面、关于与说明书视图）
- `marketing/` — App Store 元数据与图标源文件
- `scripts/check-localizations.py` — 校验所有字符串目录覆盖 38 种语言
- `scripts/check-metadata.py` — 校验 App Store 元数据不超出 App Store Connect 的字段上限
- `scripts/test-all-packages.sh` — 遍历 `Packages/` 下所有包运行 `swift test`
- `scripts/tests/` — CI 脚本的回归测试
- `scripts/render-screenshots.py` — 用字符串目录渲染 App Store 截图（产物不入库）
- `scripts/asc-publish.py` — 把元数据、截图、定价、地区与年龄分级推到 App Store Connect，停在「待提交审核」

### 测试

```sh
cd Packages/PluginWhiteNoise && swift test
```

路由变化用例会真实启动音频引擎并向默认输出设备播放噪音，因此默认跳过。需要时这样运行：

```sh
STILLNOISE_AUDIO_TESTS=1 swift test
```

运行全部包的测试，以及元数据、本地化与脚本校验：

```sh
./scripts/test-all-packages.sh
python3 scripts/check-metadata.py
python3 scripts/check-localizations.py
bash scripts/tests/test-bump-version.sh
bash scripts/tests/test-shell-scripts.sh
```

### CI

- `ci.yml`：push 或 PR 到 `main` / `dev` 时运行上面的全部校验。
- `bump.yaml`：push 到 `main` 时按 Conventional Commits 计算下一个版本，更新 `project.xcproj` 的 `MARKETING_VERSION` 与 `CURRENT_PROJECT_VERSION`，打 `vX.Y.Z` 标签，并把 `main` 合并回 `dev`。
- `release.yml`：按新标签生成 changelog 并发布 GitHub Release。

## 🔒 隐私

Noisecove 在本机实时生成噪声，不会录制、存储或发送任何音频。
