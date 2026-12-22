"""Build the optional x86-64 Linux Starter Pack and corresponding source."""
import json
from pathlib import Path
import subprocess
import tarfile
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parent
target = "x86_64-unknown-linux-gnu"
out = root / "target/distribution"
out.mkdir(exist_ok=True, parents=True)
subprocess.run(["cargo", "build", "--release", "--locked", "--target", target], cwd=root, check=True)
metadata = json.loads(subprocess.check_output(
    ["cargo", "metadata", "--locked", "--format-version", "1", "--filter-platform", target], cwd=root
))
binary = Path(metadata["target_directory"]) / target / "release/opendeck-starterpack"
assets = root / "assets"
entry = json.loads((assets / "manifest.json").read_text())["CodePaths"][target]
license_file = root / "LICENSE.md"
if not license_file.exists():
    license_file = root.parents[1] / "LICENSE.md"
notices = out / "ThirdParty.txt"
with notices.open("w") as dest:
    for pkg in metadata["packages"]:
        if not pkg["source"]:
            continue
        print(pkg["name"], pkg["version"], pkg["license"], file=dest)
        folder = Path(pkg["manifest_path"]).parent
        files = [p for p in folder.iterdir() if p.is_file() and p.name.upper().startswith(("LICENSE", "COPYING", "NOTICE"))]
        assert files, folder
        for path in sorted(files):
            print(path.read_text(), file=dest)
folder = "com.amansprojects.starterpack.sdPlugin"
with ZipFile(out / "Gridlock-Starter-Pack.zip", "w", ZIP_DEFLATED) as archive:
    for path in sorted(assets.rglob("*")):
        if path.is_file():
            archive.write(path, f"{folder}/{path.relative_to(assets)}")
    archive.write(binary, f"{folder}/{entry}")
    for file in [notices, license_file, root / "README.md"]:
        archive.write(file, f"{folder}/{file.name}")
with tarfile.open(out / "Gridlock-Starter-Pack-source.tar.gz", "w:gz") as source:
    for path in ("Cargo.lock", "Cargo.toml", "assets", "src", "README.md", "package.py", "build.ts"):
        source.add(root / path, arcname=f"{folder}/{path}")
    source.add(license_file, arcname=f"{folder}/LICENSE.md")
