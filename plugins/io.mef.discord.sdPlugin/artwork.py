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
        box(32 + (i - (len(heights) - 1) / 2) * 7 - 2, mid - h / 2, 4, h, 2, color)
        for i, h in enumerate(heights)
    )


def scale(shape, ratio, x=32, y=32):
    return f'<g transform="translate({x} {y}) scale({ratio}) translate(-32 -32)">{shape}</g>'


def line(d, width=4, color=WHITE):
    return f'<path d="{d}" stroke="{color}" stroke-width="{width}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'


def mute(shape):
    slash = "M13 13L51 51"
    return shape + line(slash, 9, RED) + line(slash)


def check(shape):
    return (
        shape
        + dot(49, 46, 10, GREEN)
        + dot(49, 46, 8)
        + line("M45 46l3 3 5-6", 2.4, GREEN)
    )


mic = box(25, 10, 14, 27, 7) + line("M17 29a15 15 0 0 0 30 0M32 44V54M25 54H39")
cans = (
    line("M12 41V31a20 20 0 0 1 40 0v10")
    + box(10, 30, 11, 22, 4)
    + box(43, 30, 11, 22, 4)
)
camera = box(9, 19, 30, 26, 5) + path("M43 26l9-6q3-2 3 2v20q0 4-3 2l-9-6z")


def screen(bg):
    return (
        box(9, 13, 46, 32, 4)
        + line("M32 44V52M20 52H44")
        + line("M32 39V20M23 29L32 20L41 29", 4, bg)
    )


sound = (
    line("M24 46V18L49 12V40")
    + path("M24 17l25-6v7l-25 6z")
    + '<ellipse cx="17.5" cy="46" rx="8.5" ry="6.5" fill="white"/><ellipse cx="42.5" cy="40" rx="8.5" ry="6.5" fill="white"/>'
)

bubble = box(10, 14, 44, 31, 9) + path("M19 42v10q0 2 2 1l13-10z")
talk = bubble + bars([9, 18, 13, 21, 9], BLURPLE, 29)
quiet = bubble + box(24, 20, 5, 19, 2.5, BLURPLE) + box(35, 20, 5, 19, 2.5, BLURPLE)
mode = box(9, 16, 46, 32, 6) + line(
    "M16 40V24h4a4.5 4.5 0 0 1 0 9h-4M29 24h8M33 24v16M41 24h8M45 24v16", 3.4, GREEN
)
phone = path(
    "M13 12q6-4 8 1l5 10q1 2-1 4l-5 4q5 9 14 14l4-5q2-2 5-1l9 5q5 3 1 8-5 6-13 3Q18 48 10 25q-3-8 3-13"
)
plus = line("M44 10v16M36 18h16")
tick = line("M34 18l7 7L54 11")
text = bubble + line("M28 20l-4 19M40 20l-4 19M22 25h22M20 34h22", 3.6, BLURPLE)
server = "".join(
    box(11, y, 42, 11, 4)
    + dot(19, y + 5.5, 2.4, BLURPLE)
    + box(34, y + 4, 13, 3, 1.5, BLURPLE)
    for y in (11, 27, 43)
)
levels = line("M45 25v14M54 19v26")
volume = path("M12 24h9L34 13q3-2 3 2v34q0 4-3 2L21 40h-9q-3 0-3-3V27q0-3 3-3") + levels
user = dot(23, 21, 9) + path("M7 47q2-12 16-12t16 12q0 4-4 4H11q-4 0-4-4") + levels
device = line("M23 10v15M41 10v15M32 44v10", 5) + path("M15 23h34v5a17 17 0 0 1-34 0z")
bell = path(
    "M28 15a4 4 0 0 1 8 0q11 3 11 18l5 9q2 4-3 4H15q-5 0-3-4l5-9q0-15 11-18"
) + path("M25 49h14a7 7 0 0 1-14 0")
alerts = bell + dot(46, 17, 11, PINK) + dot(46, 17, 7)
stats = box(11, 29, 10, 23, 3) + box(27, 12, 10, 40, 3) + box(43, 21, 10, 31, 3)
popup = (
    box(10, 16, 44, 32, 5)
    + box(15, 22, 34, 4, 2, BLURPLE)
    + dot(20, 36, 4, BLURPLE)
    + box(29, 34, 18, 4, 2, BLURPLE)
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
        + bars([13, 21, 10, 18, 13], GREEN, 29)
        + dot(46, 46, 8, GREEN)
        + dot(46, 46, 4.5),
    ),
    "quiet": ("Push to Mute", quiet, RED, mute(quiet.replace(BLURPLE, RED))),
    "mode": ("Voice Input Mode", bars([12, 28, 42, 22, 14]), GREEN, mode),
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
        stats + dot(49, 15, 10, PINK) + dot(49, 15, 6),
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
    Version="0.2.3",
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
