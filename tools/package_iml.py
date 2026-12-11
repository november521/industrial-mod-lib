"""Package the two IML packs using the MC Studio import layout."""

import argparse
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo

from common_tags import generate


ROOT = Path(__file__).resolve().parents[1]
PACKS = {
    "behavior_pack_iml_fe": ROOT / "behavior_packs/industrial_mod_lib",
    "resource_pack_iml_fe": ROOT / "resource_packs/industrial_mod_lib",
}


def pack(destination):
    generate.generate(check=True)
    contents = {"behavior_pack_iml_fe/entities/": b""}
    for name in ("NeoForge-LGPL-2.1.txt", "SOURCES.md"):
        contents["behavior_pack_iml_fe/licenses/" + name] = (
            ROOT / "tools/common_tags" / name).read_bytes()
    for prefix, root in PACKS.items():
        contents[prefix + "/"] = b""
        for path in root.rglob("*"):
            if path.is_file() and "__pycache__" not in path.parts and path.suffix not in (".pyc", ".pyo"):
                contents[prefix + "/" + path.relative_to(root).as_posix()] = path.read_bytes()
    destination.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=destination.parent, suffix=".zip", delete=False) as temp:
        temporary = Path(temp.name)
    try:
        with ZipFile(temporary, "w") as archive:
            for name, data in sorted(contents.items()):
                entry = ZipInfo(name)
                entry.compress_type = ZIP_DEFLATED if data else ZIP_STORED
                archive.writestr(entry, data)
        with ZipFile(temporary) as archive:
            if set(archive.namelist()) != set(contents) or any(
                archive.read(name) != data for name, data in contents.items()
            ):
                raise ValueError("Archive differs from source")
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)
    print(destination, len(contents), "entries verified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    version = json.loads((PACKS["behavior_pack_iml_fe"] / "manifest.json").read_bytes())["header"]["version"]
    default = ROOT / "mcstudio-test/current" / ("IML-library-%s.zip" % ".".join(map(str, version)))
    parser.add_argument("--output", type=Path, default=default)
    pack(parser.parse_args().output)
