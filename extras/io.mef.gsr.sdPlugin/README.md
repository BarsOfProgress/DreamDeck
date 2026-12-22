# GPU Screen Recorder for Gridlock

Optional Linux plugin for the GPU Screen Recorder overlay UI. Inspired by [BarRaider's ShadowPlay controls](https://marketplace.elgato.com/product/shadowplay-a98025e9-397e-466a-a2e1-39c22986afe7). Independent code and SVG artwork released under GPL-3.0-or-later.

## Installation

Install GPU Screen Recorder UI with `gsr-ui-cli` (tested against UI 2.0.0), system Python 3 and websocket-client. Use the native Linux packages. The optional microphone actions require PulseAudio or PipeWire's PulseAudio compatibility layer and `pactl`.

[Download the standalone ZIP](https://github.com/BarsOfProgress/Gridlock/releases/download/gsr-v0.1.0/Gridlock-GPU-Screen-Recorder.zip) and import it in Gridlock's Plugins window. Open **GPU Screen Recorder** in the action library and drag an action to a key. Select the key to change its behaviour. The plugin uses the running UI's own audio, output and stream settings. It does not read your stream key or change recorder configuration.

| Key | Options and feedback |
| --- | --- |
| Recorder Overlay | Show or hide the UI. Launches the UI if it isn't running. |
| Record | Toggle, start only, stop only, window or region. Red while recording. |
| Pause / Resume | Regular recording only. The CLI does not report pause state. |
| Instant Replay | Toggle, start only or stop only. Green while buffering. |
| Save Replay | Save the buffer, last minute or last ten minutes. Requires active replay. |
| Screenshot | Configured screen, window or region. Wayland may prompt for a selection. |
| Stream | Toggle, start only or stop only. Pressing start broadcasts to the configured destination. |
| Recorder Mic | Toggle mute for a chosen input across its active recorder capture streams. Red means muted. |
| Push to Talk | Hold to unmute the selected muted recorder input. Release to mute again. |
| Open Capture Folder | Open the configured recording, replay or screenshot folder. |
| Reload Settings | Ask the running UI to reload its saved configuration. |

Record, replay and stream states follow `gsr-ui-cli recording-status`, including changes made outside Gridlock. The check mark confirms command submission. For saved files check the recorder's notification or output folder.

## Recorder microphone

During capture, select the desired input in the key inspector. This only works when the recorder exposes separate input streams identified as `gpu-screen-recorder` through PulseAudio. Monitor sources and other applications are excluded. If the list is empty, the plugin leaves your microphone alone.

Mute the recorder input before holding Push to Talk. Check mute whenever you start a new session or reconnect a device. This control is not a privacy switch. A crash or audio service failure can prevent re-muting.

## Development

Run `python3 artwork.py` to regenerate action images and the manifest. Use `python3 -B test_gsr.py` for simulated controls and `uv run --with playwright python inspector_test.py` for the settings panels with Chromium installed. From the Gridlock repository run `python3 package.py` in this directory to produce the optional installer under target.
