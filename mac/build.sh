#!/bin/bash
# Builds "Unknown Kitty Files.app" with the whole studio inside. Runs on a Mac with Apple's command line tools.
# mac/build.sh OUTPUT_FOLDER
set -euo pipefail
cd "$(dirname "$0")/.."
out=${1:-build}; app="$out/Unknown Kitty Files.app"; r="$app/Contents/Resources"
rm -rf "$app"; mkdir -p "$app/Contents/MacOS" "$r"
for a in arm64 x86_64; do swiftc -O -target $a-apple-macos12.0 mac/Studio.swift -o "$out/$a"; done
lipo -create "$out/arm64" "$out/x86_64" -output "$app/Contents/MacOS/Studio"; rm "$out/arm64" "$out/x86_64"
v=$(git rev-parse HEAD); t=$(mktemp -d)
git archive HEAD | tar x -C "$t"; echo "$v" > "$t/zip-version"; tar czf "$r/studio.tar.gz" -C "$t" .; rm -rf "$t"
cp mac/wait.html assets/fonts/Anton-Regular.ttf assets/fonts/HostGrotesk-Variable.woff2 "$r/"
i=$(mktemp -d)/i.iconset; mkdir "$i"
for s in 16 32 128 256 512; do
  sips -z $s $s assets/channel/logo.png --out "$i/icon_${s}x${s}.png" >/dev/null
  sips -z $((s * 2)) $((s * 2)) assets/channel/logo.png --out "$i/icon_${s}x${s}@2x.png" >/dev/null
done
iconutil -c icns "$i" -o "$r/icon.icns"
cat > "$app/Contents/Info.plist" <<P
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleIdentifier</key><string>com.unknownkittyfiles.app</string>
<key>CFBundleName</key><string>Unknown Kitty Files</string>
<key>CFBundleExecutable</key><string>Studio</string>
<key>CFBundleIconFile</key><string>icon</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleShortVersionString</key><string>1.0</string>
<key>CFBundleVersion</key><string>$(git rev-list --count HEAD)</string>
<key>LSMinimumSystemVersion</key><string>12.0</string>
<key>LSApplicationCategoryType</key><string>public.app-category.video</string>
<key>NSHighResolutionCapable</key><true/>
<key>NSAppTransportSecurity</key><dict><key>NSAllowsLocalNetworking</key><true/></dict>
<key>NSDesktopFolderUsageDescription</key><string>To put the studio's icon on your desktop and find earlier videos.</string>
<key>NSDocumentsFolderUsageDescription</key><string>To find an earlier studio, so your videos and settings are kept.</string>
<key>NSDownloadsFolderUsageDescription</key><string>To find your own meow recording, and to save the videos you download.</string>
</dict></plist>
P
codesign --force --deep -s - "$app"; codesign --verify --strict "$app"
ditto -c -k --keepParent "$app" "$out/Unknown Kitty Files.zip"
ls -lh "$out/Unknown Kitty Files.zip"
