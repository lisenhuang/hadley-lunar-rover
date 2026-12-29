#!/bin/zsh
# Pass the UDID of a booted Apple Vision Pro simulator.
set -eu
cd "$(dirname "$0")/.."
: "${1:?Pass a booted Apple Vision Pro simulator UDID}"
stage="$PWD/.build/RenderTests"
output="$PWD/.build/Frames"
mkdir -p "$stage" "$output"
cp Resources/* "$stage/"
xcrun --sdk xrsimulator swiftc -target arm64-apple-xros26.0-simulator \
    -sdk "$(xcrun --sdk xrsimulator --show-sdk-path)" -O -whole-module-optimization \
    Sources/Drive.swift Sources/World.swift Sources/Renderer.swift Tests/RenderTests.swift -o "$stage/RenderTests"
xcrun simctl spawn "$1" "$stage/RenderTests" "$output"
