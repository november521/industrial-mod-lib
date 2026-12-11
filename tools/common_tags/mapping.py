"""Map upstream registry members without widening individual state/color filters."""
import json
from pathlib import Path


_catalog = json.loads(Path(__file__).with_name("bedrock_ids.json").read_bytes())
TARGET = {kind: frozenset(_catalog[kind]) for kind in ("block", "item")}
ALIASES = {
    "chain": "iron_chain",
    "jack_o_lantern": "lit_pumpkin",
    "light_gray_glazed_terracotta": "silver_glazed_terracotta",
    "nether_quartz_ore": "quartz_ore",
    "oak_fence_gate": "fence_gate",
    "slime_block": "slime",
    "stonecutter": "stonecutter_block",
}
ITEM_ALIASES = {
    "flowering_azalea_leaves": "azalea_leaves_flowered",
    "melon": "melon_block",
    "nether_brick": "netherbrick",  # The same-name Bedrock ID is the building block.
    "shulker_box": "undyed_shulker_box",
}

COLORS = ("white", "orange", "magenta", "light_blue", "yellow", "lime", "pink",
          "gray", "light_gray", "cyan", "purple", "blue", "brown", "green", "red", "black")


def vanilla(names):
    return frozenset("minecraft:" + name for name in names)


def variant_families(kind):
    groups = {"bed": vanilla(c + "_bed" for c in COLORS)}
    banners = vanilla(c + "_banner" for c in COLORS)
    if kind == "item":
        groups["banner"] = banners
    else:
        groups["standing_banner"] = banners
        groups["wall_banner"] = vanilla(c + "_wall_banner" for c in COLORS)
        groups["cauldron"] = vanilla(("cauldron", "water_cauldron", "lava_cauldron", "powder_snow_cauldron"))
        for floor in ("skeleton_skull", "wither_skeleton_skull", "player_head", "zombie_head",
                      "creeper_head", "piglin_head", "dragon_head"):
            prefix, suffix = floor.rsplit("_", 1)
            groups[floor] = vanilla((floor, prefix + "_wall_" + suffix))
    return {"minecraft:" + target: members for target, members in groups.items()}


FAMILIES = {kind: variant_families(kind) for kind in TARGET}
VARIANTS = {kind: {member: target for target, members in groups.items() for member in members}
            for kind, groups in FAMILIES.items()}


def map_member(kind, java_id):
    """Return target identifiers and any explanation of a mapping loss."""
    if java_id in VARIANTS[kind]:
        return (), "基岩版 %s 共用该 ID，单独匹配此 Java 变体会扩大成员范围" % VARIANTS[kind][java_id]
    namespace, name = java_id.split(":", 1)
    target = java_id
    if namespace == "minecraft":
        alias = ALIASES.get(name, name)
        if kind == "item":
            alias = ITEM_ALIASES.get(name, alias)
        target = "minecraft:" + alias
    if target not in TARGET[kind]:
        return (), "目标版本的%s注册表缺少已确认的对应 ID" % ("物品" if kind == "item" else "方块")
    mapped = [target]
    if kind == "block":
        # Java stores these variants as states; Bedrock uses distinct placed blocks.
        if name in ("furnace", "blast_furnace", "smoker", "redstone_ore", "deepslate_redstone_ore"):
            mapped.append("minecraft:lit_" + name)
        if name.endswith("_slab"):
            double = target[:-5] + "_double_slab"
            if double in TARGET[kind]:
                mapped.append(double)
    if not set(mapped) <= TARGET[kind]:
        raise ValueError("Invalid target mapping for " + java_id)
    return tuple(mapped), None


def extra_group_members(kind, java_ids):
    targets = []
    covered = set()
    for target, group in FAMILIES[kind].items():
        if group <= java_ids:
            if target not in TARGET[kind]:
                raise ValueError("Unknown target variant family: " + target)
            targets.append(target)
            covered.update(group)
    return tuple(sorted(targets)), covered
