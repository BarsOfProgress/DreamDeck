"""Run with python3 -B test_gsr.py. All recorder writes are mocked."""

import json
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch, call
import xml.etree.ElementTree as ET

root = Path(__file__).resolve().parent / "assets"
sys.path.insert(0, str(root))
import deck


class TestGSR(unittest.TestCase):
    def setUp(self):
        self.socket = Mock()
        self.app = deck.Controller(self.socket)

    def send(self, event, kind, **settings):
        self.app.event(
            dict(
                context=kind,
                action="io.mef.gsr." + kind,
                event=event,
                payload=dict(settings=settings),
            )
        )

    def last(self):
        return json.loads(self.socket.send.call_args.args[0])

    def test_catalogue(self):
        actions = json.loads((root / "manifest.json").read_text())["Actions"]
        self.assertEqual(
            {a["UUID"].split(".")[-1] for a in actions},
            set(deck.COMMANDS) | deck.MIC | {"folder"},
        )
        for a in actions:
            for s in a["States"]:
                ET.parse(root / (s["Image"] + ".svg"))
            self.assertTrue((root / a["PropertyInspectorPath"]).is_file())

    @patch("deck.run", return_value="replay record")
    def test_all_commands(self, run):
        for kind, choices in deck.COMMANDS.items():
            for mode, cmd in choices.items():
                self.send("keyDown", kind, mode=mode)
                run.assert_called_with("gsr-ui-cli", cmd)
                self.assertEqual(self.last()["event"], "showOk")

    @patch("deck.run", return_value="idle")
    def test_idle(self, run):
        for action in ("save", "pause"):
            self.send("keyDown", action)
            self.assertEqual(self.last()["event"], "showAlert")
        self.assertEqual(run.call_args_list, [call(deck.CLI, "recording-status")] * 2)

    @patch("deck.run")
    def test_bad_mode(self, run):
        self.send("keyDown", "record", mode="start-stream")
        run.assert_not_called()
        self.assertEqual(self.last()["event"], "showAlert")

    @patch("deck.run", return_value="replay stream")
    def test_status(self, run):
        for k in ("record", "replay", "save", "stream"):
            self.send("willAppear", k)
        self.app.refresh()
        self.assertEqual(
            self.app.faces, dict(record=False, replay=True, save=True, stream=True)
        )
        self.app.refresh()
        self.assertEqual(self.socket.send.call_count, 4)
        run.return_value = "idle"
        self.app.refresh()
        self.assertFalse(any(self.app.faces.values()))

    @patch("deck.run", side_effect=FileNotFoundError)
    def test_missing(self, run):
        self.send("keyDown", "stream")
        self.assertEqual(self.last()["event"], "showAlert")

    @patch("deck.run")
    def test_audio_filter(self, run):
        sources = [
            dict(index=i, name=name, description=name, properties={})
            for i, name in enumerate(["mic", "out.monitor"])
        ]
        streams = [
            dict(
                index=i,
                source=s,
                client=7,
                mute=True,
                properties={"application.process.binary": p},
            )
            for i, (s, p) in enumerate(
                [(0, "gpu-screen-recorder"), (0, "discord"), (1, "gpu-screen-recorder")]
            )
        ]
        run.side_effect = [json.dumps(sources), json.dumps(streams)]
        self.assertEqual(deck.inputs(), {("0", "7", "mic"): ("mic", True)})

    @patch("deck.inputs", return_value={("1", "2", "mic"): ("mic", True)})
    @patch("deck.mute")
    def test_release(self, mute, inputs):
        for end in ("keyUp", "willDisappear", "close"):
            mute.reset_mock()
            self.send("keyDown", "talk", source="mic")
            if end == "close":
                self.app.close()
            else:
                self.send(end, "talk", source="mic")
            self.assertEqual(
                mute.call_args_list,
                [call(("1", "2", "mic"), False), call(("1", "2", "mic"), True)],
            )

    @patch("deck.inputs", return_value={("1", "2", "mic"): ("mic", False)})
    @patch("deck.mute")
    def test_no_implicit_input(self, mute, inputs):
        self.send("keyDown", "mic")
        self.send("keyDown", "talk", source="mic")
        mute.assert_not_called()

    @patch("deck.open_folder")
    def test_folder(self, folder):
        self.send("keyDown", "folder", mode="replay")
        folder.assert_called_once_with("replay")


if __name__ == "__main__":
    unittest.main()
