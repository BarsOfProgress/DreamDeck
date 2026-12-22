<div align="center">
  <img src="src-tauri/icons/gridlock.svg" width="88" alt="">
  <h1>Gridlock</h1>
  <p><strong>A Stream Deck controller for Linux, designed for KDE Plasma on Wayland.</strong></p>
  <p>
    <a href="#gridlock-discord"><img alt="Gridlock Discord" src="https://img.shields.io/badge/Gridlock%20Discord-Linux-5865F2?style=flat-square"></a>
    <img alt="50 themes" src="https://img.shields.io/badge/themes-50-a78bfa?style=flat-square">
    <img alt="KDE Plasma" src="https://img.shields.io/badge/KDE-Plasma-38bdf8?style=flat-square">
    <img alt="Rust and Tauri" src="https://img.shields.io/badge/Rust-Tauri-fb923c?style=flat-square">
    <a href="LICENSE.md"><img alt="GPL version 3 or later" src="https://img.shields.io/badge/licence-GPL--3.0--or--later-34d399?style=flat-square"></a>
  </p>
  <p><a href="#optional-plugins">Optional plugins</a> · <a href="#gridlock-discord">Gridlock Discord</a> · <a href="#whats-different">What's different</a> · <a href="#build-on-linux">Build on Linux</a> · <a href="#credits-and-licence">Credits and licence</a></p>
</div>

Gridlock is an independent fork of **[OpenDeck](https://github.com/nekename/OpenDeck)** by **Aman Khanna (nekename) and contributors**. Drag actions onto your deck, customise keys and switch profiles as you move between apps.

Gridlock installs **without plugins**. Choose the [Starter Pack, Discord and Discord Phoenix, GPU Screen Recorder or Fluxer](#optional-plugins) to add the controls you use.

> **Modification notice** — BarsOfProgress modified OpenDeck on 18–22 December 2026. Gridlock is distributed under the [GNU GPL version 3 or later](LICENSE.md).

<div align="center">
  <img src=".github/readme/gridlock/themes.png" width="620" alt="Gridlock theme picker with Dracula selected and previews of dark, OLED and light palettes">
  <p><em>Choose a palette in Settings → General → Theme. Changes appear immediately.</em></p>
</div>

## Linux AppImage

[**Download Gridlock 2.14.4 · Linux x86-64**](https://github.com/BarsOfProgress/Gridlock/releases/download/v2.14.4/Gridlock-2.14.4-x86_64.AppImage)

Quit any running copy of Gridlock or OpenDeck. From the download folder, run

```sh
chmod +x Gridlock-2.14.4-x86_64.AppImage
./Gridlock-2.14.4-x86_64.AppImage
```

If your deck isn’t detected, check the [USB access rules](src-tauri/bundle/40-streamdeck.rules). The AppImage uses your existing profiles and plugins. For a new setup, choose your [optional plugins](#optional-plugins) before importing profiles.

## What's different

| | Gridlock changes |
|---|---|
| 🟣 Workspace | The device grid scales with the window. Drag the divider to give the property inspector more room. |
| 🔵 Action library | Drag plugin headers to reorder groups, or focus a header and press Alt + ↑ or ↓. Gridlock remembers the order. Plugin groups start collapsed. Colour icons help identify plugins, and search reveals matching actions. |
| 🟠 Key editing | Framed keys, smaller drag previews and a centred editor keep artwork and text controls together. |
| 🟢 Appearance | Choose from 25 dark and 25 light themes, including OLED. The desktop uses Inter, a custom Linux title bar and a monochrome tray icon. |
| 🟡 Startup | Launch with the `gridlock` executable. Start at login and Start minimized are separate preferences. |
| 🩷 Settings | General, Device and Advanced group related controls. Usage reporting has been removed. Existing image rotations still apply, with no rotation slider in Settings. |

OpenDeck's Rust backend, profiles, Stream Deck SDK and OpenAction plugin support, and embedded HTML property inspectors remain in place.

| Key editor · Graphite | Advanced settings · Porcelain |
|:---:|:---:|
| ![Run Command key artwork and text controls](.github/readme/gridlock/editor.png) | ![Plugin options and configuration backup tools](.github/readme/gridlock/settings.png) |

## Gridlock Discord

Gridlock Discord is an optional native Rust plugin for x86-64 Linux. Use it with Discord or Discord Phoenix, one client at a time. Assign keys for calls, channels, camera, sharing and soundboard playback, or turn a dial to adjust volume. Client support varies.

[Set up Gridlock Discord and authorise your application](extras/io.mef.discord.sdPlugin#install-and-authorize) · [Action coverage](extras/io.mef.discord.sdPlugin#action-coverage)

If you installed the old standalone Phoenix plugin, back up your profiles and replace its keys with Gridlock Discord actions before removing it. Gridlock drops keys whose plugin is missing.

## Optional plugins

Download a ZIP below and choose **Plugins → Install from file** in Gridlock. Select the ZIP without extracting it. Existing installations keep their plugins.

**Moving a profile to a fresh installation?** Install its plugins first. Gridlock removes keys whose plugins are missing when it loads a profile.

| Linux plugin | Actions | Download |
| --- | --- | --- |
| 🟠 [Starter Pack](extras/com.amansprojects.starterpack.sdPlugin) | **5** · Run commands, open URLs, simulate input, switch profiles and adjust brightness | [Starter Pack ZIP · x86-64](https://github.com/BarsOfProgress/Gridlock/releases/download/starter-v2.14.3/Gridlock-Starter-Pack.zip) |
| 🔵 [Gridlock Discord](extras/io.mef.discord.sdPlugin#install-and-authorize) | **17** · Discord and Discord Phoenix calls, camera, sharing, soundboard and volume | [Discord ZIP · x86-64](https://github.com/BarsOfProgress/Gridlock/releases/download/discord-v0.2.3/Gridlock-Discord.zip) |
| 🟢 [GPU Screen Recorder](extras/io.mef.gsr.sdPlugin#installation) | **11** · Record, pause, save replays, capture screenshots, stream and control recorder audio | [GPU Screen Recorder ZIP](https://github.com/BarsOfProgress/Gridlock/releases/download/gsr-v0.1.0/Gridlock-GPU-Screen-Recorder.zip) |
| 🟣 [Gridlock Fluxer](extras/io.mef.fluxer.sdPlugin#set-up) | **10** · Control voice and camera, change presence, send messages and check mentions | [Fluxer ZIP](https://github.com/BarsOfProgress/Gridlock/releases/download/fluxer-v0.1.0/Gridlock-Fluxer.zip) |

GPU Screen Recorder requires the Linux overlay UI with `gsr-ui-cli`. Fluxer voice controls use matching global keybinds in Fluxer Desktop. Select a plugin name above for dependencies and setup.

## Build on Linux

Install [Rust](https://rustup.rs/), [Deno](https://deno.com/), the [Tauri Linux prerequisites](https://v2.tauri.app/start/prerequisites/), and development packages for libudev and D-Bus.

```sh
git clone https://github.com/BarsOfProgress/Gridlock.git
cd Gridlock
deno install
deno task check
deno task build
(cd src-tauri && CARGO_TARGET_DIR=target cargo build --release --locked --features custom-protocol)
./src-tauri/target/release/gridlock
```

**Moving from OpenDeck?** Back up your configuration and quit OpenDeck before launching Gridlock. They share the OpenDeck configuration directory. The inherited `install_opendeck.sh` script installs upstream OpenDeck.

For hardware access, check the [Stream Deck udev rules](src-tauri/bundle/40-streamdeck.rules). To explore without hardware, run `bash design/validation/preview.sh` after building. This uses temporary profiles and requires Python 3 and a D-Bus session.

## Credits and licence

Gridlock builds on [OpenDeck at 010bee1](https://github.com/nekename/OpenDeck/tree/010bee1affb28e02ba5bdb961a1785fd680391f8). Thanks to Aman Khanna and the OpenDeck contributors for the device, profile and plugin infrastructure, and to the developers of [Tauri](https://tauri.app/), [rust-elgato-streamdeck](https://github.com/OpenActionAPI/rust-elgato-streamdeck) and [Phosphor Icons](https://phosphoricons.com/).

Gridlock and its optional plugins are free software under the [GNU General Public License, version 3 or any later version](LICENSE.md), without warranty. The original copyright and licence notices are retained. [Inter](static/fonts/inter/OFL.txt) is copyright © 2016 The Inter Project Authors and distributed under the SIL Open Font License 1.1.

Gridlock is independently maintained and is unaffiliated with Elgato.
