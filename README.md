<div align="center">
  <img src="src-tauri/icons/dreamdeck.svg" width="88" alt="">
  <h1>DreamDeck</h1>
  <p><strong>A Stream Deck controller for Linux, designed for KDE Plasma on Wayland.</strong></p>
  <p>
    <a href="#discord-phoenix"><img alt="Discord Phoenix supported" src="https://img.shields.io/badge/Discord%20Phoenix-supported-5865F2?style=flat-square"></a>
    <img alt="50 themes" src="https://img.shields.io/badge/themes-50-a78bfa?style=flat-square">
    <img alt="KDE Plasma" src="https://img.shields.io/badge/KDE-Plasma-38bdf8?style=flat-square">
    <img alt="Rust and Tauri" src="https://img.shields.io/badge/Rust-Tauri-fb923c?style=flat-square">
    <a href="LICENSE.md"><img alt="GPL version 3 or later" src="https://img.shields.io/badge/licence-GPL--3.0--or--later-34d399?style=flat-square"></a>
  </p>
  <p><a href="#discord-phoenix">Discord Phoenix</a> · <a href="#whats-different">What's different</a> · <a href="#build-on-linux">Build on Linux</a> · <a href="#credits-and-licence">Credits and licence</a></p>
</div>

DreamDeck is an independent fork of **[OpenDeck](https://github.com/nekename/OpenDeck)** by **Aman Khanna (nekename) and contributors**. Drag actions onto your deck, customise keys and switch profiles as you move between apps.

**DreamDeck supports Discord Phoenix on Linux** through the [optional plugin included in this repository](extras/discord-phoenix).

> **Modification notice** — BarsOfProgress modified OpenDeck on 18–21 December 2026. DreamDeck is distributed under the [GNU GPL version 3 or later](LICENSE.md).

<div align="center">
  <img src=".github/readme/dreamdeck/themes.png" width="620" alt="DreamDeck theme picker with Dracula selected and previews of dark, OLED and light palettes">
  <p><em>Choose a palette in Settings → General → Theme. Changes appear immediately.</em></p>
</div>

## What's different

| | DreamDeck changes |
|---|---|
| 🟣 Workspace | The device grid scales with the window. Drag the divider to give the property inspector more room. |
| 🔵 Action library | Plugin groups start collapsed. Colour icons help identify plugins, and search reveals matching actions. |
| 🟠 Key editing | Framed keys, smaller drag previews and a centred editor keep artwork and text controls together. |
| 🟢 Appearance | Choose from 25 dark and 25 light themes, including OLED. The desktop uses Inter, a custom Linux title bar and a monochrome tray icon. |
| 🟡 Startup | Launch with the `dreamdeck` executable. Start at login and Start minimized are separate preferences. |
| 🩷 Settings | General, Device and Advanced group related controls. Usage reporting has been removed. Existing image rotations still apply, with no rotation slider in Settings. |

OpenDeck's Rust backend, profiles, Stream Deck SDK and OpenAction plugin support, and embedded HTML property inspectors remain in place.

| Key editor · Graphite | Advanced settings · Porcelain |
|:---:|:---:|
| ![Run Command key artwork and text controls](.github/readme/dreamdeck/editor.png) | ![Plugin options and configuration backup tools](.github/readme/dreamdeck/settings.png) |

## Discord Phoenix

Control **mute, deafen, camera and screen sharing** from your deck. Assign a **Phoenix Soundboard** key, search by sound or server, and pick a sound to play with one press.

The plugin handles its own Discord authorisation and stores credentials in the Linux desktop keyring. You can use it without installing the original Discord plugin.

[Install Discord Phoenix v0.2.1](extras/discord-phoenix#setup) · [Authorise your application](extras/discord-phoenix#authorise-discord-phoenix)

## Build on Linux

Install [Rust](https://rustup.rs/), [Deno](https://deno.com/), the [Tauri Linux prerequisites](https://v2.tauri.app/start/prerequisites/), and development packages for libudev and D-Bus.

```sh
git clone https://github.com/BarsOfProgress/DreamDeck.git
cd DreamDeck
deno install
deno task check
deno task build
(cd src-tauri && CARGO_TARGET_DIR=target cargo build --release --locked --features custom-protocol)
./src-tauri/target/release/dreamdeck
```

**Moving from OpenDeck?** Back up your configuration and quit OpenDeck before launching DreamDeck. They share the OpenDeck configuration directory. The inherited `install_opendeck.sh` script installs upstream OpenDeck.

For hardware access, check the [Stream Deck udev rules](src-tauri/bundle/40-streamdeck.rules). To explore without hardware, run `bash design/validation/preview.sh` after building. This uses temporary profiles and requires Python 3 and a D-Bus session.

## Credits and licence

DreamDeck builds on [OpenDeck at 010bee1](https://github.com/nekename/OpenDeck/tree/010bee1affb28e02ba5bdb961a1785fd680391f8). Thanks to Aman Khanna and the OpenDeck contributors for the device, profile and plugin infrastructure, and to the developers of [Tauri](https://tauri.app/), [rust-elgato-streamdeck](https://github.com/OpenActionAPI/rust-elgato-streamdeck) and [Phosphor Icons](https://phosphoricons.com/).

DreamDeck and its bundled starter plugin are free software under the [GNU General Public License, version 3 or any later version](LICENSE.md), without warranty. The original copyright and licence notices are retained. [Inter](static/fonts/inter/OFL.txt) is copyright © 2016 The Inter Project Authors and distributed under the SIL Open Font License 1.1.

DreamDeck is independently maintained and is unaffiliated with Elgato.
