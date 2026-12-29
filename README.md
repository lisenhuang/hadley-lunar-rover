# Hadley

Drive an Apollo 15 Lunar Roving Vehicle across the surveyed terrain around Falcon, the lunar module at Hadley–Apennine. This native Apple Vision Pro game supports a window and an optional full immersive space.

![Apollo-style rover and Falcon in the immersive space on the Apple Vision Pro simulator](Screenshots/02-Immersive.jpg)

## The landing site

The playable area extends 195 m from Falcon. Both wheel contact and visible terrain use the same [2 m Apollo 15 elevation survey](https://data.lroc.im-ldi.com/lroc/view_rdr/NAC_DTM_APOLLO15). A [0.5 m orbital photo](https://data.lroc.im-ldi.com/lroc/view_rdr_product/NAC_DTM_APOLLO15_M111578606_50CM) contributes local brightness variation. The surrounding mountains come from the [SLDEM2015 lunar survey](https://pgda.gsfc.nasa.gov/products/54). The mesh preserves vertical scale and accounts for lunar curvature.

The Sun and Earth directions correspond to 2 August 1971 at 12:00 UTC. Earth is about 68° above the horizon, so look up in the immersive space to find it. Small rocks, soil texture, instrument details, astronaut and lighting are approximations. The maps were made after the mission and cannot capture every footprint or the precise appearance in 1971. See [sources and accuracy notes](CREDITS.md).

## Play

Open `Hadley.xcodeproj` in Xcode, select **Hadley** and choose an Apple Vision Pro simulator running visionOS 26 or later. Press Run. The game and all assets work offline.

1. Drag to orbit the parked rover. Use the headset button to enter the immersive space or stay in the game window.
2. Choose **Drive rover** to start. Switch between Exterior, Chase and Driver using the camera menu.
3. In the window, pinch and drag horizontally to steer. Release to straighten the wheels. Tap the arrow controls for small turns. In immersive mode use the arrow controls or keyboard.
4. Drive and Reverse hold their selected speeds. Brake brings you to a stop. The amber arrow points toward the next site. Pass within four metres to log a visit.
5. Visit **Rover Park**, the final rover parking location, then **ALSEP**, the science station, and finish beside **Falcon**. This short course connects real locations in a new order. Pause to check distance and elapsed time, or restart from the initial position.

| Keyboard | Action |
| --- | --- |
| W or up arrow | Start or drive forward |
| A and D or left and right arrows | Steer |
| S or down arrow | Reverse |
| Space | Brake |
| C | Switch Chase and Driver |
| P | Pause or resume |
| R | Return to the starting position |

## Simulator gallery

[Windowed game](Screenshots/01-Exterior.jpg) · [Immersive space](Screenshots/02-Immersive.jpg) · [Driving](Screenshots/03-Driving.jpg)

The following frames show the app’s Metal rendering on the Apple Vision Pro simulator GPU, captured separately from the SwiftUI controls. The crater view follows a 42 m test drive north from the start.

| [Exterior](Screenshots/Frames/Exterior.png) | [Chase](Screenshots/Frames/Chase.png) |
| --- | --- |
| ![Rover and lander](Screenshots/Frames/Exterior.png) | ![Looking across the plains](Screenshots/Frames/Chase.png) |
| [Driver](Screenshots/Frames/Driver.png) | [Crater](Screenshots/Frames/Crater.png) |
| ![Driver's seat](Screenshots/Frames/Driver.png) | ![At the rim](Screenshots/Frames/Crater.png) |

## Implementation and tests

SwiftUI hosts a Metal window and a Compositor Services renderer with ARKit world tracking. The driving model uses opposing front and rear axle steering, terrain-following suspension, rotating wheels and tyre tracks. Top speed is 16 km/h. The gauges on the physical model are static. Live speed and navigation appear in the controls.

Run the standalone driving tests from the project root.

```sh
swiftc Sources/Drive.swift Tests/DriveTests.swift -o /tmp/hadley-tests
/tmp/hadley-tests
```

The tests cover controls, pause, reset, lander and perimeter bounds, and complete traverses at 30, 60 and 90 Hz. Debug launch arguments include `--side`, `--drive`, `--seat`, `--immersive` and `--route-test`. The last feeds bearing-based steering into the same model used in play.

On Apple silicon, `Tools/simulator.sh <UDID>` builds and installs the debug app on a booted Apple Vision Pro simulator. Find the UDID with `xcrun simctl list devices available`. Run `Tools/render-tests.sh <UDID>` to check terrain samples and GPU command completion and write four PNGs to `.build/Frames`.

## Optional asset regeneration

Prebuilt resources are included. To rebuild the terrain, install Python 3, NumPy and SciPy. From the project root run `python3 Tools/terrain.py` and then `python3 Tools/rocks.py`. The first script downloads the source DEM and two byte ranges into `.build/maps`. The three cached sources total roughly 390 MB. `Tools/regolith.py` regenerates the sub-pixel material. Separate generators build the rover, driver, instruments and lander. The lander script uses DracoPy and downloads the original NASA model unless supplied a local GLB.
