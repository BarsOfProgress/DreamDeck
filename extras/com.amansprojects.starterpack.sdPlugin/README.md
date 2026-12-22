# Gridlock Starter Pack

Optional actions from Aman Khanna's OpenDeck Starter Pack, adapted for Gridlock and distributed under GPL-3.0-or-later.

[Download the x86-64 Linux ZIP](https://github.com/BarsOfProgress/Gridlock/releases/download/starter-v2.14.3/Gridlock-Starter-Pack.zip) and select **Plugins → Install from file**. The actions appear under **Gridlock**. Existing installations can keep their installed copy.

- Run Command
- Open URL
- Simulate Input
- Switch Profile
- Device Brightness

Review commands before importing profiles. Export a backup before uninstalling a plugin used by your keys.

## Build

From this directory in a Gridlock checkout, run `python3 package.py` with Rust, Cargo and the Linux build dependencies installed. The installer and corresponding source archive are written to `target/distribution/`.
