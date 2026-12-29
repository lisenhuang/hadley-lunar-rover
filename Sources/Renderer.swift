import MetalKit
import simd

private struct Uniforms {
    var vp = identity, inverseVP = identity, shadow = identity
    var eye = V4.zero, light = V4(sun,0), center = V4.zero, goal = V4.zero
}
private struct Instance {
    var model: M4
    var options: V4
}

/// A separate instance per scene keeps window and stereoscopic render passes independent.
final class Renderer {
    let device: MTLDevice
    let queue: MTLCommandQueue
    let ground = Surface()
    private let map, earth, dust, orbital: MTLTexture
    private let terrain, basalt, rover, driver, falcon, alsep, flag: Mesh
    private let wheels: [Mesh]
    private let shade, sky, sunPass: MTLRenderPipelineState
    private let test, writeShadow: MTLDepthStencilState
    private var frame = Uniforms()
    private var draws: [(Mesh, Instance)] = []
    private var trail: Mesh?
    private var lastTrack = V2(repeating:.infinity)

    init(_ d: MTLDevice, format: MTLPixelFormat, samples: Int) throws {
        device = d
        queue = d.makeCommandQueue()!
        let src = try String(contentsOf:resource("Surface.msl"),encoding:.utf8)
        let lib = try d.makeLibrary(source:src,options:nil)
        func pipeline(_ vs: String, _ fs: String?) throws -> MTLRenderPipelineState {
            let p = MTLRenderPipelineDescriptor()
            p.vertexFunction = lib.makeFunction(name:vs)!
            p.depthAttachmentPixelFormat = .depth32Float
            if let fs {
                p.colorAttachments[0].pixelFormat = format
                p.rasterSampleCount = samples
                p.fragmentFunction = lib.makeFunction(name:fs)!
            }
            return try d.makeRenderPipelineState(descriptor:p)
        }
        shade = try pipeline("sceneVS","sceneFS")
        sky = try pipeline("skyVS","skyFS")
        sunPass = try pipeline("shadowVS",nil)
        let ds = MTLDepthStencilDescriptor()
        ds.isDepthWriteEnabled = true
        ds.depthCompareFunction = .greaterEqual
        test = d.makeDepthStencilState(descriptor:ds)!
        ds.depthCompareFunction = .lessEqual
        writeShadow = d.makeDepthStencilState(descriptor:ds)!
        let depth = MTLTextureDescriptor.texture2DDescriptor(pixelFormat:.depth32Float,width:3072,height:3072,mipmapped:false)
        depth.storageMode = .private
        depth.usage = [.renderTarget,.shaderRead]
        map = d.makeTexture(descriptor:depth)!
        let tex = MTLTextureDescriptor.texture2DDescriptor(pixelFormat:.rgba8Unorm,width:1536,height:1536,mipmapped:true)
        tex.usage = .shaderRead
        let surface = d.makeTexture(descriptor:tex)!
        let data = try Data(contentsOf:resource("Dust.raw"),options:.mappedIfSafe)
        data.withUnsafeBytes { surface.replace(region:MTLRegionMake2D(0,0,1536,1536),mipmapLevel:0,withBytes:$0.baseAddress!,bytesPerRow:6144) }
        let cmd = queue.makeCommandBuffer()!, blit = cmd.makeBlitCommandEncoder()!
        blit.generateMipmaps(for:surface)
        blit.endEncoding()
        cmd.commit()
        dust = surface
        earth = try MTKTextureLoader(device:d).newTexture(URL:resource("Earth.png"),options:[.SRGB:false,.generateMipmaps:true])
        rover = Mesh(d,file:"Rover")
        driver = Mesh(d,file:"Driver")
        falcon = Mesh(d,file:"Falcon")
        basalt = Mesh(d,file:"Basalt")
        wheels = ["FL","FR","RL","RR"].map { Mesh(d,file:"Wheel"+$0) }
        terrain = Mesh(d,file:"Range")
        flag = Mesh(d,file:"Flag")
        alsep = Mesh(d,file:"Alsep")
        let spec = MTLTextureDescriptor.texture2DDescriptor(pixelFormat:.r16Float,width:1024,height:1024,mipmapped:true)
        spec.usage = .shaderRead
        let nac = d.makeTexture(descriptor:spec)!
        let samples = try Data(contentsOf:resource("Orbital.raw"),options:.mappedIfSafe)
        samples.withUnsafeBytes { nac.replace(region:MTLRegionMake2D(0,0,1024,1024),mipmapLevel:0,withBytes:$0.baseAddress!,bytesPerRow:2048) }
        let transfer = queue.makeCommandBuffer()!, mip = transfer.makeBlitCommandEncoder()!
        mip.generateMipmaps(for:nac)
        mip.endEncoding()
        transfer.commit()
        orbital = nac
        falcon.seatSupports(ground,ground.falconPose,minimumRadius:2.1)
        alsep.seatSupports(ground,ground.place(V2(-92.2,-50.6),radius:2.35),minimumRadius:0)
    }

    func prepare(_ state: FrameState, _ cmd: MTLCommandBuffer) -> (M4,Float) {
        let drive = state.drive
        let pose = ground.pose(drive)
        let origin = xyz(pose.columns.3)
        let view = state.camera.view(drive,pose,state.orbit,state.tilt,ground)
        let orthographic = M4(V4(1/28,0,0,0),V4(0,1/28,0,0),V4(0,0,-1/104,0),V4(0,0,0,1))
        frame.shadow = orthographic * look(origin+sun*52,origin).inverse
        frame.center = V4(origin,1)
        frame.goal = V4(ground.point(drive.target.point),drive.complete || state.camera == .survey ? 0 : 1)
        draws.removeAll(keepingCapacity:true)
        func add(_ mesh: Mesh, _ model: M4, _ k: Float = 0) {
            draws.append((mesh,Instance(model:model,options:V4(k,0,0,0))))
        }
        add(rover,pose)
        if state.camera != .seat { add(driver,pose) }
        for (j,wheel) in wheels.enumerated() {
            let front: Float = j<2 ? -1 : 1
            let side: Float = j%2==0 ? -1 : 1
            var p = xyz(pose*V4(side*0.915,0.409,front*1.145,1))
            p.y = ground.y(V2(p.x,p.z)) + 0.407
            var axle = pose
            axle.columns.3 = V4(p,1)
            add(wheel,axle * rotate(front*drive.steer*0.308) * rotate(drive.spin,V3(1,0,0)))
        }
        add(falcon,ground.falconPose)
        add(flag,translate(ground.point(V2(5.5,-9.53))))
        add(alsep,ground.place(V2(-92.2,-50.6),radius:2.35))
        add(basalt,identity,2)
        let pass = MTLRenderPassDescriptor()
        pass.depthAttachment.texture = map
        pass.depthAttachment.clearDepth = 1
        pass.depthAttachment.loadAction = .clear
        pass.depthAttachment.storeAction = .store
        let shadow = cmd.makeRenderCommandEncoder(descriptor:pass)!
        shadow.setRenderPipelineState(sunPass)
        shadow.setDepthStencilState(writeShadow)
        shadow.setDepthBias(0.001,slopeScale:1.35,clamp:0.001)
        shadow.setVertexBytes(&frame,length:MemoryLayout<Uniforms>.stride,index:1)
        encode(shadow)
        shadow.endEncoding()
        if let tip = drive.tracks.last?.0 {
            if tip != lastTrack {
                lastTrack = tip
                trail = ground.trail(device,drive)
            }
            if let trail { add(trail,identity,3) }
        }
        add(terrain,identity,1)
        return view
    }

    private func encode(_ enc: MTLRenderCommandEncoder) {
        for (mesh,instance) in draws {
            var item = instance
            enc.setVertexBytes(&item,length:MemoryLayout<Instance>.stride,index:2)
            enc.setVertexBuffer(mesh.vertices,offset:0,index:0)
            enc.drawIndexedPrimitives(type:.triangle,indexCount:mesh.count,indexType:.uint32,indexBuffer:mesh.indices,indexBufferOffset:0)
        }
    }

    func draw(_ cmd: MTLCommandBuffer, _ pass: MTLRenderPassDescriptor, _ camera: M4, _ projection: M4, viewport: MTLViewport? = nil) {
        frame.vp = projection*camera.inverse
        frame.inverseVP = frame.vp.inverse
        frame.eye = camera.columns.3
        pass.depthAttachment.clearDepth = 0
        pass.depthAttachment.loadAction = .clear
        let enc = cmd.makeRenderCommandEncoder(descriptor:pass)!
        if let viewport { enc.setViewport(viewport) }
        enc.setVertexBytes(&frame,length:MemoryLayout<Uniforms>.stride,index:1)
        enc.setFragmentBytes(&frame,length:MemoryLayout<Uniforms>.stride,index:1)
        enc.setFragmentTexture(map,index:0)
        enc.setFragmentTexture(dust,index:1)
        enc.setFragmentTexture(earth,index:2)
        enc.setFragmentTexture(orbital,index:3)
        enc.setDepthStencilState(test)
        enc.setRenderPipelineState(shade)
        encode(enc)
        enc.setRenderPipelineState(sky)
        enc.drawPrimitives(type:.triangle,vertexStart:0,vertexCount:3)
        enc.endEncoding()
    }
}
