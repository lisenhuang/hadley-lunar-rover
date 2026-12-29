// Run from the project root with
// swiftc Sources/Drive.swift Tests/DriveTests.swift -o /tmp/lunar-tests && /tmp/lunar-tests
import Foundation
import simd

@main
struct DriveTests {
    static let dt: Float = 1 / 60

    static func advance(_ rover: inout Drive, seconds: Int, throttle: Float = 1,
                        steering: Float = 0, brake: Bool = false) {
        for _ in 0..<(60 * seconds) {
            rover.tick(dt: dt, throttle: throttle, steering: steering, brake: brake)
        }
    }

    static func steering() {
        var left = Drive()
        var right = Drive()
        advance(&left, seconds: 2, steering: -1)
        advance(&right, seconds: 2, steering: 1)
        precondition(left.position.x < 0 && right.position.x > 0)
        precondition(left.heading < 0 && right.heading > 0)
        precondition(abs(left.heading + right.heading) < 0.001)
        precondition(abs(left.position.y - right.position.y) < 0.001)
        advance(&right, seconds: 1)
        precondition(abs(right.steer) < 0.001)

        // Check heading wrap and the bounded tire trail after repeated turns.
        advance(&left, seconds: 60, steering: -1)
        precondition(abs(left.heading) <= .pi && abs(left.bearing) <= .pi)
        precondition(left.travelled > 200 && (1...1000).contains(left.tracks.count))
    }

    static func brakingAndReverse() {
        var rover = Drive()
        advance(&rover, seconds: 5)
        precondition(abs(rover.speed * 3.6 - 16) < 0.001)
        precondition(rover.position.y < 0 && rover.spin < 0)
        var reversing = rover
        advance(&reversing, seconds: 1, throttle: -1)
        precondition(reversing.speed > 0 && reversing.speed < rover.speed)
        advance(&reversing, seconds: 5, throttle: -1)
        precondition(reversing.speed < 0)

        advance(&rover, seconds: 2, brake: true)
        precondition(rover.speed == 0)
        let stopped = rover
        advance(&rover, seconds: 1, brake: true)
        precondition(rover.position == stopped.position)
        advance(&rover, seconds: 3, throttle: -1)
        precondition(rover.position.y > stopped.position.y && rover.spin > stopped.spin)
        precondition(rover.speed < 0 && abs(rover.speed) < 16 / 3.6)
        advance(&rover, seconds: 1, throttle: -1, steering: 1)
        precondition(rover.heading < 0)
    }

    static func boundaries() {
        var rover = Drive()
        advance(&rover, seconds: 40)
        precondition(abs(length(rover.position) - 94) < 0.001)
        precondition(rover.station == 1)
        advance(&rover, seconds: 3, throttle: -1)
        precondition(length(rover.position) < 93)

        let lander = V2(11, 20)
        rover.reset()
        var closest: Float = .infinity
        for _ in 0..<(60 * 14) {
            let delta = lander - rover.position
            let turn = atan2(delta.x, -delta.y) - rover.heading
            let input = atan2(sin(turn), cos(turn)) * 2
            rover.tick(dt: dt, throttle: 1, steering: min(1, max(-1, input)))
            let distance = length(lander - rover.position)
            precondition(distance >= 5.549)
            closest = min(closest, distance)
        }
        precondition(closest < 5.551)
    }

    static func route(fps: Int) {
        var rover = Drive()
        var visited: [String] = []
        // Steer toward the displayed bearing. No teleporting or setting checkpoints.
        for _ in 0..<(fps * 90) {
            let goal = rover.target
            let station = rover.station
            let steering = min(1, max(-1, rover.bearing * 2))
            rover.tick(dt: 1 / Float(fps), throttle: 1, steering: steering)
            if rover.station != station {
                precondition(rover.station == station + 1 && length(rover.position - goal.point) < 4)
                visited.append(goal.name)
            }
            if rover.complete { break }
        }
        precondition(visited == ["Elbow Crater", "Spur Ridge", "Falcon Base"])
        precondition(rover.complete && rover.speed == 0)
        checkFrozen(rover)
        print("Route at \(fps) Hz passed, \(Int(rover.travelled)) m in \(Int(rover.elapsed)) s")

        rover.reset()
        precondition(rover.position == .zero && rover.heading == 0 && rover.speed == 0)
        precondition(rover.steer == 0 && rover.spin == 0 && rover.tracks.isEmpty)
        precondition(rover.travelled == 0 && rover.elapsed == 0 && rover.station == 0)
        precondition(!rover.paused && !rover.complete)
    }

    static func checkFrozen(_ state: Drive) {
        var copy = state
        advance(&copy, seconds: 1, throttle: -1, steering: -1)
        precondition(copy.position == state.position && copy.heading == state.heading)
        precondition(copy.speed == state.speed && copy.elapsed == state.elapsed)
        precondition(copy.travelled == state.travelled && copy.tracks.count == state.tracks.count)
    }

    static func main() {
        var rover = Drive()
        advance(&rover, seconds: 1)
        rover.paused = true
        checkFrozen(rover)
        steering()
        brakingAndReverse()
        boundaries()
        for fps in [30, 60, 90] { route(fps: fps) }
        print("All driving checks passed")
    }
}
