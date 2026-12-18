#!/usr/bin/env bash
# Run a release build with temporary profiles, isolated from the desktop service.
set -eu
cd "$(dirname "$0")/../.."
root=$(mktemp -d)
trap 'rm -rf -- "$root"' EXIT
export XDG_CONFIG_HOME="$root/config" XDG_DATA_HOME="$root/data" XDG_CACHE_HOME="$root/cache"
plugin="$XDG_CONFIG_HOME/opendeck/plugins/dev.preview.sdPlugin"
mkdir -p "$plugin"
install -m755 design/validation/device.ts "$plugin/device"
cp static/cube.png "$plugin/icon.png"
cat > "$XDG_CONFIG_HOME/opendeck/settings.json" <<'JSON'
{"autolaunch":false,"background":false,"brightness":50,"developer":false,"disableelgato":true,
 "language":"en","rotation":0,"separatewine":false,"sleep_timeout_minutes":0,
 "sleep_when_computer_locked":false,"statistics":false,"updatecheck":false,"version":"2.14.3"}
JSON
python3 - "$plugin/manifest.json" "${1:-0}" <<'PY'
import json, sys
actions = [dict(Name=f"Test action {i}", UUID=f"dev.preview.action{i}", Icon="icon",
                States=[dict(Image="icon")]) for i in range(int(sys.argv[2]))]
with open(sys.argv[1], "w") as stream:
    json.dump(dict(Name="Preview", Author="QA", Icon="icon", Actions=actions,
                   Version="1.0.0", DeviceNamespace="qa", Category="Preview",
                   CodePathLin="device", OS=[dict(Platform="linux")]), stream)
PY
dbus-run-session -- ./src-tauri/target/release/dreamdeck
