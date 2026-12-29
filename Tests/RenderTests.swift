import Foundation
import MetalKit
import simd
import CoreImage

/// Render the same cameras and shaders in the visionOS Simulator without the window controls.
/// See Tools/render-tests.sh. Output paths are given on the command line.
@main
struct RenderTests {
    static func main() throws {
        let output = URL(fileURLWithPath: CommandLine.arguments[1],isDirectory:true)
        let device = MTLCreateSystemDefaultDevice()!
        let renderer = try Renderer(device,format:.bgra8Unorm_srgb,samples:4)
        let (w,h) = (2208,1360)
        func create(_ pf: MTLPixelFormat, samples: Int = 4) -> MTLTexture {
            let desc = MTLTextureDescriptor.texture2DDescriptor(pixelFormat:pf,width:w,height:h,mipmapped:false)
            desc.usage = [.renderTarget,.shaderRead]
            if samples > 1 {
                desc.storageMode = .private
                desc.textureType = .type2DMultisample
                desc.sampleCount = samples
            }
            return device.makeTexture(descriptor:desc)!
        }
        let color = create(.bgra8Unorm_srgb), depth = create(.depth32Float)
        let out = create(.bgra8Unorm_srgb,samples:1)
        let ci = CIContext(mtlDevice:device)
        // Signed heights taken from the registered NAC DTM, relative to the LM.
        let g = renderer.ground
        precondition(abs(g.y(.zero)) < 0.01)
        precondition(abs(g.y(V2(26,-18)) + 1.9423) < 0.02)
        precondition(abs(g.y(V2(-92,-51)) - 1.6171) < 0.02)
        precondition(abs(g.y(V2(129,20)) + 1.9581) < 0.02)
        let depthAtRim = g.y(V2(33,-57))-g.y(V2(33,-74))
        precondition(abs(depthAtRim - 4.267) < 0.03)
        print("Height checks passed. Rim to floor difference: \(depthAtRim) m")
        for (name,camera) in Camera.allCases.map({ ($0.rawValue,$0) }) + [("Crater",Camera.chase)] {
            try autoreleasepool {
                var state = FrameState()
                state.camera = camera
                if name == "Crater" {
                    // Steer north toward the lip using the same four-wheel model as the app.
                    let goal = V2(33,-58)
                    for _ in 0..<1800 {
                        let delta = goal - state.drive.position
                        if length(delta) < 1.8 { break }
                        let a = atan2(delta.x,-delta.y)-state.drive.heading
                        state.drive.tick(dt:1/60, throttle:0.82, steering:2*atan2(sin(a),cos(a)))
                    }
                    precondition(length(state.drive.position-goal)<1.8)
                    state.tilt = 1.15
                } else if camera != .survey {
                    for _ in 0..<240 { state.drive.tick(dt:1/60,throttle:1,steering:0) }
                    precondition(state.drive.travelled > 8)
                }
                let cmd = renderer.queue.makeCommandBuffer()!
                let (pose,lens) = renderer.prepare(state,cmd)
                let pass = MTLRenderPassDescriptor()
                pass.colorAttachments[0].texture = color
                pass.colorAttachments[0].resolveTexture = out
                pass.colorAttachments[0].storeAction = .multisampleResolve
                pass.depthAttachment.texture = depth
                renderer.draw(cmd,pass,pose,perspective(lens,Float(w)/Float(h)))
                cmd.commit()
                cmd.waitUntilCompleted()
                if let error = cmd.error { throw error }
                precondition(cmd.status == .completed)
                let image = CIImage(mtlTexture:out)!.oriented(.downMirrored)
                let path = output.appendingPathComponent(name+".png")
                try ci.writePNGRepresentation(of:image,to:path,format:.RGBA8,colorSpace:CGColorSpace(name:CGColorSpace.sRGB)!)
                print("Rendered \(name) at \(state.drive.travelled) m with \(device.name)")
            }
        }
    }
}
