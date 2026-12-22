#!/usr/bin/python3
import json
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import account
import flux
import websocket
from shortcuts import DEFAULTS, Keyboard


class Deck:
    def __init__(self, ws):
        self.ws = ws
        self.state = flux.State()
        self.keys = {}
        self.faces = {}
        self.keyboard = Keyboard()
        self.status = "Checking keyring…"
        self.session = None
        self.dialog = None
        self.retry = threading.Event()
        self.lock = threading.RLock()
        self.pool = ThreadPoolExecutor(2)
        self.busy = set()

    def send(self, event, ctx, **data):
        self.ws.send(json.dumps({"event": event, "context": ctx, "payload": data}))

    def paint(self, ctx):
        kind, options = self.keys[ctx]
        on, title = self.state.face(kind, options)
        if kind == "talk":
            on = ctx in self.keyboard.held
        if not self.state.user and kind in ("mentions", "channel"):
            title = "Offline"
        if self.faces.get(ctx) == (on, title):
            return
        self.faces[ctx] = (on, title)
        if kind != "message":
            self.send("setState", ctx, state=int(on))
        if kind in ("channel", "mentions", "status"):
            self.send("setTitle", ctx, title=title, target=0)

    def changed(self, event, data):
        with self.lock:
            self.state.apply(event, data)
            if event == "READY":
                self.status = "Connected to Fluxer"
            for ctx in self.keys:
                self.paint(ctx)

    def network(self):
        delay = 2
        while True:
            try:
                session = account.keyring("lookup")
                if not session:
                    self.status = "Sign in for live state and messages"
                    self.retry.wait()
                else:
                    self.session = session
                    self.status = "Connecting to Fluxer…"
                    flux.listen(session, self.changed)
            except Exception as exc:
                print("Fluxer connection:", type(exc).__name__, file=sys.stderr)
                with self.lock:
                    if self.state.user:
                        delay = 2
                    self.state = flux.State()
                    self.session = None
                    self.status = "Disconnected · retrying"
                    for ctx in self.keys:
                        self.paint(ctx)
                self.retry.wait(delay)
                delay = min(60, delay * 2)
            self.retry.clear()

    def inspector(self, ctx, kind, options):
        if (
            options.get("login")
            and not self.state.user
            and (not self.dialog or self.dialog.poll() is not None)
        ):
            self.dialog = subprocess.Popen(
                [sys.executable, str(Path(__file__).with_name("account.py"))]
            )

            def wait(process):
                process.wait()
                self.retry.set()

            threading.Thread(target=wait, args=(self.dialog,), daemon=True).start()
        channels = []
        if kind in ("message", "channel"):
            channels = [
                c
                for c in self.state.channels.values()
                if c["voice"] == (kind == "channel")
            ]
        self.send(
            "sendToPropertyInspector",
            ctx,
            status=self.status,
            connected=bool(self.state.user),
            shortcut=DEFAULTS.get(kind),
            channels=channels,
        )

    def perform(self, ctx, kind, settings, session, channel):
        try:
            cid = settings.get("channel", "")
            if kind == "message":
                text = settings.get("text", "").strip()
                if not cid.isdecimal() or not text:
                    raise ValueError()
                flux.request(
                    session["api"],
                    f"/v1/channels/{cid}/messages",
                    session["token"],
                    "POST",
                    {"content": text, "nonce": str(time.time_ns() // 1000000)},
                )
            elif kind == "status":
                status = settings.get("status", "online")
                if status not in ("online", "idle", "dnd", "invisible"):
                    raise ValueError()
                flux.request(
                    session["api"],
                    "/v1/users/@me/settings",
                    session["token"],
                    "PATCH",
                    {"status": status},
                )
                self.changed("USER_SETTINGS_UPDATE", {"status": status})
            elif kind in ("channel", "mentions"):
                path = "/channels/@me"
                if kind == "channel":
                    if not channel or not channel["voice"]:
                        raise ValueError()
                    path = f"/channels/{channel['guild']}/{cid}"
                subprocess.run(
                    ["xdg-open", flux.endpoint(session["web"]) + path],
                    check=True,
                    timeout=10,
                )
            self.send("showOk", ctx)
        except Exception:
            self.send("showAlert", ctx)
        finally:
            with self.lock:
                self.busy.discard(ctx)

    def event(self, d):
        ctx = d.get("context")
        event = d["event"]
        payload = d.get("payload") or {}
        with self.lock:
            kind, options = self.keys.get(ctx, (d.get("action", "").split(".")[-1], {}))
            settings = payload.get("settings", options) or {}
            if event in ("willAppear", "didReceiveSettings"):
                self.keys[ctx] = kind, settings
                self.paint(ctx)
            elif event in ("willDisappear", "keyUp"):
                self.keyboard.release(ctx)
                if event == "willDisappear":
                    self.keys.pop(ctx, None)
                    self.faces.pop(ctx, None)
                elif ctx in self.keys:
                    self.paint(ctx)
            elif event == "sendToPlugin":
                self.inspector(ctx, kind, payload)
            elif event == "keyDown" and kind != "live":
                if kind in DEFAULTS:
                    self.keyboard.press(ctx, kind, settings.get("shortcut"))
                    if ctx in self.keys:
                        self.paint(ctx)
                elif not self.state.user or ctx in self.busy:
                    self.send("showAlert", ctx)
                else:
                    self.busy.add(ctx)
                    self.pool.submit(
                        self.perform,
                        ctx,
                        kind,
                        settings,
                        self.session,
                        self.state.channels.get(settings.get("channel")),
                    )


def main():
    args = dict(zip(sys.argv[1::2], sys.argv[2::2]))
    ws = websocket.create_connection("ws://127.0.0.1:" + args["-port"], timeout=10)
    ws.settimeout(None)
    ws.send(json.dumps({"event": args["-registerEvent"], "uuid": args["-pluginUUID"]}))
    deck = Deck(ws)
    threading.Thread(target=deck.network, daemon=True).start()
    try:
        while raw := ws.recv():
            event = json.loads(raw)
            try:
                deck.event(event)
            except Exception as exc:
                print("Fluxer action:", type(exc).__name__, file=sys.stderr)
                if event.get("context"):
                    deck.send("showAlert", event["context"])
    finally:
        deck.keyboard.close()
        ws.close()


if __name__ == "__main__":
    main()
