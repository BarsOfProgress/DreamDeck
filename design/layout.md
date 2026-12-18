# OpenDeck desktop layout

Measurements from the supplied reference.png (local design input, excluded from distribution) assume 2× scale. The window spans x112–1792 and y76–1528. Leave the top 26 logical pixels to the compositor. The client is approximately 840 × 700.

* A 570 px charcoal workspace meets a 270 px library at a 1 px dark rule. The inspector starts 418 px down and fills the remaining 40%. Its empty prompt sits at the centre in muted bold 13 px type.
* Device and profile start 58 px from the left and 36 px down, with 17 px bold and 14 px regular labels on 25 px centres. Align a 20 px gear with the device.
* The 5 × 3 grid centres at (285,251). Key centres are 94 px apart in both directions. Empty keys measure 78 px with 3 px rims and 15 px corners. Artwork keys measure 74 px. Scale pitch uniformly with available space, preserving controller shapes and canvas resolution.
* Search sits in a 50 px band with 16 px horizontal insets. Category rows are 50 px tall, actions 40 px. Icons centre at x46 relative to the library, labels start at x66. Anchor plugin management in a 40 px footer. Only the list scrolls.
* Use #2c2c2c for the workspace, #222 for keys and list, #282828 for headers, #393939 for search, #484848 for rims and #202020 for rules. Text uses #e5e5e5 and #a0a0a0.

## Host choice

GTK4 with gtk-rs could provide native controls and WebKitGTK inspectors. It would require replacing Tauri window integration and porting the existing event bindings and canvas renderer. Iced offers custom Rust drawing but requires separate webview positioning, focus and drag integration. Retain the Rust Tauri host with system window decorations and WebKitGTK on Linux. Keep Svelte for presentation, including the existing inspector frames, keyboard navigation and drag payloads. This is a hybrid desktop UI. Use logical units and retain the compositor scale. Keep GPL licensing and existing Phosphor and plugin assets. Never ship the screenshot as UI.
