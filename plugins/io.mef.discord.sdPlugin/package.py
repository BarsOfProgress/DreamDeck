"""Build the Linux marketplace bundle, source tarball and licence inventory."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tarfile
from zipfile import ZipFile, ZIP_DEFLATED

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--bundle-only", type=Path)
args = parser.parse_args()
target = "x86_64-unknown-linux-gnu"
bundle = "io.mef.discord.sdPlugin"
out = Path("target/distribution")
manifest = json.loads(Path("assets/manifest.json").read_text())
entry = json.loads(Path("marketplace/catalogue.json").read_text())[
    bundle.removesuffix(".sdPlugin")
]
assert all(entry[k.lower()] == manifest[k] for k in ("Name", "Author", "Description"))
assert len({a["UUID"] for a in manifest["Actions"]}) == 17
for a in manifest["Actions"]:
    assert Path("assets", a["PropertyInspectorPath"]).is_file()
    for icon in [a["Icon"], *(s["Image"] for s in a["States"])]:
        assert Path("assets", icon + ".svg").is_file()
subprocess.run(
    ["cargo", "build", "--locked", "--release", "--target", target], check=True
)
meta = json.loads(
    subprocess.check_output(
        [
            "cargo",
            "metadata",
            "--locked",
            "--format-version",
            "1",
            "--filter-platform",
            target,
        ]
    )
)
base = args.bundle_only or out / bundle
if base.name != bundle:
    parser.error("Expected an io.mef.discord.sdPlugin output directory")
if base.exists():
    shutil.rmtree(base)
shutil.copytree("assets", base)
binary = base / manifest["CodePathLin"]
binary.parent.mkdir(parents=True)
shutil.copy2(
    Path(meta["target_directory"]) / target / "release/gridlock-discord", binary
)
shutil.copy2("README.md", base)
shutil.copy2("SIGNALS.md", base)
license_file = Path("LICENSE.md")
if not license_file.exists():
    license_file = Path("../../LICENSE.md")
shutil.copy2(license_file, base)
with (base / "ThirdParty.txt").open("w") as notices:
    for package in meta["packages"]:
        if not package["source"]:
            continue
        print(package["name"], package["version"], package["license"], file=notices)
        folder = Path(package["manifest_path"]).parent
        files = sorted(
            f
            for f in folder.iterdir()
            if f.is_file()
            and f.name.upper().startswith(("LICENSE", "NOTICE", "COPYING"))
        )
        assert files, folder
        for path in files:
            print(path.name, path.read_text(), sep="\n", file=notices)
if args.bundle_only:
    raise SystemExit(0)
name = "io.mef.discord-" + manifest["Version"]
archive = out / (name + ".streamDeckPlugin")
with ZipFile(archive, "w", ZIP_DEFLATED) as z:
    for path in sorted(base.rglob("*")):
        if path.is_file():
            z.write(path, path.relative_to(out))
with ZipFile(archive) as z:
    assert z.testzip() is None
    assert (z.getinfo(str(binary.relative_to(out))).external_attr >> 16) & 0o111
source = out / (name + "-source.tar.gz")
with tarfile.open(source, "w:gz") as tar:
    for path in [
        "build.ts",
        "Cargo.lock",
        "Cargo.toml",
        "src",
        "assets",
        "marketplace",
        "README.md",
        "SIGNALS.md",
        *Path(".").glob("*.py"),
        license_file,
    ]:
        tar.add(path, arcname=name + "/" + Path(path).name)
(out / "SHA256SUMS").write_text(
    "".join(
        f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n"
        for p in (archive, source)
    )
)
print(archive)
