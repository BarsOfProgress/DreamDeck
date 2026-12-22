"""Build an installable ZIP with executable permissions and source."""

from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parent
out = root / "target"
out.mkdir(exist_ok=True)
with ZipFile(out / "Gridlock-GPU-Screen-Recorder.zip", "w", ZIP_DEFLATED) as archive:
    for file in sorted((root / "assets").rglob("*")):
        if file.is_file() and file.suffix in (".py", ".svg", ".html", ".js", ".json"):
            archive.write(
                file, root.name + "/" + str(file.relative_to(root / "assets"))
            )
    for file in (
        root / "README.md",
        root.parents[1] / "LICENSE.md",
        root / "artwork.py",
    ):
        archive.write(file, root.name + "/" + file.name)
