"""Create the Linux plugin ZIP with executable mode and GPL source."""
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parent
out = root / "target"
out.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory() as temp:
    stage = Path(temp) / root.name
    stage.mkdir()
    subprocess.run(["deno", "run", "--allow-all", "build.ts", stage, "x86_64-unknown-linux-gnu"], cwd=root, check=True)
    with ZipFile(out / "Gridlock-Fluxer.zip", "w", ZIP_DEFLATED) as bundle:
        for file in sorted(stage.rglob("*")):
            if file.is_file():
                bundle.write(file, file.relative_to(temp))
        for file in (root / "README.md", root.parents[1] / "LICENSE.md", root / "build.ts", root / "package.py"):
            bundle.write(file, root.name + "/" + file.name)
