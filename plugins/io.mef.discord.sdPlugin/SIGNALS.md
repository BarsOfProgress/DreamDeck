# Discord tile signal map

Inspected the [OpenDeck archive mirror](https://plugins.amankhanna.me/rezipped/com.elgato.discord.zip) on 21 December 2026. The archive catalogue lists 2.0.0, the embedded com.elgato.discord manifest reports 2.0.3. This is a repack, with no independent vendor signature verification. Results apply to these bytes only.

* REA archive SHA-256 `7c50be23b83885ffb9a82986facf9bc9d7129fe5d464208d102c5abc69cc8f78`
* REA Windows x64 Discord.exe SHA-256 `95e74d44d46403e47d621cc966c5574522426fe45191a778e0c160865cdb26a5`
* REA inspector tree evidence `ev_9935ef08f97947a2c19123d178cf4d7252d310adb3dc8342b22e6db87a078385`. Reviewed manifest, English labels and inspector choices. REA's native provider required Ghidra 12.1.x, so native references were examined with standalone Ghidra 12.2 and objdump.

## Static evidence

The executable maps command names to numbers near 0x14007de10. Request builders pass those numbers to 0x1400735e0. Addresses below are virtual addresses in this PE. Rows pair manifest functions with the corresponding request builders. These are static associations, not a runtime capture of individual key presses. Data below describes interoperability fields only. No vendor binary, inspector code or artwork is distributed.

| Archived action | RPC signal or local behavior | Evidence and Gridlock behavior |
| --- | --- | --- |
| Soundboard | PLAY_SOUNDBOARD_SOUND with sound_id and optional guild_id | 0x14001e400, command 20. One request per press. |
| Mute | SET_VOICE_SETTINGS with mute | 0x14001e090, command 14. Gridlock reads state before toggling. |
| Deafen | SET_VOICE_SETTINGS with deaf | 0x14001cfd9 and 0x14001d0b2, command 14. |
| Voice Channel | SELECT_VOICE_CHANNEL with channel_id | 0x14001ef90, command 10. Gridlock sends null to disconnect. |
| Text Channel | SELECT_TEXT_CHANNEL with channel_id | 0x14001edc0, command 12. |
| Push to Talk | PUSH_TO_TALK with active, or mute control | 0x1400573ff calls 0x14001f8c0, command 23. Same region calls mute builder. Gridlock chooses by input mode, sends active true on down and false on up in PTT mode. No automatic fallback on rejection. |
| Push to Mute | SET_VOICE_SETTINGS with mute | Inferred from shared mute builder and action semantics. Gridlock sends true on down and false on explicit release. Exact vendor branch unverified. |
| Set Audio Device | SET_VOICE_SETTINGS with input.device_id or output.device_id | 0x14001f1f0 and 0x14001f4a0. Gridlock combines both fields in one request for Both. |
| Server Stats | Widget request and local display, recent message or clear | Widget URL builder 0x14001eb40 and serverStatsPI options. Gridlock optionally fetches public widget presence_count and counts guild-tagged alerts only. |
| Voice Input Mode Toggle | SET_VOICE_SETTINGS with mode.type | 0x14001f750, PUSH_TO_TALK or VOICE_ACTIVITY. |
| Notifications | NOTIFICATION_CREATE, open or clear | Event mapping 0x14007eef0, scope 0x140077654, notificationsPI options. Gridlock subscribes with consent, opens latest channel via SELECT_TEXT_CHANNEL or clears the local count. Exact vendor navigation path unverified. |
| User Volume Control key and dial | SET_USER_VOICE_SETTINGS with user_id and volume or mute | 0x14001f9b0 and 0x14001fb90, command 9. Gridlock shares one definition across controllers. |
| Volume Control key and dial | SET_VOICE_SETTINGS with input.volume or output.volume | 0x14001f330 and 0x14001f5e0, command 14. Gridlock shares one definition across controllers. |

15 manifest entries map to 13 Gridlock definitions because two key/dial pairs share handlers. Four more Gridlock tiles give 17 total. Camera and Screen Share command names appear in the command table (21 and 22) but lack standalone entries in this archived manifest. Server navigation and Plasma popup control are independent conveniences.

## Limits

The app was never launched. Static command support does not establish that Discord accepts the command for a third-party application. The [published RPC interface](https://docs.discord.com/developers/topics/rpc) documents notification events and voice settings. Dedicated PTT, media and soundboard remain client-dependent. The tests use fabricated replies and validate the Gridlock side only. No official credentials were used.

Alert counts are per connection. Only channel and optional guild IDs and counters are retained. Direct messages and events without a guild ID contribute only to the global count. There is no unread history, precise message jump, recent user tracking, automatic call-member cycling, vendor animation or avatar rendering. Local clear does not mark messages read in Discord. Gridlock's 600 ms hold threshold and two-minute widget refresh are independent choices.
