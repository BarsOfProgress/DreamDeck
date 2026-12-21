# Discord Phoenix · 0.2.0

Control Discord Phoenix from DreamDeck on Linux. The five actions cover mute, deafen, camera, screen sharing and soundboard playback. A soundboard key sends one playback request to Phoenix per press.

## Setup

1. Install Python 3, websocket-client, Pillow, PyGObject with GTK 3, and libsecret's `secret-tool`. Enable a Secret Service provider such as KWallet or GNOME Keyring. Noto Color Emoji enables Unicode artwork.
2. Start Discord Phoenix. The plugin checks that `$XDG_RUNTIME_DIR/discord-ipc-0` belongs to your user and the expected executable at `~/Documents/Phoenix/bin/discord-phoenix`. If necessary, set the correct executable path in [deck.py](io.mef.phoenix.sdPlugin/deck.py).
3. Quit DreamDeck. From the repository root, run the following commands for a fresh installation. If the destination already exists, back it up and move it aside first.

```sh
plugins="${XDG_CONFIG_HOME:-$HOME/.config}/opendeck/plugins"
mkdir -p "$plugins" &&
mkdir "$plugins/io.mef.phoenix.sdPlugin" &&
cp -R extras/discord-phoenix/io.mef.phoenix.sdPlugin/. "$plugins/io.mef.phoenix.sdPlugin/"
```

## Authorise Discord Phoenix

Restart DreamDeck and expand **Discord Phoenix**. Select any Phoenix key and click **Authorise**. In the native window enter your own Discord application ID and client secret from the [Discord Developer Portal](https://discord.com/developers/applications). Choose **Authorise in Phoenix** and approve the request in the running Phoenix client. No other Discord plugin is required.

The plugin stores the application credentials and Discord tokens in your desktop keyring under **DreamDeck · Discord Phoenix**. It renews expiring access tokens when a refresh token is available. If access is revoked, authorise again. For a different application, quit DreamDeck, remove that keyring entry and reopen DreamDeck. Keep your secret out of profiles, chat and bug reports.

## Soundboard

Drag **Phoenix Soundboard** onto a key and choose a sound in the inspector. Search by sound or server name. The picker keeps frequency counts locally and downloads emoji artwork from Discord's CDN.

## Credits

Plugin by mef, included with DreamDeck under the [GNU GPL version 3 or later](../../LICENSE.md). DreamDeck added replacement SVG icons on 21 December 2026. The original Discord plugin and the Phoenix client are separate projects.
