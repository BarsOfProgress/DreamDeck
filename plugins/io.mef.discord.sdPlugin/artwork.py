"""Build original solid SVG key faces and the OpenAction manifest."""

import json
from pathlib import Path

BLURPLE = "#5865F2"
RED = "#ED4245"
GREEN = "#23A55A"
PINK = "#EB459E"
WHITE = "#FFFFFF"


def path(d, color=WHITE):
    return f'<path fill="{color}" d="{d}"/>'


def box(x, y, w, h, r, color=WHITE):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{color}"/>'


def dot(x, y, r, color=WHITE):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}"/>'


def bars(heights, color=WHITE, mid=32):
    return "".join(
        box(32 + (i - (len(heights) - 1) / 2) * 8 - 2.5, mid - h / 2, 5, h, 2.5, color)
        for i, h in enumerate(heights)
    )


def scale(shape, ratio, x=32, y=32):
    return f'<g transform="translate({x} {y}) scale({ratio}) translate(-32 -32)">{shape}</g>'


def mute(shape):
    slash = (
        '<g transform="rotate(-45 32 32)">'
        + box(26, 1, 12, 62, 6, RED)
        + box(29, 3, 6, 58, 3)
        + "</g>"
    )
    return shape + slash


def check(shape):
    return (
        shape
        + dot(47, 47, 14, GREEN)
        + dot(47, 47, 11)
        + path("M39 47l3-3 4 4 6-7 3 3-9 10z", GREEN)
    )


mic = box(23, 8, 18, 30, 9) + path(
    "M15 26a3 3 0 0 1 3 3 14 14 0 0 0 28 0 3 3 0 0 1 6 0A20 20 0 0 1 35 49v3h5a3 3 0 0 1 0 6H24a3 3 0 0 1 0-6h5v-3A20 20 0 0 1 12 29a3 3 0 0 1 3-3"
)
cans = (
    path("M9 42V31a23 23 0 0 1 46 0v11h-7V31a16 16 0 0 0-32 0v11z")
    + box(8, 30, 16, 24, 6)
    + box(40, 30, 16, 24, 6)
)
bubble = box(7, 11, 50, 37, 12) + path("M16 42v12q0 4 4 1l15-11z")
talk = bubble + bars([10, 21, 15, 25, 10], BLURPLE, 29)
quiet = bubble + box(23, 19, 7, 21, 3, BLURPLE) + box(34, 19, 7, 21, 3, BLURPLE)
mode = box(6, 13, 52, 38, 8) + path(
    "M12 42V22h8q6 0 6 7t-6 7h-3v6z M17 26v6h2q2 0 2-3t-2-3z M27 22h12v5h-4v15h-5V27h-3z M41 22h12v5h-4v15h-5V27h-3z",
    GREEN,
)
phone = path(
    "M14 10q6-4 9 2l5 10q1 3-2 6l-4 3q4 8 12 12l4-5q2-2 6 0l10 5q5 3 1 9-5 7-14 4Q16 49 8 23q-2-8 6-13"
)
plus = box(41, 8, 6, 20, 2) + box(34, 15, 20, 6, 2)
tick = path("M32 18l5-5 6 6L54 7l5 5-16 17z")
text = bubble + path(
    "M24 17h6l-1 5h7l1-5h6l-1 5h5v5h-6l-1 5h5v5h-6l-1 5h-6l1-5h-7l-1 5h-6l1-5h-4v-5h5l1-5h-4v-5h5z M28 27l-1 5h7l1-5z",
    BLURPLE,
)
server = "".join(
    box(9, y, 46, 13, 5)
    + dot(18, y + 6.5, 3, BLURPLE)
    + box(33, y + 4, 15, 5, 2, BLURPLE)
    for y in (9, 26, 43)
)
camera = box(6, 16, 34, 32, 7) + path("M44 25l10-7q4-2 4 3v22q0 5-4 3l-10-7z")


def screen(bg):
    return (
        box(6, 10, 52, 36, 6)
        + box(27, 42, 10, 11, 1)
        + box(17, 50, 30, 6, 3)
        + path("M32 16l13 13h-9v10h-8V29h-9z", bg)
    )


sound = (
    path("M20 17q0-3 4-4l24-5q4-1 4 4v29h-7V21l-18 4v21h-7z")
    + '<ellipse cx="17" cy="47" rx="10" ry="8" fill="white"/><ellipse cx="42" cy="42" rx="10" ry="8" fill="white"/>'
)
volume = (
    path("M10 23h9L34 11q4-3 4 2v38q0 5-4 2L19 41h-9q-4 0-4-4V27q0-4 4-4")
    + box(43, 23, 6, 18, 3)
    + box(53, 16, 6, 32, 3)
)
user = (
    dot(22, 20, 11)
    + path("M4 48q2-13 18-13t18 13q1 5-5 5H9q-6 0-5-5")
    + box(43, 24, 6, 18, 3)
    + box(53, 17, 6, 32, 3)
)
device = (
    box(19, 8, 7, 18, 3)
    + box(38, 8, 7, 18, 3)
    + path("M12 23h40v6q0 17-16 20v8h-8v-8Q12 46 12 29z")
)
bell = path(
    "M27 13a5 5 0 0 1 10 0q13 4 13 20l5 9q3 6-4 6H13q-7 0-4-6l5-9q0-16 13-20"
) + path("M24 51h16a8 8 0 0 1-16 0")
alerts = bell + dot(47, 16, 13, PINK) + dot(47, 16, 9)
stats = box(8, 28, 13, 26, 4) + box(26, 10, 13, 44, 4) + box(44, 20, 13, 34, 4)
popup = (
    box(7, 13, 50, 38, 7)
    + box(13, 20, 38, 6, 3, BLURPLE)
    + dot(19, 38, 5, BLURPLE)
    + box(29, 35, 20, 6, 3, BLURPLE)
)

# Same action IDs and state order as earlier releases. A second visual cue
# distinguishes every state without requiring red/green discrimination.
actions = {
    "mute": ("Mute", mic, RED, mute(mic)),
    "deaf": ("Deafen", cans, RED, mute(cans)),
    "talk": (
        "Push to Talk",
        talk,
        GREEN,
        bubble
        + bars([16, 26, 12, 22, 16], GREEN, 29)
        + dot(48, 49, 9, GREEN)
        + dot(48, 49, 5),
    ),
    "quiet": ("Push to Mute", quiet, RED, mute(quiet.replace(BLURPLE, RED))),
    "mode": ("Voice Input Mode", bars([14, 32, 48, 25, 16]), GREEN, mode),
    "voice": ("Voice Channel", phone + plus, GREEN, phone + tick),
    "text": ("Text Channel", text),
    "server": ("Server", server),
    "video": ("Camera", camera, GREEN, check(camera)),
    "share": ("Screen Share", screen(BLURPLE), GREEN, check(screen(GREEN))),
    "sound": ("Soundboard", sound),
    "volume": ("Volume", volume),
    "user": ("User Volume", user),
    "device": ("Set Audio Device", device, GREEN, check(device)),
    "alerts": ("Recent Notifications", bell, PINK, alerts),
    "stats": (
        "Server Stats",
        stats,
        PINK,
        stats + dot(51, 14, 11, PINK) + dot(51, 14, 7),
    ),
    "notifications": (
        "Discord Popups · Plasma",
        popup,
        RED,
        mute(popup.replace(BLURPLE, RED)),
    ),
}
binary = "x86_64-unknown-linux-gnu/bin/gridlock-discord"
manifest = dict(
    Name="Gridlock Discord",
    Author="mef",
    Category="Gridlock Discord",
    Description="Native Discord controls for Gridlock on Linux",
    Version="0.2.2",
    Icon="icons/plugin",
    OS=[dict(Platform="linux")],
    CodePathLin=binary,
    CodePaths={"x86_64-unknown-linux-gnu": binary},
    Actions=[],
)


def draw(name, shape, bg=BLURPLE):
    Path(
        f"assets/icons/{name}.svg"
    ).write_text(f"""<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 64 64">
{box(0, 0, 64, 64, 0, bg)}
{shape}
</svg>
""")


draw("plugin", talk)
for key, (name, shape, *active) in actions.items():
    states = []
    for on in range(2 if active else 1):
        icon = key + str(on)
        bg, face = active if on else (BLURPLE, shape)
        style = {}
        if key in ("voice", "stats", "volume", "user", "alerts"):
            double = key in ("voice", "stats")
            face = scale(face, 0.54 if double else 0.7, 32, 18 if double else 23)
            style = dict(
                TitleAlignment="bottom", FontSize=11 if double else 15, FontStyle="Bold"
            )
        draw(icon, face, bg)
        states.append(dict(Image="icons/" + icon, **style))
    manifest["Actions"].append(
        dict(
            Name=name,
            Tooltip=name + " · Discord",
            UUID="io.mef.discord." + key,
            Icon=states[0]["Image"],
            States=states,
            DisableAutomaticStates=True,
            Controllers=["Keypad", "Encoder"]
            if key in ("volume", "user")
            else ["Keypad"],
            SupportedInMultiActions=key not in ("talk", "quiet", "alerts", "stats"),
            PropertyInspectorPath="propertyInspector/index.html",
        )
    )
    if key in ("volume", "user"):
        manifest["Actions"][-1]["Encoder"] = dict(
            Icon=states[0]["Image"],
            TriggerDescription=dict(Rotate="Adjust volume", Push="Mute or deafen"),
        )
Path("assets/manifest.json").write_text(
    json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
)
