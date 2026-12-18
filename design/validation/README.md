# Desktop validation

On Linux, build with Deno and the Tauri prerequisites. From the repository root run

```sh
deno install
deno task check
deno task build
(cd src-tauri && CARGO_TARGET_DIR=target cargo build --release --features custom-protocol --locked)
design/validation/preview.sh 30
```

The preview uses Python 3, Deno, a private D-Bus session and disposable XDG configuration, data and cache directories. Hardware discovery is disabled. The optional number adds dummy actions for scroll tests. Quit OpenDeck to discard the temporary configuration. Use the normal release build for real devices.

## Checks performed

* [Workspace pass](workspace.png) at 840 × 700. The initial grid was about four pixels low with thin borders. After adjusting header spacing and border sizing, the first key starts at (58,117) and the pitch is 94 px. The reference starts near (58,118). The horizontal rule sits at y420 versus y418. The library in this capture predates the compact styling.
* [Library pass](inspector.png) at 840 × 700. Rows now use 40 px, category headers 50 px. Dragged starter actions to keys, moved Run Command, opened its HTML inspector and selected Device Brightness. Checked that the assigned artwork persisted after restarting with the same test configuration.
* Switched between the 5 × 3 deck, XL at 800 × 600, Neo with infobar, Plus with encoders and Mini. Confirmed selection clears after changing devices. Opened Multi Action, returned with Escape, filtered for Switch Profile, collapsed and expanded categories, and scrolled a 30-action fixture while the search field and footer stayed fixed.
* [KWin Wayland](wayland.png) with a nested output requested at 1.25 scale. The compositor supplies the frame. Font metrics and resampling vary by host. The example uses OpenDeck's starter actions and default profile.
* Svelte checks passed. Cargo release tests reported zero tests. The interaction checks above used virtual controllers and the packaged starter plugin. Physical HID, external plugin suites and other compositors remain unverified.
