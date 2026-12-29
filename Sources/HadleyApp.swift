import SwiftUI
import MetalKit
import Combine

@main
struct HadleyApp: App {
    @StateObject private var game = Game()
    var body: some Scene {
        WindowGroup {
            Dashboard(game:game)
        }
        .windowStyle(.plain)
        .windowResizability(.contentSize)
        ImmersiveSpace(id:"Moon") {
            MoonSpace(game:game)
        }
        .immersionStyle(selection:.constant(.full),in:.full)
    }
}

@MainActor
final class Game: NSObject, ObservableObject {
    @Published var frame = FrameState()
    @Published var driving = false
    @Published var immersive = false
    @Published var error: String?
    @Published var throttle: Float = 0
    @Published var direction: Float = 0
    private var timer: CADisplayLink?
    private var last: TimeInterval?
    private var turnUntil = 0.0
    private var keys = Set<String>()
    private var brake = false
    private var demo = false
    private var turnPulse: Float = 0
    private var dragStart: (Float,Float)?
    let exchange = FrameExchange()

    func start() {
        guard timer == nil else { return }
        let link = CADisplayLink(target:self,selector:#selector(update(_:)))
        link.preferredFramesPerSecond = 60
        link.add(to:.main,forMode:.common)
        timer = link
        #if DEBUG
        let args = ProcessInfo.processInfo.arguments
        if args.contains("--drive") || args.contains("--seat") || args.contains("--route-test") {
            play()
            if args.contains("--seat") { camera(.seat) }
            demo = args.contains("--route-test")
            throttle = 1
        }
        if args.contains("--side") { frame.orbit = 0.61; frame.tilt = 0.15 }
        #endif
    }
    @objc private func update(_ link: CADisplayLink) {
        defer { last = link.timestamp }
        guard let last, driving, !frame.drive.paused, !frame.drive.complete else { return }
        let now = CACurrentMediaTime()
        var dt = min(Float(link.timestamp-last),0.15)
        let steer: Float = keys.contains("left") ? -1 : keys.contains("right") ? 1 : (now < turnUntil ? turnPulse : direction)
        var next = frame.drive
        while dt > 0 {
            let step = min(dt,1/60)
            let input = demo ? next.bearing*2.1 : steer
            next.tick(dt:step,throttle:throttle,steering:input,brake:brake)
            dt -= step
        }
        if frame.drive.station != next.station { print("Surveyed station \(next.station), \(next.travelled) m") }
        frame.drive = next
        exchange.store(frame)
    }
    func play() {
        if frame.drive.complete { reset() }
        driving = true
        camera(frame.camera == .survey ? .chase : frame.camera)
        setSpeed(1)
    }
    func reset() {
        demo = false
        driving = false
        frame = FrameState()
        brake = false
        throttle = 0
        clearInputs()
        exchange.store(frame)
    }
    func pause() {
        frame.drive.paused.toggle()
        if !frame.drive.paused && frame.camera != .survey { camera(frame.camera) }
        clearInputs()
    }
    func clearInputs() {
        direction = 0
        keys.removeAll()
        turnUntil = 0
        dragStart = nil
    }
    func camera(_ mode: Camera) {
        frame.camera = mode
        frame.orbit = 0
        frame.tilt = 0
        exchange.store(frame)
    }
    func setSpeed(_ demand: Float) {
        demo = false
        throttle = demand
        brake = demand == 0
    }
    func turn(_ sign: Float) {
        demo = false
        turnPulse = sign
        turnUntil = CACurrentMediaTime()+0.24
    }
    func drag(_ translation: CGSize) {
        if driving && !frame.drive.paused {
            demo = false
            direction = min(1,max(-1,Float(translation.width)/110))
        } else {
            if dragStart == nil { dragStart = (frame.orbit,frame.tilt) }
            if let (angle,y) = dragStart {
                frame.orbit = angle-Float(translation.width)*0.006
                frame.tilt = min(3.2,max(-1.35,y+Float(translation.height)*0.008))
                exchange.store(frame)
            }
        }
    }
    func endDrag() { direction = 0; dragStart = nil }
    func handle(_ key: KeyPress) -> KeyPress.Result {
        let down = key.phase != .up
        switch key.key {
        case .leftArrow, "a", .rightArrow, "d":
            let name = key.key == .leftArrow || key.key == "a" ? "left" : "right"
            if down { demo = false; keys.insert(name) } else { keys.remove(name) }
        case .upArrow, "w": if down { if !driving { play() } else { setSpeed(1) } }
        case .downArrow, "s": if down { setSpeed(-1) }
        case .space: if down { setSpeed(0) }
        case "c": if down { camera(frame.camera == .seat ? .chase : .seat) }
        case "p": if down && driving && !frame.drive.complete { pause() }
        case "r": if down { reset() }
        default: return .ignored
        }
        return .handled
    }
}

struct GameSurface: UIViewRepresentable {
    @ObservedObject var game: Game

    final class Delegate: NSObject, MTKViewDelegate {
        var renderer: Renderer?
        var state = FrameState()
        func mtkView(_ view: MTKView, drawableSizeWillChange size: CGSize) { view.setNeedsDisplay() }
        func draw(in view: MTKView) {
            guard let r = renderer, let pass = view.currentRenderPassDescriptor,
                  let drawable = view.currentDrawable, let cmd = r.queue.makeCommandBuffer() else { return }
            let (camera,lens) = r.prepare(state,cmd)
            r.draw(cmd,pass,camera,perspective(lens,Float(view.drawableSize.width/view.drawableSize.height)))
            cmd.present(drawable)
            cmd.commit()
        }
    }

    func makeCoordinator() -> Delegate { Delegate() }
    func makeUIView(context: Context) -> MTKView {
        let device = MTLCreateSystemDefaultDevice()!
        let view = MTKView(frame:.zero,device:device)
        view.isPaused = true
        view.enableSetNeedsDisplay = true
        view.colorPixelFormat = .bgra8Unorm_srgb
        view.depthStencilPixelFormat = .depth32Float
        view.sampleCount = device.supportsTextureSampleCount(4) ? 4 : 1
        view.isOpaque = true
        view.delegate = context.coordinator
        do {
            context.coordinator.renderer = try Renderer(device,format:view.colorPixelFormat,samples:view.sampleCount)
        } catch {
            print(error)
            Task { @MainActor in game.error = error.localizedDescription }
        }
        return view
    }
    func updateUIView(_ view: MTKView, context: Context) {
        context.coordinator.state = game.frame
        view.setNeedsDisplay()
    }
}

let amber = Color(red:1,green:0.67,blue:0.235)
struct MissionPatch: View {
    var body: some View {
        Canvas { c, s in
            let p=CGPoint(x:s.width/2,y:s.height/2)
            c.translateBy(x:p.x,y:p.y)
            c.rotate(by:.degrees(-38))
            c.stroke(Path(ellipseIn:CGRect(x:-20,y:-20,width:40,height:40)),with:.color(.white),lineWidth:2)
            c.stroke(Path(ellipseIn:CGRect(x:-30,y:-7,width:60,height:14)),with:.color(amber),lineWidth:2.7)
            c.fill(Path(ellipseIn:CGRect(x:21,y:-7,width:7,height:7)),with:.color(amber))
        }.frame(width:54,height:54)
    }
}
struct Dashboard: View {
    @ObservedObject var game: Game
    @Environment(\.openImmersiveSpace) var enter
    @Environment(\.dismissImmersiveSpace) var exit
    @Environment(\.scenePhase) var phase
    @State private var transitioning = false
    @FocusState private var focused: Bool
    private var drive: Drive { game.frame.drive }
    private var mode: Camera { game.frame.camera }
    var body: some View {
        ZStack {
            if !game.immersive {
                GameSurface(game:game)
                    .overlay(LinearGradient(stops:[.init(color:.black.opacity(0.45),location:0),.init(color:.clear,location:0.22),.init(color:.clear,location:0.64),.init(color:.black.opacity(0.84),location:1)],startPoint:.top,endPoint:.bottom))
                    .contentShape(Rectangle())
                    .gesture(DragGesture(minimumDistance:4).onChanged { game.drag($0.translation) }.onEnded { _ in game.endDrag() })
            }
            VStack(spacing:14) {
                header
                    .padding(game.immersive ? 14 : 0)
                    .background(.black.opacity(game.immersive ? 0.62 : 0), in: Capsule())
                Spacer()
                if let error = game.error { Text(error).padding().background(.black,in:.rect(cornerRadius:16)) }
                if !game.driving || drive.complete || drive.paused {
                    Group {
                        if game.driving { summary } else { intro }
                    }
                    .padding(game.immersive ? 18 : 0)
                    .background(.black.opacity(game.immersive ? 0.7 : 0), in: .rect(cornerRadius:40))
                } else { controls }
            }
            .padding(.horizontal,game.immersive ? 24 : 42)
            .padding(.vertical,game.immersive ? 20 : 34)
        }
        .frame(width:game.immersive ? 920 : 1380,height:850)
        .background(.black.opacity(game.immersive ? 0 : 1))
        .clipShape(.rect(cornerRadius:42))
        .foregroundStyle(.white)
        .focusable().focused($focused).focusEffectDisabled()
        .onKeyPress(phases:[.down,.up]) { game.handle($0) }
        .onAppear {
            focused = true
            game.start()
            #if DEBUG
            if ProcessInfo.processInfo.arguments.contains("--immersive") {
                Task {
                    try? await Task.sleep(for:.seconds(1.6))
                    await toggleSpace()
                }
            }
            #endif
        }
        .onChange(of:phase) { _,new in
            if new == .background && game.driving && !drive.paused && !game.immersive && !transitioning { game.pause() }
        }
    }
    private var header: some View {
        HStack(spacing:14) {
            if game.driving {
                Image(systemName:drive.complete ? "checkmark.circle.fill" : "location.north.fill")
                    .font(.system(size:25,weight:.bold)).foregroundStyle(amber)
                    .rotationEffect(.radians(drive.complete ? 0 : Double(drive.bearing)))
                    .frame(width:54,height:54).background(.white.opacity(0.13),in:Circle())
                VStack(alignment:.leading,spacing:4) {
                    small(drive.complete ? "SURVEY COMPLETE" : "STATION 0\(drive.station+1)  /  03")
                    Text(drive.complete ? "Falcon Base" : "\(drive.target.name)   \(Int(drive.distance.rounded())) m")
                        .font(.system(size:23,weight:.semibold)).monospacedDigit()
                }
            } else {
                MissionPatch()
                VStack(alignment:.leading,spacing:4) {
                    Text("HADLEY").font(.system(size:26,weight:.bold,design:.rounded)).tracking(5)
                    small("APOLLO 15")
                }
            }
            Spacer()
            cameraMenu
            round(game.immersive ? "visionpro.slash" : "visionpro",game.immersive ? "Exit immersion" : "Enter immersion") {
                Task { await toggleSpace() }
            }.disabled(transitioning)
            if game.driving && !drive.complete {
                round(drive.paused ? "play.fill" : "pause.fill",drive.paused ? "Resume" : "Pause") { game.pause() }
            }
        }.shadow(color:.black.opacity(0.75),radius:7)
    }
    private var cameraMenu: some View {
        Menu {
            ForEach(Camera.allCases,id:\.self) { cam in
                Button { game.camera(cam) } label: {
                    if cam == mode { Label(cam.rawValue,systemImage:"checkmark") }
                    else { Text(cam.rawValue) }
                }
            }
        } label: {
            HStack(spacing:10) {
                Image(systemName:"camera.fill")
                Text(mode.rawValue)
                Image(systemName:"chevron.down").font(.system(size:13,weight:.bold))
            }.font(.system(size:19,weight:.semibold)).padding(.horizontal,6)
        }.frame(height:54)
    }
    func small(_ text: String) -> some View {
        Text(text).tracking(2.4).font(.system(size:14,weight:.bold,design:.monospaced)).foregroundStyle(amber)
    }
    func round(_ icon: String,_ label: String,_ action: @escaping ()->Void) -> some View {
        Button(action:action) { Image(systemName:icon).font(.system(size:22,weight:.medium)).frame(width:54,height:54) }
            .buttonBorderShape(.circle).accessibilityLabel(label).help(label)
    }
    func primary(_ name: String,_ icon: String,_ action: @escaping ()->Void) -> some View {
        Button(action:action) {
            HStack(spacing:14) {
                Text(name).font(.system(size:23,weight:.bold))
                Image(systemName:icon).font(.system(size:21,weight:.bold))
            }
            .frame(height:66).padding(.horizontal,30)
            .foregroundStyle(Color.black)
            .background(amber,in:Capsule())
        }.buttonStyle(.plain).hoverEffect(.highlight)
    }
    var intro: some View {
        HStack(alignment:.center) {
            VStack(alignment:.leading,spacing:7) {
                if !game.immersive { small("HADLEY APENNINE  /  1971") }
                Text("Lunar Rover").font(.system(size:game.immersive ? 28 : 52,weight:.semibold)).tracking(-1.6)
                if !game.immersive {
                    Text("Drag to look around  •  Visit three survey stations").font(.system(size:20,weight:.medium)).foregroundStyle(.white.opacity(0.81))
                }
            }
            Spacer()
            primary("Drive rover","arrow.right") { game.play() }
        }
    }
    var controls: some View {
        VStack(spacing:15) {
            if !game.immersive {
                Text(length(drive.position)>188 ? "Survey boundary · Reverse to return" : "Drag to steer  •  Tap a gear to keep moving")
                    .font(.system(size:17,weight:.medium)).foregroundStyle(.white.opacity(0.92)).shadow(radius:3)
            }
            HStack(spacing:14) {
                round("chevron.left","Steer left") { game.turn(-1) }
                round("chevron.right","Steer right") { game.turn(1) }
                Divider().frame(height:37)
                HStack(alignment:.lastTextBaseline,spacing:6) {
                    Text(String(format:"%.1f",abs(drive.speed)*3.6)).font(.system(size:31,weight:.semibold,design:.rounded)).monospacedDigit()
                    Text("km/h").font(.system(size:16,weight:.medium)).foregroundStyle(.secondary)
                }.frame(width:126)
                Divider().frame(height:37)
                gear("Reverse",-1)
                gear("Brake",0)
                gear("Drive",1)
            }
            .padding(.horizontal,18).padding(.vertical,13)
            .background(.black.opacity(0.68),in:Capsule())
            .overlay(Capsule().stroke(.white.opacity(0.22),lineWidth:1))
        }
    }
    func gear(_ text: String,_ demand: Float) -> some View {
        Button { game.setSpeed(demand) } label: {
            Text(text).font(.system(size:19,weight:.semibold))
                .frame(width:109,height:54)
                .foregroundStyle(game.throttle == demand ? .black : .white)
                .background(game.throttle == demand ? amber : .white.opacity(0.14),in:Capsule())
        }.buttonStyle(.plain).hoverEffect(.highlight)
    }
    var summary: some View {
        HStack {
            VStack(alignment:.leading,spacing:5) {
                small(drive.complete ? "3 STATIONS SURVEYED" : "TRAVERSE PAUSED")
                Text("\(Int(drive.travelled)) m   /   \(Int(drive.elapsed)) s").font(.title)
            }
            Spacer()
            Button("Return to base") { game.reset() }
            primary(drive.complete ? "Drive again" : "Resume","arrow.right") {
                if drive.complete { game.play() } else { game.pause() }
            }
        }
    }
    @MainActor func toggleSpace() async {
        guard !transitioning else { return }
        transitioning = true
        defer { transitioning = false }
        if game.immersive {
            await exit()
            game.immersive = false
        } else {
            game.error = nil
            game.exchange.store(game.frame)
            switch await enter(id:"Moon") {
            case .opened: game.immersive = true
            case .error: game.error = "Couldn’t enter the immersive space. Try again."
            default: break
            }
        }
    }
}
