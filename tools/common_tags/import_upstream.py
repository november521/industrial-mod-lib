"""Rebuild the offline tag snapshot from the pinned upstream archives."""

import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
from zipfile import ZipFile


COMMIT = "2ffbdab6d4ef41bce895fbeb14cca0795af239f0"
CLIENT_SHA1 = "30c73b1c5da787909b2f73340419fdf13b9def88"
REGISTRIES = ("block", "item")
HERE = Path(__file__).resolve().parent


def read_tags(archive, prefix, tags):
    pattern = re.compile(re.escape(prefix) + r"data/([^/]+)/tags/(block|item)/(.+)\.json$")
    for name in archive.namelist():
        match = pattern.fullmatch(name)
        if not match:
            continue
        namespace, registry, path = match.groups()
        identifier = namespace + ":" + path
        definition = json.loads(archive.read(name))
        if set(definition) - {"replace", "values"}:
            raise ValueError("Unexpected tag fields in " + name)
        if definition.get("replace"):
            tags[registry][identifier] = []
        tags[registry].setdefault(identifier, []).extend(definition["values"])


def declared_common_tags(source):
    result = {kind: set() for kind in REGISTRIES}
    pattern = r"public static final TagKey<(Block|Item)> \w+\s*=\s*([^;]+);"
    for java_type, initializer in re.findall(pattern, source):
        if initializer.startswith("neoforgeTag("):
            continue
        literal = re.fullmatch(r'tag\("(.+)"\)', initializer)
        dye = re.fullmatch(r"DyeColor\.(\w+)\.getTag\(\)", initializer)
        if literal:
            path = literal.group(1)
        elif dye:
            # The 1.21.1 DyeColor patch implements getTag() as c:dyes/<name>.
            path = "dyes/" + dye.group(1).lower()
        else:
            raise ValueError("Unexpected public tag declaration: " + initializer)
        result[java_type.lower()].add("c:" + path)
    return result


def capture_closure(registry, tags, declarations):
    common = {name for name in tags if name.startswith("c:")}
    declared_only = sorted(declarations - common)
    closure = {}
    pending = sorted(common | declarations)
    while pending:
        name = pending.pop()
        if name in closure:
            continue
        values = tags.get(name, [])
        closure[name] = values
        for entry in values:
            identifier = entry if isinstance(entry, str) else entry["id"]
            if not identifier.startswith("#"):
                continue
            reference = identifier[1:]
            if ":" not in reference:
                reference = "minecraft:" + reference
            if reference in tags or reference in declarations:
                pending.append(reference)
            elif isinstance(entry, str) or entry.get("required", True):
                raise ValueError(f"{registry} {name} has missing dependency {reference}")
            # Missing optional references are preserved verbatim in values.
    audit = {
        "generated_common": len(common),
        "declared_common": len(declarations),
        "declaration_only": declared_only,
        "data_only": sorted(common - declarations),
        "dependencies": sorted(set(closure) - common - declarations),
    }
    return dict(sorted(closure.items())), audit


def import_snapshot(neoforge_zip, client_jar):
    if hashlib.sha1(client_jar.read_bytes()).hexdigest() != CLIENT_SHA1:
        raise ValueError("Expected Mojang's official Minecraft 1.21.1 client archive")
    tags = {kind: {} for kind in REGISTRIES}
    with ZipFile(client_jar) as vanilla:
        read_tags(vanilla, "", tags)
    with ZipFile(neoforge_zip) as neo:
        if neo.comment.decode() != COMMIT:
            raise ValueError("Expected the pinned GitHub source archive")
        prefix = f"NeoForge-{COMMIT}/"
        for root in ("src/main/resources/", "src/generated/resources/"):
            read_tags(neo, prefix + root, tags)
        source_path = "src/main/java/net/neoforged/neoforge/common/Tags.java"
        declarations = declared_common_tags(neo.read(prefix + source_path).decode())
    source = {"repository": "https://github.com/neoforged/NeoForge", "commit": COMMIT,
              "minecraft": "1.21.1", "minecraft_client_sha1": CLIENT_SHA1,
              "declarations": source_path, "audit": {}}
    result = {"source": source, "tags": {}}
    for registry in REGISTRIES:
        closure, audit = capture_closure(registry, tags[registry], declarations[registry])
        result["tags"][registry] = closure
        source["audit"][registry] = audit
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("neoforge_zip", type=Path)
    parser.add_argument("client_jar", type=Path)
    parser.add_argument("--output", type=Path, default=HERE / "upstream.json")
    args = parser.parse_args()
    data = import_snapshot(args.neoforge_zip, args.client_jar)
    args.output.write_bytes((json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode())
