import Foundation
import simd

typealias V2 = SIMD2<Float>
typealias V3 = SIMD3<Float>

struct Site {
    let name: String
    let point: V2
    static let route = [
        Site(name: "Rover Park", point: V2(128.6, 19.7)),
        Site(name: "ALSEP", point: V2(-92.2, -50.6)),
        Site(name: "Falcon", point: V2(8.4, -5.3))
    ]
}

/// Units are metres and seconds. Positive steering turns clockwise from north (-Z).
struct Drive {
    var position = V2(26,-18)
    var heading: Float = 1.9229283
    var speed: Float = 0
    var steer: Float = 0
    var spin: Float = 0
    var travelled: Float = 0
    var elapsed: Float = 0
    var station = 0
    var tracks: [(V2, Float)] = []
    var paused = false
    var complete: Bool { station == Site.route.count }
    var target: Site { Site.route[min(station, Site.route.count - 1)] }
    var distance: Float { length(target.point - position) }
    var bearing: Float {
        let p = target.point - position
        let a = atan2(p.x, -p.y) - heading
        return atan2(sin(a), cos(a))
    }
    var forward: V2 { V2(sin(heading), -cos(heading)) }
    mutating func reset() { self = Drive() }

    /// A signed speed demand (reverse to full ahead), and a normalized steering input.
    /// Opposing the current direction engages braking before changing gear.
    mutating func tick(dt: Float, throttle: Float, steering: Float, brake: Bool = false) {
        guard !paused, !complete, dt > 0 else { return }
        elapsed += dt
        let desired = brake ? 0 : min(1, max(-1, throttle)) * (throttle < 0 ? 2.05 : 16/3.6)
        let rate: Float = brake ? 2.65 : (abs(desired) < abs(speed) || desired*speed < 0 ? 1.45 : 1.02)
        speed += max(-rate*dt, min(rate*dt, desired-speed))
        let demand = min(1,max(-1,steering))
        steer += (demand - steer)*(1-exp(-dt*7.5))
        if abs(speed) < 0.001 { return }
        let ds = speed*dt
        // The LRV steers the front and rear axles in opposition.
        heading += ds * 2*tan(0.308*steer)/2.29
        heading = atan2(sin(heading), cos(heading))
        var next = position + forward*ds
        let base = V2.zero
        if length(next - base) < 5.55 {
            next = base + normalize(next - base)*5.55
            speed *= 0.3
        }
        if length(next) > 195 {
            next = normalize(next)*195
            speed *= 0.3
        }
        let move = length(next-position)
        travelled += move
        spin -= (ds > 0 ? move : -move)/0.409
        position = next
        if tracks.isEmpty || length(tracks.last!.0 - position) > 0.14 {
            tracks.append((position, heading))
            if tracks.count > 1000 { tracks.removeFirst(100) }
        }
        if distance < 4.0 {
            station += 1
            if complete { speed = 0 }
        }
    }
}
