import Foundation
import PluginFileLog
import PluginSettingGeneral
import ProviderUninstall

/// Noisecove 在共享插件中的品牌配置。
///
/// 共享包只保留 Lumi / Wakey 等内置预设；Noisecove 的子系统、插件 id 与
/// 卸载文案集中在这里，避免散落在 manifest 的插件数组里。
enum StillnoiseBranding {
    static let websiteURLString = "https://coffic.cn/"
    static let privacyPolicyURLString = "https://coffic.cn/privacy"
    static let termsOfServiceURLString = "https://coffic.cn/terms"

    nonisolated static let fileLog = FileLogBranding(
        applicationName: "Noisecove",
        subsystem: "com.coffic.stillnoise",
        pluginID: "com.coffic.stillnoise.plugin.file-log",
        diagnosticsArchiveNamePrefix: "Noisecove-Diagnostics"
    )

    nonisolated static let uninstall = UninstallBranding(
        applicationName: "Noisecove",
        willUninstallNotificationName: "com.coffic.stillnoise.uninstall.will-uninstall",
        confirmationPhrase: String(
            localized: "Delete Noisecove data",
            table: "Core",
            bundle: .main,
            comment: "Phrase the user must type before deleting Noisecove data"
        ),
        applicationDataDisplayName: String(
            localized: "Noisecove data",
            table: "Core",
            bundle: .main,
            comment: "Uninstall target label for Noisecove application data"
        ),
        applicationDisplayName: String(
            localized: "Noisecove app",
            table: "Core",
            bundle: .main,
            comment: "Uninstall target label for the Noisecove app bundle"
        ),
        whitelistDescriptionName: "Noisecove",
        bundleIdentifierPrefix: "com.coffic.stillnoise",
        legacyBundleIdentifier: "com.coffic.Stillnoise",
        appGroupIdentifiers: [],
        debugAppGroupIdentifiers: [],
        legacyApplicationSupportDirectories: ["Stillnoise"],
        keychainServices: [],
        debugKeychainServices: []
    )
}

extension SettingGeneralConfiguration {
    static var stillnoise: Self {
        Self(
            pluginID: "com.coffic.stillnoise.plugin.setting-general",
            loggerSubsystem: "com.coffic.stillnoise.plugin.setting-general",
            applicationName: "Noisecove",
            description: "Registers the General settings entry with app info, diagnostics and uninstall.",
            openSettingsNotificationName: "lumi.openSettings",
            uninstallBranding: StillnoiseBranding.uninstall,
            showsUpdateChannelSection: false,
            showsCLIInstallSection: false,
            alwaysShowManualsSection: false,
            showsDiagnosticsSection: true,
            showsUninstallSection: true,
            privacyDescription: String(
                localized: "Noisecove generates noise locally in real time. No audio is recorded, stored or sent anywhere.",
                table: "Core",
                bundle: .main,
                comment: "Privacy statement shown in General settings"
            ),
            websiteURLString: StillnoiseBranding.websiteURLString,
            privacyPolicyURLString: StillnoiseBranding.privacyPolicyURLString,
            termsOfServiceURLString: StillnoiseBranding.termsOfServiceURLString,
            registersOpenSettingsCommand: false
        )
    }
}
