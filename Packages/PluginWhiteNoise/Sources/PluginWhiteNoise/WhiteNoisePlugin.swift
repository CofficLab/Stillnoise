import KernelCore
import ProviderActivityBar
import ProviderToolbar
import ProviderChatSection
import ProviderContentView
import ProviderDocsView
import ProviderRailView
import ProviderRootView
import SwiftUI
import LumiLoggingKit
import os

/// 白噪音播放插件（Stillnoise 宿主专用）。
///
/// 独立 App 只有一个主视图，因此不走 ActivityBar 入口：启动即把
/// `WhiteNoiseView` 装进主内容区，并收起入口栏 / 内容头 / 侧栏等区域，
/// 让窗口只留下「工具栏 + 播放面板」。
@MainActor
public final class WhiteNoisePlugin: SuperPlugin, SuperLog {
    nonisolated static let logger = Logger(subsystem: "com.coffic.stillnoise.plugin.white-noise", category: "WhiteNoise")
    public let id = "com.coffic.stillnoise.plugin.white-noise"
    public let order = 20
    public let metadata = PluginMetadata(
        id: "com.coffic.stillnoise.plugin.white-noise",
        name: pluginLocalization.string("White Noise"),
        description: pluginLocalization.string("Real-time generated white, pink and brown noise for focus and sleep."),
        category: .general,
        stage: .stable,
        policy: .alwaysOn
    )

    public init() {}

    public func onRegister(kernel: KernelCoreContainer) throws {
        if let docs = kernel.resolveProvider((any DocsViewProviding).self) {
            let name = pluginLocalization.string("White Noise")
            docs.addAbout(DocsEntry(id: id, name: name) { WhiteNoiseAboutView() })
            docs.addManual(DocsEntry(id: id, name: name) { WhiteNoiseManualView() })
        }
    }

    public func onBoot(kernel: KernelCoreContainer) throws {
        let contentView = kernel.resolveProvider((any ContentViewProviding).self)
        let rootView = kernel.resolveProvider((any RootViewProviding).self)
        let toolbar = kernel.resolveProvider((any ToolbarProviding).self)
        let chat = kernel.resolveProvider((any ChatSectionProviding).self)

        toolbar?.setVisibleCategories([.global, .general])
        chat?.setVisible(false)
        rootView?.setRegionHidden(true, for: .activityBar)
        rootView?.setRailView(nil)
        rootView?.setContentHeaderViewHidden(true)
        contentView?.setContentView(AnyView(WhiteNoiseView()))
    }

    public func onShutdown(kernel: KernelCoreContainer) throws {
        let rootView = kernel.resolveProvider((any RootViewProviding).self)
        let railView = kernel.resolveProvider((any RailViewProviding).self)
        rootView?.setRegionHidden(false, for: .activityBar)
        rootView?.setRailView(railView?.makeRailView())
        rootView?.setRailViewVisible(railView?.hasVisibleTabs ?? false)
        rootView?.setContentHeaderViewHidden(false)
        kernel.resolveProvider((any ToolbarProviding).self)?
            .setVisibleCategories(Set(ToolbarItemCategory.allCases))
        kernel.resolveProvider((any ChatSectionProviding).self)?.setVisible(true)
        kernel.resolveProvider((any ContentViewProviding).self)?.setContentView(nil)
    }

    public func onUnregister(kernel: KernelCoreContainer) throws {
        kernel.resolveProvider((any DocsViewProviding).self)?.removeEntries(id: id)
    }
}
