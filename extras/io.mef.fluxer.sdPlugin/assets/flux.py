"""Fluxer API and gateway state. Never persist account data in key settings."""

import json
from urllib.parse import urlsplit

import requests
import websocket

UA = "Gridlock Fluxer/0.1 (https://github.com/BarsOfProgress/Gridlock)"
DEFAULT = "https://fluxer.com"


def endpoint(url, scheme="https"):
    parsed = urlsplit(url)
    if (
        parsed.scheme != scheme
        or not parsed.hostname
        or parsed.username
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("Expected a secure server URL")
    return url.rstrip("/")


def request(base, path, token=None, method="GET", data=None):
    headers = {"User-Agent": UA}
    if token:
        headers["Authorization"] = token
    response = requests.request(
        method,
        endpoint(base) + path,
        headers=headers,
        json=data,
        timeout=12,
        allow_redirects=False,
    )
    if not 200 <= response.status_code < 300:
        raise requests.HTTPError(response=response)
    return response.json() if response.content else {}


def discover(server):
    endpoints = request(server, "/.well-known/fluxer")["endpoints"]
    return {
        "api": endpoint(endpoints["api_client"]),
        "web": endpoint(endpoints.get("webapp") or server),
        "gateway": endpoint(endpoints["gateway"], "wss"),
    }


class State:
    def __init__(self):
        self.user = None
        self.voice = {}
        self.channels = {}
        self.guilds = {}
        self.unread = {}
        self.status = "online"

    def channel(self, channel, guild=None):
        cid = str(channel["id"])
        kind = channel.get("type")
        if kind not in (0, 1, 2, 3, 5, 13):
            return
        names = ", ".join(
            u.get("global_name") or u.get("username", "")
            for u in channel.get("recipients", [])
        )
        label = channel.get("name") or names or cid
        gid = str(channel.get("guild_id") or (guild or {}).get("id") or "@me")
        if self.guilds.get(gid):
            label = self.guilds[gid] + " · " + label
        self.channels[cid] = {
            "id": cid,
            "guild": gid,
            "name": label,
            "voice": kind in (2, 13),
        }

    def join(self, state, guild=None):
        key = (str(state.get("guild_id") or guild or "@me"), str(state["user_id"]))
        if state.get("channel_id"):
            self.voice[key] = state
        else:
            self.voice.pop(key, None)

    def apply(self, event, data):
        if event == "READY":
            self.__init__()
            self.user = str(data["user"]["id"])
            self.status = (data.get("user_settings") or {}).get("status", "online")
            for guild in data.get("guilds", []):
                self.apply("GUILD_CREATE", guild)
            for channel in data.get("private_channels", []):
                self.channel(channel)
            for read in data.get("read_states", []):
                self.apply("MESSAGE_ACK", read)
        elif event == "GUILD_CREATE":
            gid = str(data["id"])
            self.guilds[gid] = (data.get("properties") or {}).get("name") or data.get(
                "name"
            )
            for channel in data.get("channels", []):
                self.channel(channel, data)
            for voice in data.get("voice_states", []):
                self.join(voice, gid)
        elif event == "GUILD_DELETE":
            gid = str(data["id"])
            self.guilds.pop(gid, None)
            for channel in list(self.channels.values()):
                if channel["guild"] == gid:
                    self.apply("CHANNEL_DELETE", channel)
            self.voice = {k: v for k, v in self.voice.items() if k[0] != gid}
        elif event in ("CHANNEL_CREATE", "CHANNEL_UPDATE"):
            self.channel(data)
        elif event == "CHANNEL_DELETE":
            self.channels.pop(str(data["id"]), None)
            self.unread.pop(str(data["id"]), None)
        elif event == "VOICE_STATE_UPDATE":
            self.join(data)
        elif event == "USER_SETTINGS_UPDATE":
            self.status = data.get("status", self.status)
        elif event == "MESSAGE_ACK":
            self.unread[str(data["channel_id"])] = data.get("mention_count") or 0
        elif (
            event == "MESSAGE_CREATE"
            and str(data.get("author", {}).get("id")) != self.user
        ):
            if (
                not data.get("guild_id")
                or data.get("mention_everyone")
                or data.get("mention_here")
                or any(str(u.get("id")) == self.user for u in data.get("mentions", []))
            ):
                cid = str(data["channel_id"])
                self.unread[cid] = self.unread.get(cid, 0) + 1

    def face(self, kind, settings):
        mine = next((v for (_, uid), v in self.voice.items() if uid == self.user), {})
        if kind == "mentions":
            total = sum(self.unread.values())
            return total > 0, str(total)
        if kind == "channel":
            cid = settings.get("channel")
            names = []
            for state in self.voice.values():
                if str(state["channel_id"]) != cid:
                    continue
                member = state.get("member") or {}
                user = member.get("user") or {}
                names.append(
                    member.get("nick")
                    or user.get("global_name")
                    or user.get("username")
                    or "Member"
                )
            return bool(names), (
                names[0][:9] + (f" +{len(names) - 1}" if len(names) > 1 else "")
            ) if names else ("Empty" if cid else "Choose")
        if kind == "status":
            status = settings.get("status", "online")
            return status == self.status, {
                "online": "Online",
                "idle": "Idle",
                "invisible": "Invisible",
                "dnd": "DND",
            }.get(status, "")
        if kind == "disconnect":
            return bool(mine), ""
        field = {
            "mute": "self_mute",
            "deaf": "self_deaf",
            "video": "self_video",
            "live": "self_stream",
        }.get(kind)
        return bool(mine.get(field)), ""


def listen(account, changed):
    import time

    url = endpoint(account["gateway"], "wss") + "/?v=1&encoding=json"
    sock = websocket.create_connection(
        url, timeout=12, redirect_limit=0, header={"User-Agent": UA}
    )
    try:

        def send(op, data):
            sock.send(json.dumps({"op": op, "d": data}))

        hello = json.loads(sock.recv())
        if hello["op"] != 10:
            raise ConnectionError()
        interval = max(1, hello["d"]["heartbeat_interval"] / 1000)
        send(
            2,
            {
                "token": account["token"],
                "properties": {
                    "os": "linux",
                    "browser": "Gridlock",
                    "device": "Gridlock",
                },
            },
        )
        seq = None
        due = time.monotonic() + interval
        pending = False
        sock.settimeout(1)
        while True:
            if time.monotonic() >= due:
                if pending:
                    raise TimeoutError()
                send(1, seq)
                pending = True
                due = time.monotonic() + interval
            try:
                raw = sock.recv()
            except websocket.WebSocketTimeoutException:
                continue
            if not raw:
                raise ConnectionError()
            packet = json.loads(raw)
            op = packet["op"]
            if op == 11:
                pending = False
            elif op == 1:
                send(1, seq)
            elif op in (7, 9):
                raise ConnectionError()
            elif op == 0:
                seq = packet.get("s", seq)
                changed(packet["t"], packet["d"])
    finally:
        sock.close()
