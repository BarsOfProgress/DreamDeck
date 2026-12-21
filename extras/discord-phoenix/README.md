# Discord Phoenix · 0.1.9

Control Discord Phoenix from DreamDeck on Linux. The five actions cover mute, deafen, camera, screen sharing and soundboard playback. A soundboard key sends one playback request to Phoenix per press.

## Setup

1. Install and authorise the [original Discord plugin](https://github.com/OpenActionPlugins/discord) in DreamDeck if you have not already done so. Phoenix reads its saved authorisation locally. Renew expired access through the original plugin.
2. Install Python 3, websocket-client and Pillow for `/usr/bin/python3`. Noto Color Emoji enables Unicode artwork.
3. Start Discord Phoenix. The plugin checks that `$XDG_RUNTIME_DIR/discord-ipc-0` belongs to your user and the expected executable at `~/Documents/Phoenix/bin/discord-phoenix`. If necessary, set the correct executable path in [deck.py](io.mef.phoenix.sdPlugin/deck.py).
4. Quit DreamDeck. From the repository root, run the following commands for a fresh installation. If the destination already exists, back it up and move it aside first.

```sh
plugins="${XDG_CONFIG_HOME:-$HOME/.config}/opendeck/plugins"
mkdir -p "$plugins" &&
mkdir "$plugins/io.mef.phoenix.sdPlugin" &&
cp -R extras/discord-phoenix/io.mef.phoenix.sdPlugin/. "$plugins/io.mef.phoenix.sdPlugin/"
```

Restart DreamDeck and expand **Discord Phoenix**. Drag **Phoenix Soundboard** onto a key and choose a sound in the inspector. Search by sound or server name. The picker keeps frequency counts locally and downloads emoji artwork from Discord's CDN.

## Credits

Plugin by mef, included with DreamDeck under the [GNU GPL version 3 or later](../../LICENSE.md). DreamDeck added replacement SVG icons on 21 December 2026. The original Discord plugin and the Phoenix client are separate projects.
