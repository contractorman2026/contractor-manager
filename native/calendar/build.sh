#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
out="$PWD/.calendar-build"
mkdir -p "$out"
stage=$(mktemp -d "$out/build.XXXXXX")
app="$stage/Contractor Calendar.app"
mkdir -p "$app/Contents/MacOS"
cp native/calendar/Info.plist "$app/Contents/Info.plist"
xcrun swiftc -parse-as-library -O -module-cache-path "$out/modules" -target "$(uname -m)-apple-macosx14.0" \
  native/calendar/Bridge.swift -o "$app/Contents/MacOS/ContractorCalendar" \
  -Xlinker -sectcreate -Xlinker __TEXT -Xlinker __info_plist -Xlinker native/calendar/Info.plist
codesign --force --sign - "$app"
codesign --verify --strict "$app"
ditto "$app" "$out/Contractor Calendar.app"
codesign --verify --strict "$out/Contractor Calendar.app"
