import Foundation
import simd
import MetalKit

typealias M4 = simd_float4x4
typealias V4 = SIMD4<Float>
let identity = matrix_identity_float4x4
let up = V3(0,1,0)
let sun = normalize(V3(-0.91, 0.54, -0.22))
func rotate(_ angle: Float, _ axis: V3 = up) -> M4 {
    M4(simd_quatf(angle: angle, axis: axis))
}
func translate(_ v: V3) -> M4 {
    var a = identity
    a.columns.3 = V4(v,1)
    return a
}
func xyz(_ v: V4) -> V3 { V3(v.x,v.y,v.z) }
func look(_ from: V3, _ to: V3) -> M4 {
    let z = normalize(from-to)
    let x = normalize(cross(up,z))
    return M4(V4(x,0),V4(cross(z,x),0),V4(z,0),V4(from,1))
}
func perspective(_ fov: Float, _ aspect: Float) -> M4 {
    let a: Float = 1/tan(fov * .pi/360)
    // Reversed infinite depth, near plane 4 cm.
    return M4(V4(a/aspect,0,0,0), V4(0,a,0,0), V4(0,0,0,-1), V4(0,0,0.04,0))
}
func resource(_ name: String) -> URL {
    Bundle.main.url(forResource: name,withExtension: nil)!
}

struct Mesh {
    let vertices, indices: MTLBuffer
    let count: Int
    init(_ device: MTLDevice, file: String) {
        let raw = try! Data(contentsOf:resource(file+".bin"), options:.mappedIfSafe)
        let n = raw.withUnsafeBytes { Int($0.load(as:UInt32.self)) }
        count = raw.withUnsafeBytes { Int($0.load(fromByteOffset:4,as:UInt32.self)) }
        precondition(raw.count == 8 + 40*n + count*4)
        vertices = raw.withUnsafeBytes { device.makeBuffer(bytes:$0.baseAddress!+8,length:40*n)! }
        indices = raw.withUnsafeBytes { device.makeBuffer(bytes:$0.baseAddress!+8+40*n,length:$0.count-8-40*n)! }
    }
    init(_ d: MTLDevice, _ v: [Float], _ i: [UInt32]) {
        vertices = d.makeBuffer(bytes:v,length:v.count*4)!
        indices = d.makeBuffer(bytes:i,length:i.count*4)!
        count = i.count
    }
}

struct Surface {
    let heights: [Float]
    init() {
        let file = try! Data(contentsOf:resource("Height.raw"))
        heights = file.withUnsafeBytes { Array($0.bindMemory(to:Float.self)) }
    }
    func y(_ p: V2) -> Float {
        let xp = min(703,max(0,p.x/0.32+352)), zp = min(703,max(0,p.y/0.32+352))
        let a = Int(zp)*705+Int(xp), dx = xp-Float(Int(xp)), dz = zp-Float(Int(zp))
        return (heights[a]*(1-dx)+heights[a+1]*dx)*(1-dz) + (heights[a+705]*(1-dx)+heights[a+706]*dx)*dz
    }
    func point(_ p: V2) -> V3 { V3(p.x, y(p), p.y) }
    func terrain(_ d: MTLDevice) -> Mesh {
        let raw = try! Data(contentsOf:resource("Range.raw"))
        var f = raw.withUnsafeBytes { Array($0.bindMemory(to:Float.self)) }
        let n = 1051
        // Compress the relief beyond the driving area for the distant horizon.
        for z in 0..<n {
            for x in 0..<n {
                let k = max(0,min(1,(hypot(f[x],f[z])-105)/105))
                f[n+z*n+x] *= 1-0.59*k
            }
        }
        let samples = (0..<n).filter { abs($0-525)<160 || $0%3 == 0 }
        let side = samples.count
        var v=[Float](), i=[UInt32]()
        v.reserveCapacity(side*side*10)
        i.reserveCapacity(side*side*6)
        for (j,z) in samples.enumerated() {
            for (k,x) in samples.enumerated() {
                let a = n+z*n+x
                let sx = x>0 && x<n-1 ? (f[a+1]-f[a-1])/(f[x+1]-f[x-1]) : 0
                let sz = z>0 && z<n-1 ? (f[a+n]-f[a-n])/(f[z+1]-f[z-1]) : 0
                let normal = normalize(V3(-sx,1,-sz))
                v.append(contentsOf:[f[x],f[a],f[z],normal.x,normal.y,normal.z,1,1,1,0])
                if j+1<side && k+1<side {
                    let q=UInt32(j*side+k), b=q+UInt32(side)
                    i.append(contentsOf:[q,b,q+1,b,b+1,q+1])
                }
            }
        }
        return Mesh(d,v,i)
    }

    func pose(_ drive: Drive) -> M4 {
        let f = drive.forward, r = V2(-f.y,f.x)
        let p = drive.position
        let a=point(p + f*1.145 - r*0.915), b=point(p + f*1.145 + r*0.915)
        let c=point(p - f*1.145 - r*0.915), d=point(p - f*1.145 + r*0.915)
        let back = normalize((c+d)-(a+b))
        let right = normalize((b+d)-(a+c))
        let normal = normalize(cross(back,right))
        return M4(V4(cross(normal,back),0),V4(normal,0),V4(back,0),V4((a+b+c+d)*0.25,1))
    }

    /// Ribbon stamped into the soil at each rear wheel. The shader draws the chevrons.
    func trail(_ device: MTLDevice, _ drive: Drive) -> Mesh? {
        guard drive.tracks.count > 1 else { return nil }
        var v = [Float](), i = [UInt32]()
        for sign: Float in [-1,1] {
            var dist: Float = 0
            var prev: V2?
            for (p,h) in drive.tracks {
                let f = V2(sin(h),-cos(h)), r = V2(-f.y,f.x)
                let c = p-f*1.145+r*0.915*sign
                let m = UInt32(v.count/10)
                if let prev {
                    dist += length(c-prev)
                    i.append(contentsOf:[m-2,m-1,m,m,m-1,m+1])
                }
                prev = c
                for u: Float in [-1,1] {
                    let q = point(c+r*u*0.126)
                    v.append(contentsOf:[q.x,q.y+0.026,q.z,0,1,0,u,dist,0,0])
                }
            }
        }
        return Mesh(device,v,i)
    }
}

enum Camera: String, CaseIterable {
    case survey = "Exterior", chase = "Chase", seat = "Driver"
    func view(_ drive: Drive, _ pose: M4, _ orbit: Float, _ tilt: Float, _ ground: Surface) -> (M4,Float) {
        let origin = xyz(pose.columns.3)
        switch self {
        case .survey:
            let a = -2.249 + orbit - drive.heading
            let y = max(0.65, min(5.7,1.38 + tilt))
            var eye = origin + V3(6.37*sin(a),y,6.37*cos(a))
            eye.y = max(eye.y,ground.y(V2(eye.x,eye.z))+0.5)
            return (look(eye,origin + V3(0,1.12,0)), 39)
        case .chase:
            let a = orbit - drive.heading
            var eye = origin + V3(6.1*sin(a),max(1.5,2.86+tilt),6.1*cos(a))
            eye.y = max(eye.y,ground.y(V2(eye.x,eye.z))+1)
            return (look(eye,origin + V3(0,1.49,0)), 52)
        case .seat:
            let eye = xyz(pose * V4(-0.37,1.565,0.129,1))
            let aim = rotate(-drive.heading+orbit) * rotate(-0.27+tilt*0.15,V3(1,0,0))
            return (translate(eye)*aim, 71)
        }
    }
}

struct FrameState {
    var drive = Drive()
    var camera = Camera.survey
    var orbit: Float = 0
    var tilt: Float = 0
}
