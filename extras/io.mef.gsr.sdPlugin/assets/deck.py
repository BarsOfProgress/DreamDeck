#!/usr/bin/python3
"""Gridlock controls for the GPU Screen Recorder UI on Linux."""

import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

import websocket

CLI = "gsr-ui-cli"
MODES = {"record", "replay", "stream"}
MIC = {"mic", "talk"}
COMMANDS = {
    "record": {
        "toggle": "toggle-record",
        "start": "start-record",
        "stop": "stop-record",
        "window": "toggle-record-window",
        "region": "toggle-record-region",
    },
    "pause": {"toggle": "toggle-pause"},
    "stream": {
        "toggle": "toggle-stream",
        "start": "start-stream",
        "stop": "stop-stream",
    },
    "replay": {
        "toggle": "toggle-replay",
        "start": "start-replay",
        "stop": "stop-replay",
    },
    "save": {
        "toggle": "replay-save",
        "minute": "replay-save-1-min",
        "ten": "replay-save-10-min",
    },
    "shot": {
        "toggle": "take-screenshot",
        "window": "take-screenshot-window",
        "region": "take-screenshot-region",
    },
    "overlay": {"toggle": "toggle-show"},
    "reload": {"toggle": "reload-config"},
}


def run(*args):
    return subprocess.run(
        args, timeout=2, check=True, capture_output=True, text=True
    ).stdout.strip()


def modes():
    try:
        value = run(CLI, "recording-status")
    except (OSError, subprocess.SubprocessError):
        return None
    if value == "idle":
        return set()
    flags = set(value.split())
    return flags if flags and flags <= MODES else None


def inputs():
    """Map individual Pulse capture streams to sources. Exclude output monitors."""
    sources = {
        str(s["index"]): s
        for s in json.loads(run("pactl", "-f", "json", "list", "sources"))
        if not s["name"].endswith(".monitor")
        and s["properties"].get("media.class", "Audio/Source") == "Audio/Source"
    }
    streams = {}
    for item in json.loads(run("pactl", "-f", "json", "list", "source-outputs")):
        props = item["properties"]
        if props.get("application.process.binary") != "gpu-screen-recorder":
            continue
        source = sources.get(str(item["source"]))
        if source is None:
            continue
        identity = (str(item["index"]), str(item["client"]), source["name"])
        streams[identity] = (source["description"], item["mute"])
    return streams


def mute(identity, muted):
    run("pactl", "set-source-output-mute", identity[0], "1" if muted else "0")


def open_folder(choice):
    if choice not in ("record", "replay", "screenshot"):
        raise ValueError()
    config = (
        Path(os.getenv("XDG_CONFIG_HOME") or Path.home() / ".config")
        / "gpu-screen-recorder/config_ui"
    )
    folder = Path(json.loads(config.read_text())[choice]["save_directory"])
    if not folder.is_absolute() or not folder.is_dir():
        raise ValueError()
    subprocess.Popen(
        ["xdg-open", str(folder)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )


class Controller:
    def __init__(self, ws):
        self.ws = ws
        self.keys = {}
        self.faces = {}
        self.active = None
        self.streams = {}
        self.held = {}
        self.next_poll = 0
        self.errors = {}

    def send(self, ctx, event, **payload):
        self.ws.send(json.dumps(dict(context=ctx, event=event, payload=payload)))

    def selected(self, settings):
        name = settings.get("source")
        return [i for i in self.streams if name and i[2] == name]

    def refresh(self):
        self.active = modes()
        self.streams = {}
        if any(kind in MIC for kind, _ in self.keys.values()):
            try:
                self.streams = inputs()
            except (OSError, subprocess.SubprocessError, ValueError, KeyError):
                pass
        for ctx, (kind, settings) in self.keys.items():
            if kind in MODES or kind == "save":
                on = ("replay" if kind == "save" else kind) in (self.active or set())
            elif kind in MIC:
                affected = self.selected(settings)
                on = (
                    bool(affected) and all(self.streams[i][1] for i in affected)
                    if kind == "mic"
                    else ctx in self.held
                )
            else:
                continue
            if self.faces.get(ctx) != on:
                self.send(ctx, "setState", state=int(on))
                self.faces[ctx] = on
        self.next_poll = time.monotonic() + 1.5

    def release(self, ctx):
        if ctx not in self.held:
            return
        current = inputs()
        for identity in list(self.held[ctx]):
            if identity in current:
                mute(identity, True)
            self.held[ctx].remove(identity)
        del self.held[ctx]

    def audio(self, ctx, kind, settings):
        if ctx in self.held:
            return
        self.streams = inputs()
        selected = self.selected(settings)
        if not selected:
            raise ValueError("Choose a recorder input while capture is active.")
        if any(set(selected).intersection(other) for other in self.held.values()):
            raise ValueError("Release Push to Talk first.")
        muted = all(self.streams[i][1] for i in selected)
        if kind == "talk":
            if not muted:
                raise ValueError("Mute this recorder input before using Push to Talk.")
            self.held[ctx] = []
            try:
                for identity in selected:
                    self.held[ctx].append(identity)
                    mute(identity, False)
            except Exception:
                self.release(ctx)
                raise
        else:
            for identity in selected:
                mute(identity, not muted)

    def press(self, ctx, kind, settings):
        if kind == "folder":
            open_folder(settings.get("mode", "record"))
            return
        if kind in MIC:
            self.audio(ctx, kind, settings)
            return
        mode = settings.get("mode", "toggle")
        command = COMMANDS[kind][mode]
        active = modes()
        if active is None:
            if kind == "overlay":
                subprocess.Popen(
                    ["gsr-ui", "launch-show"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                return
            raise ValueError("Open GPU Screen Recorder UI first.")
        if kind == "pause" and "record" not in active:
            raise ValueError("Start a regular recording first.")
        if kind == "save" and "replay" not in active:
            raise ValueError("Enable Instant Replay first.")
        run(CLI, command)

    def event(self, msg):
        event = msg.get("event")
        ctx = msg.get("context")
        if not ctx:
            return
        payload = msg.get("payload") or {}
        kind, opts = self.keys.get(ctx, (msg.get("action", "").split(".")[-1], {}))
        settings = payload.get("settings", opts) or {}
        try:
            if event in ("willAppear", "didReceiveSettings"):
                if settings != opts:
                    self.release(ctx)
                self.keys[ctx] = (kind, settings)
                self.errors.pop(ctx, None)
                self.next_poll = 0
            elif event in ("willDisappear", "keyUp"):
                self.release(ctx)
                if event == "willDisappear":
                    self.keys.pop(ctx, None)
                    self.faces.pop(ctx, None)
                    self.errors.pop(ctx, None)
                self.next_poll = 0
            elif event == "sendToPlugin":
                if self.next_poll <= time.monotonic():
                    self.refresh()
                status = (
                    "UI unavailable"
                    if self.active is None
                    else " · ".join(sorted(self.active)) or "Idle"
                )
                sources = (
                    {i[2]: label for i, (label, _) in self.streams.items()}
                    if kind in MIC
                    else {}
                )
                self.send(
                    ctx,
                    "sendToPropertyInspector",
                    status=status,
                    sources=sources,
                    error=self.errors.get(ctx, ""),
                )
            elif event == "keyDown":
                self.errors.pop(ctx, None)
                self.press(ctx, kind, settings)
                if kind != "talk":
                    self.send(ctx, "showOk")
                self.next_poll = time.monotonic() + 0.2
        except (KeyError, ValueError, OSError, subprocess.SubprocessError) as error:
            self.errors[ctx] = (
                str(error)
                if type(error) is ValueError
                else "Command failed. Check the recorder and selected option."
            )
            self.send(ctx, "showAlert")
            self.next_poll = 0

    def close(self):
        for ctx in list(self.held):
            try:
                self.release(ctx)
            except (OSError, subprocess.SubprocessError, ValueError, KeyError):
                print(
                    "Could not restore the recorder input mute. Check GSR.",
                    file=sys.stderr,
                )


def main():
    args = dict(zip(sys.argv[1::2], sys.argv[2::2]))
    ws = websocket.create_connection("ws://127.0.0.1:" + args["-port"], timeout=10)
    ws.send(json.dumps(dict(event=args["-registerEvent"], uuid=args["-pluginUUID"])))
    controller = Controller(ws)

    def finish(*_):
        raise SystemExit()

    signal.signal(signal.SIGTERM, finish)
    ws.settimeout(0.3)
    try:
        while True:
            if controller.keys and time.monotonic() >= controller.next_poll:
                controller.refresh()
            try:
                raw = ws.recv()
            except websocket.WebSocketTimeoutException:
                continue
            if not raw:
                break
            controller.event(json.loads(raw))
    finally:
        controller.close()
        ws.close()


if __name__ == "__main__":
    main()
