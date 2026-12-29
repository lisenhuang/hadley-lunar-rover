import ARKit
import SwiftUI
@preconcurrency import CompositorServices
import Metal

/// Transfer one consistent state from the display link to both eyes.
final class FrameExchange: @unchecked Sendable {
    private let lock = NSLock()
    private var value = FrameState()
    func store(_ state: FrameState) {
        lock.withLock { value = state }
    }
    func load() -> FrameState { lock.withLock { value } }
}

struct MoonSpace: CompositorContent, CompositorLayerConfiguration {
    let game: Game
    func makeConfiguration(capabilities: LayerRenderer.Capabilities, configuration: inout LayerRenderer.Configuration) {
        configuration.layout = .dedicated
        configuration.isFoveationEnabled = false
        configuration.depthFormat = .depth32Float
        configuration.colorFormat = .bgra8Unorm_srgb
    }
    var body: some CompositorContent {
        CompositorLayer(configuration:self) { @MainActor layer in
            let exchange = game.exchange
            let session = ARKitSession()
            let tracker = WorldTrackingProvider()
            Task {
                do { try await session.run([tracker]) }
                catch { print("World tracking unavailable: \(error)") }
                DispatchQueue.global(qos:.userInteractive).async {
                    do {
                        let scene = try Stereo(layer,tracker,exchange)
                        scene.loop()
                    } catch {
                        Task { @MainActor in game.error = error.localizedDescription }
                    }
                    Task { @MainActor in
                        session.stop()
                        game.immersive = false
                    }
                }
            }
        }
    }
}

private final class Stereo {
    let layer: LayerRenderer
    let engine: Renderer
    let tracker: WorldTrackingProvider
    let shared: FrameExchange
    var origin: M4?
    var relativeHead = identity
    init(_ layer: LayerRenderer, _ tracker: WorldTrackingProvider, _ shared: FrameExchange) throws {
        self.layer=layer
        self.tracker=tracker
        self.shared=shared
        engine = try Renderer(layer.device,format:layer.configuration.colorFormat,samples:1)
    }
    func loop() {
        while layer.state != .invalidated {
            if layer.state == .paused { layer.waitUntilRunning(); continue }
            autoreleasepool { render() }
        }
    }
    private func render() {
        guard let frame = layer.queryNextFrame() else { return }
        frame.startUpdate()
        let state = shared.load()
        frame.endUpdate()
        guard let timing = frame.predictTiming() else { return }
        LayerRenderer.Clock().wait(until:timing.optimalInputTime)
        let drawables = frame.queryDrawables()
        guard !drawables.isEmpty, let cmd = engine.queue.makeCommandBuffer() else { return }
        frame.startSubmission()
        let (camera,_) = engine.prepare(state,cmd)
        for drawable in drawables {
            let duration = LayerRenderer.Clock.Instant.epoch.duration(to:drawable.frameTiming.presentationTime).components
            let time = Double(duration.seconds)+Double(duration.attoseconds)*1e-18
            let anchor = tracker.state == .running ? tracker.queryDeviceAnchor(atTimestamp:time) : nil
            drawable.deviceAnchor = anchor
            let head = anchor?.originFromAnchorTransform ?? identity
            if origin == nil && anchor != nil {
                let p = xyz(head.columns.3)
                let z = head.columns.2
                origin = look(p,p-V3(z.x,0,z.z))
            }
            if let origin, anchor != nil { relativeHead = origin.inverse * head }
            let pose = camera * relativeHead
            for (index,view) in drawable.views.enumerated() {
                let pass = MTLRenderPassDescriptor()
                pass.colorAttachments[0].texture = drawable.colorTextures[index]
                pass.colorAttachments[0].loadAction = .clear
                pass.colorAttachments[0].storeAction = .store
                pass.depthAttachment.texture = drawable.depthTextures[index]
                pass.depthAttachment.storeAction = .store
                let projection = drawable.computeProjection(viewIndex:index)
                engine.draw(cmd,pass,pose*view.transform,projection,viewport:view.textureMap.viewport)
            }
            drawable.encodePresent(commandBuffer:cmd)
        }
        cmd.commit()
        frame.endSubmission()
    }
}
