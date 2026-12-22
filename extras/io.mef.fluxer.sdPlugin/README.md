# Gridlock Fluxer

Ten Linux keypad actions for Fluxer Desktop. This independent GPL-3.0-or-later plugin uses the [Marketplace listing](https://marketplace.elgato.com/product/fluxer-9152dccc-f2f4-45ad-a503-7c9c0ebc3f43) and [Ferdinand99's documentation](https://github.com/Ferdinand99/streamdeck-fluxer) as functional references. Key artwork adapts Gridlock Discord's SVGs.

## Set up

Fluxer is optional. [Download the ZIP](https://github.com/BarsOfProgress/Gridlock/releases/download/fluxer-v0.1.0/Gridlock-Fluxer.zip) and import it in Gridlock via Plugins or copy the contents of `assets/` into `~/.config/opendeck/plugins/io.mef.fluxer.sdPlugin/` while Gridlock is closed. Keep `deck.py` executable.

Use system Python 3 with websocket-client, requests, evdev, PyGObject, GTK 3, libsecret's secret-tool and a desktop keyring. Keyboard actions require permission to use Linux uinput. On Arch Linux the packages include `python-websocket-client python-requests python-evdev python-gobject gtk3 libsecret`.

1. Expand **Gridlock Fluxer** and drag an action onto a key.
2. For voice shortcuts, open **Fluxer → User Settings → Keybinds**. Match the shortcut shown in Gridlock and turn on **Global**. Create the last three bindings yourself. Keep Fluxer Desktop running. Shortcuts are system-wide and may also affect another app using the same binding.
3. For live indicators, presence, channels and messages, select the key and click **Sign in**. Use the native dialog with your Fluxer account or personal user token. Only enter credentials for a trusted HTTPS instance. The session token and service addresses go into your Linux keyring. Your password is never saved. If the server requires a browser challenge, the plugin cannot complete it. Use token sign-in instead.
4. To disconnect, quit Gridlock and remove **Gridlock · Fluxer** from the desktop keyring. Revoke the session in Fluxer if appropriate. See [Fluxer's account automation guidance](https://fluxer.com/help/automate-my-account).

## Actions

| Key | Default shortcut or behaviour |
| --- | --- |
| Toggle Mute | Ctrl+Shift+M |
| Toggle Deafen | Ctrl+Shift+D |
| Push to Talk | Ctrl+Shift+T, held until release |
| Toggle Camera | Ctrl+Shift+K |
| Disconnect | Ctrl+Shift+E |
| Live | Shows screen sharing. Control sharing in Fluxer. |
| Status | Sets Online, Idle, Do not disturb or Invisible |
| Quick Message | Sends the saved text immediately to the selected channel or DM. Text and destination are saved in the profile. |
| Voice Channel | Shows the first participant and additional count. Opens the channel in a browser. |
| Mentions | Shows unread mentions and DMs. Opens Fluxer in a browser. |

Shortcut overrides support Ctrl, Shift, Alt and Meta plus one letter, digit, F1–F24 or Space. The defaults use Linux key positions. Try function keys if another program intercepts a shortcut.

## Tests

Run `python3 -B test_fluxer.py` and `uv run --with playwright python inspector_test.py` in this directory. Browser tests use Chromium. Both suites use simulated events and do not send messages or change voice settings.

Build the installable ZIP with `python3 package.py` from this directory in a Gridlock checkout with Deno installed.
