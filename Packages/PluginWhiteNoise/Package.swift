// swift-tools-version: 6.0
import PackageDescription

let package = Package(
    name: "PluginWhiteNoise",
    defaultLocalization: "en",
    platforms: [.macOS("14.0")],
    products: [
        .library(
            name: "PluginWhiteNoise",
            targets: ["PluginWhiteNoise"]
        ),
    ],
    dependencies: [
        .package(url: "https://github.com/lumi-softworks/LumiKernel.git", from: "1.1.3"),
        .package(url: "https://github.com/lumi-softworks/LumiLocalization.git", from: "1.0.4"),
        .package(url: "https://github.com/lumi-softworks/LumiUI.git", from: "1.19.3"),
        .package(url: "https://github.com/lumi-softworks/LumiLogging.git", from: "1.0.4"),
        .package(url: "https://github.com/lumi-softworks/LumiProviders.git", from: "1.28.3")
    ],
    targets: [
        .target(
            name: "PluginWhiteNoise",
            dependencies: [
                .product(name: "KernelCore", package: "LumiKernel"),
                .product(name: "LumiLocalizationKit", package: "LumiLocalization"),
                .product(name: "LumiUI", package: "LumiUI"),
                .product(name: "ProviderActivityBar", package: "LumiProviders"),
                .product(name: "ProviderToolbar", package: "LumiProviders"),
                .product(name: "ProviderChatSection", package: "LumiProviders"),
                .product(name: "ProviderContentView", package: "LumiProviders"),
                .product(name: "ProviderDocsView", package: "LumiProviders"),
                .product(name: "ProviderRailView", package: "LumiProviders"),
                .product(name: "ProviderRootView", package: "LumiProviders"),
                .product(name: "LumiLoggingKit", package: "LumiLogging"),
            ],
            path: "Sources/PluginWhiteNoise",
            resources: [
                .process("../../Resources/Localizable.xcstrings")
            ]
        ),
        .testTarget(
            name: "PluginWhiteNoiseTests",
            dependencies: ["PluginWhiteNoise"]
        )
    ]
)
