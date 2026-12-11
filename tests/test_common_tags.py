import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from common_tags.generate import OUTPUT, compile_registry, generate
from common_tags.mapping import map_member


class CommonTagTests(unittest.TestCase):
    def test_all_outputs_match_offline_inputs(self):
        generate(check=True)

    def test_stones_have_separate_item_and_block_definitions(self):
        expected = {"minecraft:" + s for s in
                    ("stone", "andesite", "diorite", "granite", "deepslate", "tuff")}
        for kind in ("item", "block"):
            definition = json.loads((OUTPUT / (kind + "__stones.json")).read_bytes())
            self.assertEqual((definition["type"], definition["identifier"]), (kind, "c:stones"))
            self.assertEqual(set(definition["items"]), expected)

    def test_ingots_include_iron_by_reference(self):
        definition = json.loads((OUTPUT / "item__ingots.json").read_bytes())
        self.assertIn("#c:ingots/iron", definition["items"])

    def test_java_nether_brick_is_an_item_material(self):
        self.assertEqual(map_member("item", "minecraft:nether_brick"), (("minecraft:netherbrick",), None))

    def test_dyed_bed_cannot_match_other_colors(self):
        entries = json.loads((OUTPUT / "item__dyed__red.json").read_bytes())["items"]
        self.assertNotIn("minecraft:bed", entries)
        self.assertNotIn("minecraft:banner", entries)
        self.assertIn("minecraft:red_wool", entries)

    def test_all_colors_can_match_a_shared_bedrock_id(self):
        from common_tags.mapping import COLORS
        groups = {"c:all_beds": ["minecraft:" + color + "_bed" for color in COLORS]}
        output, details = compile_registry("item", groups, map_member)
        self.assertEqual(output["item__all_beds.json"]["items"], ("minecraft:bed",))
        self.assertEqual(details["c:all_beds"]["status"], "mapped")

    def test_missing_optional_refs_and_empty_extension_points(self):
        tags = {"c:unfilled": [{"id": "#forge:missing", "required": False}],
                "c:parent": ["#c:unfilled"]}
        result, details = compile_registry("item", tags, map_member)
        self.assertEqual(result["item__parent.json"]["items"], ("#c:unfilled",))
        self.assertEqual(details["c:unfilled"]["absent_optional_references"], ["#forge:missing"])
        self.assertEqual(details["c:parent"]["status"], "empty")

    def test_missing_required_tag_and_cycles_are_errors(self):
        for tags in ({"c:a": ["#c:missing"]}, {"c:a": ["#c:b"], "c:b": ["#c:a"]}):
            with self.assertRaises(ValueError):
                compile_registry("block", tags, map_member)

    def test_java_dependency_expansion_and_inherited_mapping_loss(self):
        def resolve(kind, member):
            return ((), "No equivalent") if member == "minecraft:x" else ((member,), None)

        tags = {"minecraft:group": ["minecraft:x", "minecraft:stone"],
                "c:child": ["#minecraft:group", "minecraft:stone"], "c:parent": ["#c:child"]}
        result, details = compile_registry("block", tags, resolve)
        self.assertEqual(result["block__child.json"]["items"], ("minecraft:stone",))
        self.assertEqual(details["c:parent"]["status"], "partial")
        self.assertEqual(details["c:parent"]["affected_children"], ["c:child"])
