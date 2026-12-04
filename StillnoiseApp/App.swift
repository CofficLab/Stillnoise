import LumiFactory
import SwiftUI

/// 应用入口：装配流水线、窗口壳与生命周期协调全部由 `LumiFactory`
/// 解释 `StillnoiseManifest.manifest` 执行。
@main
struct StillnoiseApp: App {
    @NSApplicationDelegateAdaptor private var appDelegate: HostAppDelegate

    init() {
        HostAppDelegate.prepareForLaunch()
        appDelegate.bootstrapper = StillnoiseAssembly.bootstrapper
    }

    var body: some Scene {
        HostMacScenes(bootstrapper: StillnoiseAssembly.bootstrapper).body
    }
}

/// 宿主级装配单例：App.init 可能被 SwiftUI 多次求值，启动器必须经单例创建，
/// 保证视图持有的与注入 AppDelegate 的是同一个。
@MainActor
enum StillnoiseAssembly {
    static let bootstrapper = KernelBootstrapper(manifest: StillnoiseManifest.manifest)
}
