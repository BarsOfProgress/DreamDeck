"""Run with uv run --with websockets python smoke.py [binary]. No real accounts."""

import asyncio, json, os, struct, sys, tempfile
from pathlib import Path
from websockets.asyncio.server import serve

calls = []
voice = dict(
    mute=False,
    deaf=False,
    mode={"type": "VOICE_ACTIVITY"},
    output={"volume": 90},
    input={"volume": 80},
)
channel = dict(
    id="9",
    name="Lobby",
    voice_states=[dict(user=dict(id="7", username="Test"), volume=98, mute=False)],
)


async def discord(reader, writer):
    async def reply(op, data):
        body = json.dumps(data).encode()
        writer.write(struct.pack("<II", op, len(body)) + body)
        await writer.drain()

    try:
        while True:
            op, length = struct.unpack("<II", await reader.readexactly(8))
            msg = json.loads(await reader.readexactly(length))
            if op == 0:
                assert msg == {"client_id": "123", "v": 1}
                await reply(1, dict(evt="READY"))
                continue
            if op == 4:
                assert msg == {"test": 1}
                continue
            cmd, args = msg["cmd"], msg["args"]
            calls.append((cmd, args))
            if msg.get("evt") == "NOTIFICATION_CREATE":
                await reply(
                    1,
                    dict(
                        evt="NOTIFICATION_CREATE",
                        data=dict(channel_id="42", message=dict(guild_id="1")),
                    ),
                )
            if cmd == "AUTHENTICATE":
                assert args["access_token"] == "dummy"
                await reply(3, dict(test=1))
            if cmd == "SET_VOICE_SETTINGS":
                voice.update(args)
            data = {
                "GET_VOICE_SETTINGS": voice,
                "GET_SELECTED_VOICE_CHANNEL": channel,
                "GET_CHANNEL": channel,
                "GET_GUILDS": {"guilds": [{"id": "1", "name": "Test"}]},
            }.get(cmd, {})
            if cmd == "TOGGLE_VIDEO":
                await reply(1, dict(evt="VIDEO_STATE_UPDATE", data=dict(active=True)))
            if cmd == "SELECT_TEXT_CHANNEL" and args["channel_id"] == "999":
                await reply(
                    1, dict(nonce=msg["nonce"], evt="ERROR", data=dict(code=4000))
                )
            else:
                await reply(1, dict(nonce=msg["nonce"], cmd=cmd, data=data))
    except asyncio.IncompleteReadError:
        writer.close()


async def exercise(ws):
    assert json.loads(await ws.recv()) == dict(
        event="registerPlugin", uuid="io.mef.discord.sdPlugin"
    )

    async def event(kind, evt="keyDown", **params):
        await ws.send(
            json.dumps(
                dict(
                    context=kind,
                    action="io.mef.discord." + kind,
                    event=evt,
                    payload=dict(settings=params, ticks=-2),
                )
            )
        )

    async def expect(evt, context):
        while True:
            msg = json.loads(await asyncio.wait_for(ws.recv(), 3))
            if msg["event"] == evt and msg["context"] == context:
                return msg["payload"]
            assert msg["event"] != "showAlert", msg

    await event("mute", "willAppear")
    assert (await expect("setState", "mute"))["state"] == 0
    await event("mute")
    assert (await expect("setState", "mute"))["state"] == 1
    await event("talk")
    await event("talk", "keyUp")
    await event("quiet")
    await event("quiet", "keyUp")
    await event("talk")
    await event("talk", "willDisappear")
    await event("deaf")
    await event("mode")
    await event("talk")
    await event("talk", "keyUp")
    await event("volume", "dialRotate", amount=4)
    await event("user", "dialDown", user="7")
    await event("user", "dialRotate", user="7", amount=3)
    await event("voice", channel="9")
    await event("text", channel="8")
    await event("sound", sound="4", server="1")
    await event("device", side="input", device="default")
    await event("share")
    await event("video")
    assert (await expect("setState", "video"))["state"] == 1
    await event("server", server="1")
    await event("notifications")
    await event("device", side="both", device="phones", mic="default")
    await event("user", user="7", operation="unmute")
    await event("alerts", "willAppear")
    assert (await expect("setTitle", "alerts"))["title"] == "1"
    await event("stats", "willAppear", server="1")
    assert (await expect("setTitle", "stats"))["title"] == "1"
    await event("alerts")
    await event("alerts", "keyUp")
    await event("stats", server="1")
    await asyncio.sleep(0.7)
    await event("stats", "keyUp", server="1")
    assert (await expect("setTitle", "stats"))["title"] == "0"
    assert [a for cmd, a in calls if cmd == "PUSH_TO_TALK"] == [
        dict(active=True),
        dict(active=False),
    ]
    assert ("SELECT_TEXT_CHANNEL", {"channel_id": "42"}) in calls
    assert (
        "SET_VOICE_SETTINGS",
        {"input": {"device_id": "default"}, "output": {"device_id": "phones"}},
    ) in calls
    assert ("SET_USER_VOICE_SETTINGS", {"user_id": "7", "mute": False}) in calls
    await event("text", channel="999")
    await expect("showAlert", "text")
    await ws.send(
        json.dumps(
            dict(event="sendToPlugin", context="voice", payload={"list": "server"})
        )
    )
    assert (await expect("sendToPropertyInspector", "voice"))["items"] == [
        ["1", "Test"]
    ]
    assert [
        a["mute"] for cmd, a in calls if cmd == "SET_VOICE_SETTINGS" and "mute" in a
    ] == [True, False, True, True, False, False, True]
    for cmd, args in [
        ("SET_VOICE_SETTINGS", dict(deaf=True)),
        ("SET_VOICE_SETTINGS", dict(output=dict(volume=82))),
        ("SET_VOICE_SETTINGS", dict(mode=dict(type="PUSH_TO_TALK"))),
        ("SET_VOICE_SETTINGS", dict(input=dict(device_id="default"))),
        ("SET_USER_VOICE_SETTINGS", dict(user_id="7", mute=True)),
        ("SET_USER_VOICE_SETTINGS", dict(user_id="7", volume=92)),
        ("SELECT_VOICE_CHANNEL", dict(channel_id=None)),
        ("SELECT_TEXT_CHANNEL", dict(channel_id="8")),
        ("TOGGLE_SCREENSHARE", {}),
        ("PLAY_SOUNDBOARD_SOUND", dict(sound_id="4", guild_id="1")),
    ]:
        assert calls.count((cmd, args)) == 1, (cmd, args, calls)


async def main(folder):
    done = asyncio.get_running_loop().create_future()

    async def handler(ws):
        try:
            await exercise(ws)
            done.set_result(True)
        except Exception as error:
            done.set_exception(error)

    for name, script in {
        "secret-tool": """echo '{"alerts":true,"client_id":"123","access_token":"dummy","expires":9999999999}'""",
        "xdg-open": 'echo "$1" > "$HOME/link"',
    }.items():
        exe = folder / name
        exe.write_text("#!/bin/sh\n" + script + "\n")
        exe.chmod(0o755)
    ipc = folder / "discord-ipc-0"
    async with (
        await asyncio.start_unix_server(discord, ipc),
        serve(handler, "127.0.0.1", 0) as server,
    ):
        port = server.sockets[0].getsockname()[1]
        env = dict(
            os.environ,
            HOME=str(folder),
            PATH=str(folder) + ":" + os.environ["PATH"],
            XDG_CONFIG_HOME=str(folder),
            XDG_RUNTIME_DIR=str(folder),
            DBUS_SESSION_BUS_ADDRESS="unix:path=/nonexistent",
            GRIDLOCK_DISCORD_SOCKET=str(ipc),
            GRIDLOCK_DISCORD_EXE=sys.executable,
        )
        proc = await asyncio.create_subprocess_exec(
            sys.argv[1] if len(sys.argv) > 1 else "target/release/gridlock-discord",
            "-port",
            str(port),
            "-pluginUUID",
            "io.mef.discord.sdPlugin",
            "-registerEvent",
            "registerPlugin",
            env=env,
        )
        try:
            await asyncio.wait_for(done, 10)
            assert await asyncio.wait_for(proc.wait(), 3) == 0
            assert (folder / "link").read_text().strip() == "discord://-/channels/1"
            assert "ShowPopups=false" in (folder / "plasmanotifyrc").read_text()
        finally:
            if proc.returncode is None:
                proc.kill()
                await proc.wait()
    print("PASS: Gridlock WebSocket, Discord IPC, 17 actions, errors and picker")


with tempfile.TemporaryDirectory() as temp:
    asyncio.run(main(Path(temp)))
