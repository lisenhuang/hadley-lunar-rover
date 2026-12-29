#!/bin/zsh
# Build natively for an Apple silicon simulator, even if Xcode's destination picker is unavailable.
set -eu
cd "$(dirname "$0")/.."
APP="$PWD/.build/Hadley.app"
mkdir -p "$APP"
SDK=$(xcrun --sdk xrsimulator --show-sdk-path)
xcrun --sdk xrsimulator swiftc -parse-as-library -target arm64-apple-xros26.0-simulator -sdk "$SDK" -D DEBUG -O -whole-module-optimization Sources/*.swift -o "$APP/Hadley"
cp Resources/* "$APP/"
sed -e 's/$(PRODUCT_BUNDLE_IDENTIFIER)/nz.hadley.LunarDrive/g' -e 's/$(EXECUTABLE_NAME)/Hadley/g' -e 's/$(PRODUCT_NAME)/Hadley/g' -e 's/$(CURRENT_PROJECT_VERSION)/1/g' -e 's/$(MARKETING_VERSION)/1.0/g' Info.plist > "$APP/Info.plist"
plutil -insert MinimumOSVersion -string '26.0' "$APP/Info.plist"
plutil -insert UIDeviceFamily -json '[7]' "$APP/Info.plist"
plutil -insert CFBundleSupportedPlatforms -json '["XRSimulator"]' "$APP/Info.plist"
codesign --force --sign - "$APP"
if [[ $# -ge 1 ]]; then
    TARGET="$1"
    shift
    xcrun simctl install "$TARGET" "$APP"
    xcrun simctl launch --terminate-running-process "$TARGET" nz.hadley.LunarDrive "$@"
fi
