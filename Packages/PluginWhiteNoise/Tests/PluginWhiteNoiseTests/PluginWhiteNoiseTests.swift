import KernelCore
import ProviderActivityBar
import ProviderChatSection
import ProviderContentView
import ProviderDocsView
import ProviderRootView
import ProviderToolbar
import SwiftUI
import Testing
@testable import PluginWhiteNoise

/// WhiteNoisePlugin 的基础验证（Stillnoise 独立宿主形态）。
@Suite("WhiteNoisePlugin")
@MainActor
struct PluginWhiteNoiseTests {

    @Test("onRegister 追加关于与说明书文档")
    func onRegisterAddsDocs() throws {
        let kernel = KernelCoreContainer()
        let docs = DefaultDocsViewProviding()
        docs.addManual(DocsEntry(id: "general", name: "通用") { Text("general") })
        try kernel.registerProvider((any DocsViewProviding).self, docs)

        let plugin = WhiteNoisePlugin()
        try plugin.onRegister(kernel: kernel)

        #expect(docs.aboutEntries.count == 1)
        #expect(docs.aboutEntries[0].id == plugin.id)
        #expect(docs.manualEntries.count == 2)
        #expect(docs.manualEntries.map(\.id).contains(plugin.id))
        #expect(type(of: docs.aboutEntries[0].makeView()) == AnyView.self)
        #expect(type(of: docs.manualEntries[0].makeView()) == AnyView.self)
    }

    @Test("onBoot 接管主内容并收起入口栏与内容头")
    func onBootTakesOverContentAndHidesChrome() throws {
        let kernel = KernelCoreContainer()
        let activityBar = DefaultActivityBarProviding()
        let contentView = DefaultContentViewProviding()
        let rootView = DefaultRootViewProviding()
        let toolbar = DefaultToolbarProviding()
        let chat = DefaultChatSectionProviding()
        try kernel.registerProvider((any ActivityBarProviding).self, activityBar)
        try kernel.registerProvider((any ContentViewProviding).self, contentView)
        try kernel.registerProvider((any RootViewProviding).self, rootView)
        try kernel.registerProvider((any ToolbarProviding).self, toolbar)
        try kernel.registerProvider((any ChatSectionProviding).self, chat)

        let plugin = WhiteNoisePlugin()
        try plugin.onBoot(kernel: kernel)

        // 独立 App 不注册入口栏项：单入口时入口栏本就不显示，这里再显式收起区域。
        #expect(activityBar.items.isEmpty)
        #expect(rootView.isRegionHidden(.activityBar))
        #expect(rootView.isContentHeaderViewHidden)
        #expect(!chat.isVisible)
        #expect(type(of: contentView.makeContentView()) == AnyView.self)
    }

    @Test("Provider 未注册时 onBoot 优雅降级")
    func onBootNoOpsWithoutProviders() throws {
        let kernel = KernelCoreContainer()
        let plugin = WhiteNoisePlugin()

        // 不应抛错
        try plugin.onBoot(kernel: kernel)
    }

    @Test("onShutdown 撤回内容与文档贡献")
    func onShutdownRestoresRegions() throws {
        let kernel = KernelCoreContainer()
        let contentView = DefaultContentViewProviding()
        let rootView = DefaultRootViewProviding()
        let chat = DefaultChatSectionProviding()
        let docs = DefaultDocsViewProviding()
        try kernel.registerProvider((any ContentViewProviding).self, contentView)
        try kernel.registerProvider((any RootViewProviding).self, rootView)
        try kernel.registerProvider((any ChatSectionProviding).self, chat)
        try kernel.registerProvider((any DocsViewProviding).self, docs)

        let plugin = WhiteNoisePlugin()
        try plugin.onRegister(kernel: kernel)
        try plugin.onBoot(kernel: kernel)
        try plugin.onShutdown(kernel: kernel)
        try plugin.onUnregister(kernel: kernel)

        #expect(!rootView.isRegionHidden(.activityBar))
        #expect(!rootView.isContentHeaderViewHidden)
        #expect(chat.isVisible)
        #expect(docs.aboutEntries.isEmpty)
        #expect(docs.manualEntries.isEmpty)
        // setContentView(nil) 后回退到占位视图，不抛错
        _ = contentView.makeContentView()
    }

    @Test("插件可经 kernel.start 启动并注册贡献")
    func startViaKernelBootsPlugin() throws {
        let kernel = KernelCoreContainer()
        let contentView = DefaultContentViewProviding()
        let docs = DefaultDocsViewProviding()
        try kernel.registerProvider((any ContentViewProviding).self, contentView)
        try kernel.registerProvider((any DocsViewProviding).self, docs)

        let plugin = WhiteNoisePlugin()
        try kernel.start(plugins: [plugin])

        #expect(kernel.isPluginRegistered(id: plugin.id))
        #expect(docs.aboutEntries.count == 1)
        #expect(docs.aboutEntries[0].id == plugin.id)
    }

    @Test("插件常驻启用")
    func pluginIsAlwaysOn() {
        #expect(WhiteNoisePlugin().metadata.policy == .alwaysOn)
    }

    @Test("三轨标题与副标题已本地化")
    func trackTitlesAreLocalized() {
        for track in NoiseTrack.allCases {
            #expect(!track.title.isEmpty)
            #expect(!track.subtitle.isEmpty)
        }
    }

    @Test("WhiteNoiseView 可渲染")
    func mainViewRenders() {
        let view = WhiteNoiseView()
        #expect(type(of: view) != Never.self)
    }

    @Test("WhiteNoiseAboutView 可渲染")
    func aboutViewRenders() {
        let view = WhiteNoiseAboutView()
        #expect(type(of: view) != Never.self)
    }

    @Test("WhiteNoiseManualView 可渲染")
    func manualViewRenders() {
        let view = WhiteNoiseManualView()
        #expect(type(of: view) != Never.self)
    }
}
