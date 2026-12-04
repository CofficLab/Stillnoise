import KernelCore
import LumiFactory
import PluginAbout
import PluginFileLog
import PluginPluginManager
import PluginSettingGeneral
import PluginSettingView
import PluginThemePack
import PluginToast
import PluginWhiteNoise
import ProviderRootView
import SwiftUI
import WorkbenchRootView

/// Stillnoise 的宿主清单。
///
/// 品牌身份、窗口契约、存储与主题全部声明在这里；装配、窗口壳与生命周期
/// 由共享引擎 `LumiFactory` 解释执行。插件数组保持稳定顺序、禁止运行时扫描。
@MainActor
enum StillnoiseManifest {
    // MARK: - Theme

    /// 目录主题白名单：只加载品牌主题 `lumi`。
    nonisolated static let catalogThemeIDs = ["lumi"]

    /// 内置主题白名单：品牌主题 + 跟随系统 / 固定暗色 / 固定亮色。
    nonisolated static let builtinThemeIDs = ["lumi", "lumi-system", "lumi-dark", "lumi-light"]

    // MARK: - Root View

    /// 主窗口根布局：顶部工具栏 + 内容区。
    nonisolated static let rootViewLayout = RootViewLayoutConfiguration(
        showsToolbar: true,
        emptyStateTitle: String(
            localized: "No content",
            table: "Core",
            bundle: .main,
            comment: "Fallback shown when the content provider is unavailable"
        )
    )

    // MARK: - Manifest

    static var manifest: HostManifest {
        HostManifest(
            identity: HostIdentity(
                appName: "Stillnoise",
                loggerSubsystem: "com.coffic.stillnoise.app",
                mainWindowID: "stillnoise.main",
                settingsWindowID: "stillnoise.settings",
                accessibilityPrefix: "stillnoise",
                mainWindowMinimumSize: CGSize(width: 420, height: 600),
                mainWindowDefaultSize: CGSize(width: 480, height: 720),
                settingsWindowDefaultSize: CGSize(width: 960, height: 600)
            ),
            makePlugins: { makePlugins() },
            storage: HostStorageConfiguration(
                stateStorePluginID: "com.coffic.stillnoise.plugin.plugin-manager"
            ),
            theme: HostThemeConfiguration(
                builtinThemeIDs: builtinThemeIDs,
                catalogThemeIDs: catalogThemeIDs
            ),
            rootViewLayout: rootViewLayout,
            features: HostFeatures(quitsWhenLastWindowClosed: true)
        )
    }

    // MARK: - Plugin Assembly

    /// 稳定顺序的插件数组，order 越小越先启动。
    static func makePlugins() -> [any SuperPlugin] {
        [
            // order 1：品牌文件日志（订阅 com.coffic.stillnoise 子系统）。
            FileLogPlugin(
                configuration: FileLogPluginConfiguration(
                    branding: StillnoiseBranding.fileLog,
                    uninstallBranding: StillnoiseBranding.uninstall
                )
            ),
            // order 3：设置外壳（替换默认设置页，渲染 App 图标头部）。
            PluginSettingView(id: "com.coffic.stillnoise.plugin.setting-view"),
            // order 10：Toast 浮层挂在根视图 overlay 上。
            ToastSuperPlugin(
                id: "com.coffic.stillnoise.plugin.toast",
                overlayInstaller: { kernel, center in
                    kernel.resolveProvider((any RootViewProviding).self)?.addOverlays([
                        RootOverlayItem(id: ToastSuperPlugin.overlayID) { content in
                            ToastOverlay(content: content, center: center)
                        },
                    ])
                },
                overlayUninstaller: { kernel in
                    kernel.resolveProvider((any RootViewProviding).self)?
                        .removeOverlays(ids: [ToastSuperPlugin.overlayID])
                }
            ),
            // order 20：白噪音主视图（启动即接管主内容区）。
            WhiteNoisePlugin(),
            // order 79：品牌主题（只加载 lumi 主题，跟随系统 / 暗 / 亮）。
            ThemePackPlugin(
                id: "com.coffic.stillnoise.plugin.theme-pack",
                order: 79,
                policy: .alwaysOn,
                themeIDs: catalogThemeIDs
            ),
            // order 90：插件管理，同时承载插件启用状态存储。
            PluginPluginManager(id: "com.coffic.stillnoise.plugin.plugin-manager"),
            // order 95：关于。
            AboutPlugin(
                id: "com.coffic.stillnoise.plugin.about",
                configuration: AboutConfiguration(
                    officialWebsiteURLString: StillnoiseBranding.websiteURLString,
                    privacyPolicyURLString: StillnoiseBranding.privacyPolicyURLString,
                    termsOfServiceURLString: StillnoiseBranding.termsOfServiceURLString
                )
            ),
            // order 100：设置 - 通用。
            SettingGeneralPlugin(configuration: .stillnoise),
        ]
    }
}
