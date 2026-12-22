"""Switch local Gridlock Discord button artwork without changing the package."""

import argparse
import hashlib
import os
from pathlib import Path
import tempfile
import zipfile

DIGEST = "7c50be23b83885ffb9a82986facf9bc9d7129fe5d464208d102c5abc69cc8f78"
PAIRS = dict(
    mute="mute",
    deaf="deafen",
    talk="pushtotalk",
    quiet="pushtomute",
    mode="ptttoggle",
    voice="voicechannel",
)
SINGLE = dict(
    text="textchannel",
    sound="soundboard",
    volume="volumeControl",
    user="userVolumeControl",
    alerts="notifications",
    stats="serverStats",
)
FILES = {f"{key}{n}": f"{value}_{n}" for key, value in PAIRS.items() for n in (0, 1)}
FILES.update({key + "0": value for key, value in SINGLE.items()})
# These two archived tiles used one base image with a dynamic counter.
FILES.update(
    alerts1="notifications",
    stats1="serverStats",
    device0="headphonesAndMicrophone",
    device1="headphonesAndMicrophone_1",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--apply", type=Path, metavar="ARCHIVE")
    mode.add_argument("--restore", action="store_true")
    args = parser.parse_args()
    root = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    icons = root / "opendeck/plugins/io.mef.discord.sdPlugin/icons"
    originals = Path(__file__).resolve().parent / "assets/icons"
    if not icons.is_dir() or icons.samefile(originals):
        parser.error("Install Gridlock Discord as a separate local plugin first")
    changes = {}
    for key in FILES:
        dst = icons / (key + ".svg")
        if dst.is_symlink() or not dst.is_file():
            parser.error(f"Unexpected icon path {dst}")
        changes[dst] = (originals / dst.name).read_bytes()
    if args.apply:
        with args.apply.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != DIGEST:
                parser.error(
                    "Unrecognized archive. See SIGNALS.md for the inspected version."
                )
            with zipfile.ZipFile(stream) as z:
                for dst, original in changes.items():
                    source = FILES[dst.stem]
                    svg = z.read(
                        f"com.elgato.discord.sdPlugin/images/actions/{source}.svg"
                    )
                    if dst.read_bytes() not in (original, svg):
                        parser.error(
                            f"Custom artwork detected at {dst}. No changes made."
                        )
                    changes[dst] = svg
    with tempfile.TemporaryDirectory(dir=icons) as tmp:
        for path, data in changes.items():
            (Path(tmp) / path.name).write_bytes(data)
        for path in changes:
            (Path(tmp) / path.name).replace(path)
    print("Updated 13 tiles. Restart Gridlock to refresh cached artwork.")


if __name__ == "__main__":
    main()
