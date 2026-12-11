"""Extract the registry IDs from the official bedrock-samples vanilla metadata."""
import argparse
import hashlib
import json
from pathlib import Path


PINNED_IDS = {
    "item": "bd9322f79e0a1504aaa0f8eecf598b66fcbf252d0f0c97fa5221b4451ab59f92",
    "block": "3ac43abce36e27e0e1ce2566a281c6984733fe8b0b34a70017526fef77960266",
}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("items", type=Path, help="mojang-items.json from the pinned sample version")
    parser.add_argument("blocks", type=Path, help="mojang-blocks.json from the same version")
    args = parser.parse_args()
    catalog = {"version": "v1.21.130.3"}
    for key, path in (("item", args.items), ("block", args.blocks)):
        data = json.loads(path.read_bytes())
        ids = sorted(entry["name"] for entry in data["data_items"])
        digest = hashlib.sha256(json.dumps(ids, separators=(",", ":")).encode()).hexdigest()
        if data["vanilla_data_type"] != key or digest != PINNED_IDS[key]:
            raise ValueError("Expected Mojang v1.21.130.3 " + key + " registry")
        catalog[key] = sorted(set(ids))
    output = Path(__file__).with_name("bedrock_ids.json")
    output.write_bytes((json.dumps(catalog, indent=2) + "\n").encode())
