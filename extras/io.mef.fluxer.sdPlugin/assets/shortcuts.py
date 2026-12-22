"""A single virtual keyboard, with explicit ownership of held keys."""

import re
import time

DEFAULTS = {
    "mute": "Ctrl+Shift+M",
    "deaf": "Ctrl+Shift+D",
    "talk": "Ctrl+Shift+T",
    "video": "Ctrl+Shift+K",
    "disconnect": "Ctrl+Shift+E",
}
MODS = {"CTRL": "LEFTCTRL", "ALT": "LEFTALT", "SHIFT": "LEFTSHIFT", "META": "LEFTMETA"}


def parse(text):
    from evdev import ecodes

    parts = [p.strip().upper() for p in text.split("+")]
    if not all(p in MODS for p in parts[:-1]) or not re.fullmatch(
        r"[A-Z0-9]|F(?:[1-9]|1[0-9]|2[0-4])|SPACE", parts[-1]
    ):
        raise ValueError("Unsupported shortcut")
    if len(parts) != len(set(parts)):
        raise ValueError("Repeated key")
    return [ecodes.ecodes["KEY_" + MODS.get(p, p)] for p in parts]


class Keyboard:
    def __init__(self):
        self.device = None
        self.held = {}

    def write(self, key, value):
        self.device.write(1, key, value)
        self.device.syn()

    def press(self, ctx, kind, text):
        if ctx in self.held:
            return
        keys = parse(text or DEFAULTS[kind])
        if not self.device:
            from evdev import UInput

            self.device = UInput(name="Gridlock Fluxer shortcuts")
            time.sleep(0.35)
        if self.held:
            raise ValueError("Release Push to Talk first")
        self.held[ctx] = []
        try:
            for key in keys:
                self.write(key, 1)
                self.held[ctx].append(key)
            if kind == "talk":
                return
            time.sleep(0.045)
        except Exception:
            self.release(ctx)
            raise
        self.release(ctx)

    def release(self, ctx):
        for key in reversed(self.held.pop(ctx, [])):
            self.write(key, 0)

    def close(self):
        for ctx in list(self.held):
            self.release(ctx)
        if self.device:
            self.device.close()
