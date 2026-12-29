# Hadley

Drive an Apollo 15 Lunar Roving Vehicle across an original stretch of lunar terrain in a native Apple Vision Pro game. Orbit the parked rover, follow it from behind or sit in the driver's seat. Complete the traverse by driving through Elbow Crater, Spur Ridge and Falcon Base in order.

## Run on visionOS

Open `Hadley.xcodeproj` in Xcode, select the **Hadley** scheme and choose an Apple Vision Pro simulator running visionOS 26 or later. Press Run. The project includes the meshes, terrain and Metal source. The game runs offline.

For an Apple silicon Mac with a booted Vision Pro simulator, the command-line alternative is `Tools/simulator.sh <simulator-UDID>`. Run `xcrun simctl list devices available` to find the UDID. The script builds a debug app with the visionOS simulator SDK and installs it only on the specified simulator.

## Driving

- Drag the exterior view to inspect the rover. Choose **Drive rover** to start moving. The camera menu switches between Exterior, Chase and Driver.
- In Chase or Driver, pinch and drag left or right across the view to steer. Release to straighten the wheels. The arrow buttons make smaller turns.
- Drive and Reverse hold their selected speeds. Brake slows to a stop. The amber arrow points toward the next site. Pass within four metres of its centre to record the visit.
- The headset button opens an optional immersive space. The control window can be moved below your line of sight. Use the steering buttons or a keyboard in this mode.
- Pause to check the distance and elapsed time or return to base. Crossing the third site ends the run.

| Keyboard | Action |
| --- | --- |
| W or up arrow | Start or drive forward |
| A and D or left and right arrows | Steer |
| S or down arrow | Reverse |
| Space | Brake |
| C | Switch between Chase and Driver |
| P | Pause or resume |
| R | Return to the starting position |

## Implementation

SwiftUI provides the controls. The Metal renderer shares one terrain and vehicle model between an MTKView window and a Compositor Services immersive space. The immersive renderer uses ARKit world tracking for the camera. The rover has separately steered and rotating wheels, terrain-following suspension, a dynamic shadow and a tyre trail.

The route is a short fictional course. The playable radius is 94 m, and the top forward speed is 16 km/h. Steering uses opposed front and rear wheel angles. The terrain, rock placement, sky composition, light direction, stationary gauge needles and many equipment details are artistic approximations. The course uses a simplified motion model. It does not simulate the full lunar environment or reconstruct the actual traverses.

## Tests and assets

Run the driving checks from the project directory.

```sh
swiftc Sources/Drive.swift Tests/DriveTests.swift -o /tmp/hadley-tests
/tmp/hadley-tests
```

The tests cover steering and steering recovery, braking, reverse, the lander and perimeter limits, pause, reset and three complete traverses at different tick rates. Debug launch arguments include `--side`, `--drive`, `--seat`, `--immersive` and `--route-test`. The last one feeds bearing-based steering into the same driving model used in play.

The optional Python generators under `Tools` reproduce the bundled geometry and surface data. Run `terrain.py` before `rocks.py` from the project root. The scripts use Python 3 with NumPy, SciPy and DracoPy. Only the lander generator fetches a model, unless a local GLB path is supplied. See [Credits](CREDITS.md) for source material.
