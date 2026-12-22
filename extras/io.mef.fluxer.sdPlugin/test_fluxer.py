"""Offline regression tests. Do not emit OS shortcuts or write to Fluxer."""

import json
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch
import xml.etree.ElementTree as ET

root = Path(__file__).parent / "assets"
sys.path.insert(0, str(root))
import deck, flux, shortcuts


class Tests(unittest.TestCase):
    def setUp(self):
        self.host = Mock()
        self.plugin = deck.Deck(self.host)
        self.plugin.changed(
            "READY",
            {
                "user": {"id": "11"},
                "read_states": [{"channel_id": "7", "mention_count": 2}],
            },
        )
        self.state = self.plugin.state

    def test_manifest(self):
        actions = json.loads((root / "manifest.json").read_text())["Actions"]
        self.assertEqual(len({a["UUID"] for a in actions}), 10)
        for action in actions:
            self.assertTrue((root / action["PropertyInspectorPath"]).exists())
            for state in action["States"]:
                ET.parse(root / (state["Image"] + ".svg"))

    def test_voice(self):
        self.state.apply(
            "GUILD_CREATE",
            dict(
                id="1",
                channels=[dict(type=2, id="3", name="Voice")],
                voice_states=[
                    dict(
                        user_id="11",
                        channel_id="3",
                        member=dict(nick="Alex"),
                        self_mute=True,
                        self_deaf=True,
                        self_video=True,
                        self_stream=True,
                    )
                ],
            ),
        )
        for key in ("mute", "deaf", "video", "live", "disconnect"):
            self.assertTrue(self.state.face(key, {})[0])
        self.assertEqual(self.state.face("channel", {"channel": "3"}), (True, "Alex"))
        self.state.apply(
            "VOICE_STATE_UPDATE", dict(guild_id="1", user_id="11", channel_id=None)
        )
        self.assertFalse(self.state.face("disconnect", {})[0])

    def test_unread(self):
        for uid in ("11", "22"):
            self.state.apply(
                "MESSAGE_CREATE", dict(channel_id="7", author=dict(id=uid))
            )
        self.assertEqual(self.state.face("mentions", {}), (True, "3"))
        self.state.apply("MESSAGE_ACK", {"channel_id": "7"})
        self.assertEqual(self.state.face("mentions", {}), (False, "0"))

    def test_talk(self):
        kb = self.plugin.keyboard
        kb.device = Mock()
        for event in ("willAppear", "keyDown", "keyDown", "willDisappear"):
            self.plugin.event(
                dict(action="io.mef.fluxer.talk", event=event, context="key")
            )
        keys = shortcuts.parse("CTRL+Shift+T")
        self.assertEqual(
            [c.args for c in kb.device.write.call_args_list],
            [(1, k, 1) for k in keys] + [(1, k, 0) for k in reversed(keys)],
        )
        self.assertFalse(kb.held)

    @patch("flux.request")
    def test_message_and_presence(self, request):
        session = dict(api="https://example.org", token="test")
        self.plugin.perform(
            "key", "message", dict(channel="42", text="Hello"), session, None
        )
        self.assertEqual(request.call_args.args[1], "/v1/channels/42/messages")
        self.assertEqual(request.call_args.args[4]["content"], "Hello")
        self.plugin.perform("key", "status", dict(status="idle"), session, None)
        self.assertEqual(request.call_args.args[3], "PATCH")
        self.assertEqual(self.state.status, "idle")
        self.plugin.perform(
            "key", "message", dict(channel="", text="Hello"), session, None
        )
        self.assertEqual(request.call_count, 2)

    @patch("deck.subprocess.run")
    def test_links(self, run):
        session = dict(web="https://example.org")
        self.plugin.perform(
            "key", "channel", dict(channel="42"), session, dict(guild="7", voice=True)
        )
        self.assertEqual(
            run.call_args.args[0], ["xdg-open", "https://example.org/channels/7/42"]
        )
        self.plugin.perform("key", "mentions", {}, session, None)
        self.assertEqual(run.call_args.args[0][1], "https://example.org/channels/@me")

    def test_live_read_only(self):
        self.plugin.event(
            dict(event="keyDown", action="io.mef.fluxer.live", context="test")
        )
        self.host.send.assert_not_called()

    def test_endpoint(self):
        for url in (
            "http://example.org",
            "file:///etc",
            "https://user@host",
            "https://example.org?query",
        ):
            with self.assertRaises(ValueError):
                flux.endpoint(url)

    @patch("flux.websocket.create_connection")
    def test_gateway(self, connect):
        sock = connect.return_value
        sock.recv.side_effect = [
            '{"op":10,"d":{"heartbeat_interval":30000}}',
            '{"op":0,"s":3,"t":"READY","d":{"user":{"id":"42"}}}',
            '{"op":1}',
            '{"op":7}',
        ]
        with self.assertRaises(ConnectionError):
            flux.listen(
                dict(gateway="wss://example.org", token="test"), self.plugin.changed
            )
        self.assertEqual(self.state.user, "42")
        self.assertEqual(json.loads(sock.send.call_args.args[0]), dict(op=1, d=3))
        sock.close.assert_called_once()


if __name__ == "__main__":
    unittest.main()
