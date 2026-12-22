# Gridlock Discord 0.2.3

Native x86-64 Linux plugin for Gridlock, targeting Arch Linux and KDE Plasma 6 on Wayland. Independent GPL-3.0-or-later implementation. No Wine, X11 hotkeys, bot, account password or personal Discord session token. This is an experimental release. Authorization has been tested on Discord Phoenix. Stock Discord still needs live validation.

## Install and authorize

1. Install Discord or Discord Phoenix, OpenSSL 3, libsecret (secret-tool), KDialog, kconfig and xdg-utils. Enable a Secret Service provider such as KWallet. Start Discord and log in.
2. [Download the x86-64 Linux plugin](https://github.com/BarsOfProgress/Gridlock/releases/download/discord-v0.2.3/Gridlock-Discord.zip) and import the ZIP via **Plugins → Install from file**. If Gridlock Discord is already installed, keep it. Place a Gridlock Discord action on a key.
3. Create your own application in the [Discord developer portal](https://discord.com/developers/applications). Discord restricts RPC to approved apps or registered testers of unapproved apps. Access to particular scopes can still be refused. You cannot use Elgato's approval for this application.
4. Select **Authorize** in the inspector. Enter the application ID and application secret in the KDE dialogs, then approve Discord's prompt. Under **Authorization options**, select every permission you need together. Media and notification permissions default on for their respective tiles. Reauthorizing replaces the previous grant. If the client refuses these scopes, use a Mute inspector for base access. The command-line equivalent is `gridlock-discord --authorize` with optional `--media` and `--alerts` on the installed binary.
5. Use **Browse** or enter IDs manually. Discord Developer Mode enables Copy ID. Pick a server before browsing channels. Choose a user while in the same call.

Only use an application you control on a trusted desktop. The local keyring entry under application io.mef.discord holds the client ID, secret and OAuth tokens. Never ship a shared secret. To disconnect, quit Gridlock, revoke the app in Discord and run `secret-tool clear application io.mef.discord`. No secrets belong in profiles or inspector fields.

The default socket is $XDG_RUNTIME_DIR/discord-ipc-0. The socket peer must have your UID and match the trusted executable. For Phoenix, save its absolute binary path as the only line of `~/.config/gridlock-discord/executable` (or under XDG_CONFIG_HOME). GRIDLOCK_DISCORD_EXE takes precedence, with /opt/discord/Discord as the default. Run the installed binary with `--check` to verify login and voice access without changing audio settings. For alternate installs set GRIDLOCK_DISCORD_EXE and GRIDLOCK_DISCORD_SOCKET in Gridlock's launch environment to the trusted executable and socket. Sandboxes and IPC proxies may prevent verification. A browser tab has no native Discord socket.

## Action coverage

| Action | Settings and behavior |
| --- | --- |
| Mute, Deafen | Toggle, on or off. Lit when enabled. |
| Push to Talk, Push to Mute | Talk sends native active on/off in PTT mode. In Voice Activity mode hold to unmute or mute. Release sets the opposite state. Only one hold at a time. |
| Voice Input Mode | Switch Voice Activity and Push to Talk. Configure Discord's own PTT binding separately. |
| Voice Channel | Toggle, join or leave. Allow move opts into switching calls. Leave disconnects the current call. Displays channel name and voice-state count when available. |
| Text Channel | Select a channel by ID. |
| Server | Open a server through the desktop discord URI handler. No live server badges or aggregate presence counts. |
| Volume | Input 0–100 or output 0–200. Raise, lower or set. Dial rotation uses the step, dial press toggles mute or deafen. |
| User Volume | Current call member. Raise, lower, set or toggle local mute. Rotate to adjust, press dial to toggle local mute. Numeric feedback without avatars. |
| Set Audio Device | Select input, output or both. For Both, set Device to the output and Input to the microphone. |
| Camera, Screen Share | Request a client toggle. Media state depends on events. The client and Wayland portal handle source selection and prompts. |
| Soundboard | Send one playback request per press. Optional source server. Uses original static artwork. Requires client and server support. |
| Recent Notifications | Tap opens the latest alert channel. Hold for 600 ms to clear the local count. Both gestures are configurable. Requires notification access. |
| Server Stats | Count guild-tagged alerts with the same gestures. Optional public Discord server widget reports online count every two minutes when enabled. |
| Discord Popups · Plasma | Toggle ShowPopups in plasmanotifyrc for Applications/discord. Lit when disabled. This persistent desktop preference affects popups only. In-app notification settings, sounds and differently named clients are unaffected. |

**Microphone caution.** The dedicated PUSH_TO_TALK command is client-dependent. Voice Activity holds change self-mute. A crash, lost release event, client delay or rate limit can leave the mic open. Verify mute in Discord after interruptions. Talk requests mute on disappearance and orderly socket shutdown. Push to Mute only unmutes on an explicit release. These controls are unsuitable as a privacy interlock.

Voice settings poll about every two seconds, membership about every eight, with extra refreshes after input. Slow RPC calls can delay controls. Failures can leave stale key state. Camera, screen sharing and soundboard use optional client extensions outside Discord's published RPC contract. They may return errors or never acknowledge a request. Playback is never automatically retried. There is no public RPC equivalent for complete server unread state or global notification toggling.

On errors check Gridlock's plugin stderr log under ~/.local/share/opendeck/logs/plugins/. Check the socket, app tester access, D-Bus keyring and channel permissions. The plugin reconnects after failed refreshes and attempts token renewal at login near expiry. Reauthorize revoked credentials. Rate limits apply.

## Clean-room research

The [Elgato listing](https://marketplace.elgato.com/product/discord-e3559f36-d31d-4529-ab1f-739955e2ac7a) advertises 15 actions. Its [usage guide](https://www.elgato.com/us/en/explorer/products/marketplace/lead-your-community-with-the-discord-stream-deck-plugin/) shows key feedback, per-user dials, sound icons, server badges and channel counts. The [pedal setup guide](https://help.elgato.com/hc/en-us/articles/4422740578189-Elgato-Stream-Deck-Pedal-Discord-Plugin-Setup) describes authorization on first use and rate limits. This implementation uses explicit authorization. The initial implementation used public descriptions. For 0.2.0 we statically examined an archived Windows package for interoperability. See [the signal map](SIGNALS.md) for evidence, action groupings and limitations. No vendor implementation or assets are included. No live trial of the Windows/macOS plugin was performed.

Compared the [OpenAction Discord feature list](https://github.com/OpenActionPlugins/discord) and Gridlock's GPL Phoenix integration for available command names and event semantics. Source, SVG drawings and controls here are new. Gridlock launches the Rust process with registration arguments. The host and inspector exchange OpenAction JSON over separate loopback WebSockets. The plugin uses [Discord RPC](https://docs.discord.com/developers/topics/rpc) v1 over Unix sockets with little-endian opcode and length, nonce-matched replies and ping/pong. AUTHORIZE returns a code for HTTPS [OAuth token exchange](https://docs.discord.com/developers/topics/oauth2). AUTHENTICATE starts the local session. No assumptions about Elgato's private OAuth infrastructure are required.

## Build, verify and distribute

Run in this directory with current stable Rust, pkgconf, OpenSSL headers and Python 3. Chromium, uv and KDE command-line tools are needed for smoke tests.

```sh
cargo test --locked
cargo clippy --locked --all-targets -- -D warnings
python package.py
uv run --with websockets python smoke.py target/distribution/io.mef.discord.sdPlugin/x86_64-unknown-linux-gnu/bin/gridlock-discord
uv run --with playwright python inspector_test.py
```

The smoke test substitutes both hosts, keyring and URI launcher, isolates KDE configuration and injects a deliberate RPC rejection. The inspector test uses Chromium with a fake WebSocket. Regenerate bundled art and manifest with python artwork.py. The release files in target/distribution include the install archive, corresponding source, checksums and embedded third-party notices. Publish the source tarball alongside the binary.

Gridlock reads the external [OpenAction registry](https://github.com/OpenActionAPI/plugins). marketplace/catalogue.json is a draft for a proposed standalone repository. Confirm or replace the proposed URL, put the source at that repository's root with LICENSE.md, set the openaction topic and matching description, and attach the archive to a matching versioned release. Submit the catalogue entry in native plugin URL order and marketplace/icons/io.mef.discord.png to the registry by pull request. Keep the AI-assisted flag. Registry review and Discord approval are separate. No release or listing has been published.

## Button colors

The 29 button faces use solid original glyphs on blurple. Green indicates an active connection, hold or selection. Red marks muted or suppressed audio and popups. Pink flags recent activity. State-specific shapes also distinguish these pairs. The artwork is generated locally by artwork.py.

## Optional local button artwork

To use the inspected Elgato archive for 13 matching tiles, run `python local_icons.py --apply /path/to/discord.zip` from this directory. Only the exact archive digest in SIGNALS.md is supported. Run `python local_icons.py --restore` to reset those 13 tiles to this checkout's original artwork. Restart Gridlock after switching. Plugin updates can reset the icons. The tool changes installed SVGs only. The release retains original Gridlock artwork. Server navigation, Camera, Screen Share and Plasma popups keep their Gridlock icons. Alerts and Server Stats use the archived base image with Gridlock's numeric title.
