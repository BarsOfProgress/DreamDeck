"""Generate original key faces and the Gridlock action catalogue."""

import json
from pathlib import Path

assets = Path(__file__).parent / "assets"
actions = []


def icon(key, label, d, active=None, second=None):
    states = []
    for i, color in enumerate(["#1D303A"] + ([active] if active else [])):
        name = f"icons/{key}{i}"
        mark = second if i and second else d
        fg = "#FFFFFF" if i else "#68EDD0"
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 64 64">
<rect width="64" height="64" fill="{color}"/>
<path d="{mark}" stroke="{fg}" fill="none" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
"""
        (assets / (name + ".svg")).write_text(svg)
        states.append(dict(Image=name))
    actions.append(
        dict(
            Name=label,
            UUID="io.mef.gsr." + key,
            Tooltip=label + " · GPU Screen Recorder",
            Icon=states[0]["Image"],
            States=states,
            DisableAutomaticStates=True,
            Controllers=["Keypad"],
            SupportedInMultiActions=key != "talk",
            PropertyInspectorPath="propertyInspector/index.html",
        )
    )


icon(
    "record",
    "Record",
    "M32 11A21 21 0 1 1 31.99 11 M32 24A8 8 0 1 1 31.99 24",
    "#D53E51",
    "M32 11A21 21 0 1 1 31.99 11 M25 25H39V39H25Z",
)
icon("pause", "Pause / Resume", "M18 15V49M28 15V49M39 22L51 32L39 42Z")
icon(
    "replay",
    "Instant Replay",
    "M11 15V29H25 M12 28A20 20 0 1 1 18 47 M33 22V33L42 37",
    "#087F68",
)
icon(
    "save",
    "Save Replay",
    "M12 28A20 20 0 1 1 19 47 M11 16V29H24 M33 22V42M25 34L33 42L41 34",
    "#087F68",
)
icon(
    "shot", "Screenshot", "M10 24H20L25 16H39L44 24H54V49H10Z M32 29A7 7 0 1 1 31.99 29"
)
icon(
    "stream",
    "Stream",
    "M32 28A4 4 0 1 1 31.99 28 M22 22Q13 32 22 42M42 22Q51 32 42 42 M15 15Q0 32 15 49 M49 15Q64 32 49 49",
    "#B43973",
)
mic = "M25 20A7 7 0 0 1 39 20V32A7 7 0 0 1 25 32ZM17 31A15 15 0 0 0 47 31M32 46V53M25 53H39"
icon("mic", "Recorder Mic", mic, "#D53E51", mic + " M12 12L52 52")
icon(
    "talk",
    "Push to Talk",
    "M18 22V42 M27 14V50 M36 21V43 M45 18V46 M54 27V37 M9 27V37",
    "#087F68",
)
icon(
    "overlay",
    "Recorder Overlay",
    "M10 14H54V44H10Z M32 44V51M22 51H42 M18 25H46 M18 33H46 M25 22V28M39 30V36",
)
icon("folder", "Open Capture Folder", "M10 47V16H26L32 22H51V29M10 47L16 29H55L49 47Z")
icon(
    "reload",
    "Reload Settings",
    "M15 24A19 19 0 0 1 48 21L51 26M51 14V26H39 M49 40A19 19 0 0 1 16 43L13 38M13 50V38H25",
)
(assets / "manifest.json").write_text(
    json.dumps(
        dict(
            Name="GPU Screen Recorder",
            Category="GPU Screen Recorder",
            Author="mef",
            Description="Control GPU Screen Recorder UI from Gridlock on Linux",
            Version="0.1.0",
            OS=[dict(Platform="linux")],
            Icon="icons/plugin",
            CategoryIcon="icons/plugin",
            CodePathLin="deck.py",
            Actions=actions,
        ),
        indent=2,
    )
    + "\n"
)
