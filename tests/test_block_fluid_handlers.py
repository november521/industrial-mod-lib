from copy import deepcopy
import unittest
from unittest.mock import patch

from test_capabilities import EnergySystem, Engine, api
from IndustrialModLibScripts.fluids import FluidStack, try_fluid_transfer
from IndustrialModLibScripts.fluids.cauldron_content import WATER, LAVA, WATER_LEVELS


A, B = (2, 65, 4), (3, 65, 4)
CAULDRON = "minecraft:cauldron"
MACHINE = "example:machine"


class World(Engine):
    def __init__(self):
        self.cells = {}
        self.writes = []
        self.fail_states = False
        self.fail_custom = False
        self.recreate = False

    def place(self, pos, block=CAULDRON, level=0, liquid="water", dimension=0):
        self.cells[dimension, pos] = dict(block=block, states=dict(cauldron_liquid=liquid, fill_level=level),
                                          data={"PotionId": {"__value__": -1}}, custom={})
        return self.cells[dimension, pos]

    def GetBlockNew(self, pos, dim):
        cell = self.cells.get((dim, pos))
        return {"name": cell["block"]} if cell else None

    def GetBlockStates(self, pos, dim):
        return dict(self.cells[dim, pos]["states"])

    def SetBlockStates(self, pos, states, dim):
        self.writes.append(("states", dim, pos))
        if self.fail_states:
            return False
        self.cells[dim, pos]["states"] = dict(states)
        if self.recreate:
            self.cells[dim, pos]["custom"].clear()
        return True

    def GetBlockEntityData(self, dim, pos):
        return self.cells[dim, pos]["data"]

    def GetBlockTileEntityCustomData(self, pos, key, dim):
        return deepcopy(self.cells[dim, pos]["custom"].get(key))

    def SetBlockTileEntityCustomData(self, pos, key, value, dim):
        self.writes.append(("marker", dim, pos))
        if self.fail_custom:
            return False
        self.cells[dim, pos]["custom"][key] = deepcopy(value)
        return True


class HandlerTests(unittest.TestCase):
    def setUp(self):
        self.world = World()
        self.system = self.start()

    def start(self):
        with patch.object(api, "GetEngineCompFactory", return_value=self.world):
            return EnergySystem("fe", "energy")

    def port(self, pos, face="up", dim=0):
        return self.system.get_block_fluid_handler(dim, pos, face)

    def test_two_level_pot_drains_into_empty_in_two_normal_pipe_transfers(self):
        self.world.place(A, level=2)
        self.world.place(B)
        for expected, totals in ((200, (133, 200)), (133, (0, 333)), (0, (0, 333))):
            source, target = self.port(A), self.port(B, "north")
            before = deepcopy(self.world.cells)
            preview = self.system.try_fluid_transfer(source, target, 200, simulate=True)
            self.assertEqual((preview.moved.amount, preview.remainder.amount), (expected, 0))
            self.assertEqual(self.world.cells, before)
            moved, remainder = self.system.try_fluid_transfer(source, target, 200)
            self.assertEqual((moved.amount, remainder.amount), (expected, 0))
            self.system = self.start()
            self.assertEqual(tuple(self.port(p).get_fluid_in_tank(0).amount for p in (A, B)), totals)
        self.assertEqual([self.world.cells[0, p]["states"]["fill_level"] for p in (A, B)], [0, 2])

    def test_every_pair_of_vanilla_water_levels_conserves_the_exact_amount(self):
        for a, first in enumerate(WATER_LEVELS):
            for b, second in enumerate(WATER_LEVELS):
                with self.subTest(source=a, target=b):
                    self.world.place(A, level=a)
                    self.world.place(B, level=b)
                    source, target = self.port(A), self.port(B)
                    for _ in range(6):
                        result = try_fluid_transfer(source, target, FluidStack(WATER, 200))
                        self.assertLessEqual(result.moved.amount, 200)
                        self.assertEqual(result.remainder.amount, 0)
                    moved = min(first, 1000 - second)
                    self.assertEqual((source.get_fluid_in_tank(0).amount, target.get_fluid_in_tank(0).amount),
                                     (first - moved, second + moved))

    def test_water_small_writes_native_edits_new_tile_and_dimensions(self):
        cell = self.world.place(A)
        self.world.place(A, level=3, dimension=1)
        port = self.port(A, "south")
        self.assertEqual(port.get_tanks(), 1)
        self.assertEqual(port.get_tank_capacity(0), 1000)
        self.assertEqual(port.fill(FluidStack(WATER, 5), True), 5)
        self.assertEqual(self.world.writes, [])
        self.assertEqual(port.fill(FluidStack(WATER, 5)), 5)
        self.assertEqual(self.port(A, dim=1).get_fluid_in_tank(0).amount, 500)
        self.assertEqual(self.start().get_block_fluid_handler(0, A, "west").drain(1).amount, 1)
        cell["states"]["fill_level"] = 4
        self.assertEqual(port.get_fluid_in_tank(0).amount, 667)
        self.world.cells.pop((0, A))
        self.assertIsNone(self.port(A))
        self.assertEqual(port.drain(1000).amount, 0)
        self.world.place(A)
        self.assertEqual(self.port(A).get_fluid_in_tank(0).amount, 0)

    def test_vanilla_lava_plain_water_only_and_all_faces_use_the_same_tank(self):
        cell = self.world.place(A, block="minecraft:lava_cauldron")
        face = self.port(A, "west")
        for side in ("up", "down", "north", "south", "west", "east"):
            self.assertIsNotNone(self.port(A, side))
        self.assertFalse(face.is_fluid_valid(0, FluidStack("mod:oil", 1)))
        self.assertFalse(face.is_fluid_valid(0, FluidStack(WATER, 1000, {"mod:dye": 4})))
        self.assertEqual(face.fill(FluidStack(LAVA, 999)), 0)
        self.assertEqual(face.fill(FluidStack(LAVA, 1000), True), 1000)
        self.assertFalse(self.world.writes)
        self.assertEqual(face.fill(FluidStack(LAVA, 1000)), 1000)
        old = self.system.get_block_capability(0, A, "east", "fluid")
        self.assertEqual(old.get_fluid(), (LAVA, 1000))
        self.assertEqual(face.drain(999).amount, 0)
        self.assertEqual(old.drain(LAVA, 1000), 1000)
        self.assertEqual(cell["states"], {"cauldron_liquid": "water", "fill_level": 0})
        for states, tags in (({"fill_level": 2, "cauldron_liquid": "water"}, {"CustomColor": 0}),
                             ({"fill_level": 2, "cauldron_liquid": "water"}, {"PotionId": {"__value__": 13}}),
                             ({"fill_level": 6, "cauldron_liquid": "powder_snow"}, {"PotionId": -1}),
                             ({"fill_level": 1, "cauldron_liquid": "lava"}, {"PotionId": -1}),
                             ({}, {"PotionId": -1}), ({"fill_level": 4, "cauldron_liquid": "water"}, None)):
            cell.update(states=states, data=tags)
            before = deepcopy(cell)
            self.assertIsNone(self.port(A))
            self.assertEqual(face.fill(FluidStack(WATER, 1000)), 0)
            self.assertEqual(face.drain(1000).amount, 0)
            self.assertEqual(cell, before)

    def test_failed_marker_and_state_writes_do_not_spend_fluid(self):
        cell = self.world.place(A, level=2)
        source = self.port(A)
        self.world.place(B)
        target = self.port(B)
        self.world.fail_custom = True
        self.assertEqual(try_fluid_transfer(source, target, 200).moved.amount, 0)
        self.assertEqual(source.get_fluid_in_tank(0).amount, 333)
        self.world.fail_custom = False
        self.assertEqual(source.fill(FluidStack(WATER, 10)), 10)
        old_marker = deepcopy(cell["custom"])
        self.world.fail_states = True
        self.assertEqual(source.drain(200).amount, 0)
        self.assertEqual(cell["custom"], old_marker)
        self.assertEqual(source.get_fluid_in_tank(0).amount, 343)
        self.world.fail_states = False
        self.world.recreate = True
        self.assertEqual(try_fluid_transfer(source, target, 200).moved.amount, 200)
        self.assertEqual((source.get_fluid_in_tank(0).amount, target.get_fluid_in_tank(0).amount), (143, 200))

    def test_multitank_caps_side_permissions_components_and_old_world_records(self):
        cell = self.world.place(A, block=MACHINE)
        cell["data"] = {"red": {"fluid_id": WATER, "amount": 10}}

        def provider(dim, pos, face):
            if face not in ("up", "down"):
                return None
            specs = [dict(key=key, capacity=100, allowed_fluids=(WATER,) if key == "red" else None,
                          can_fill=face == "up", can_drain=face == "down") for key in ("red", "blue", "green")]
            return self.system.create_block_fluid_handler(dim, pos, specs)

        self.system.register_block_fluid_handler(MACHINE, provider)
        source, inlet = self.port(A, "down"), self.port(A)
        self.assertIsNone(self.port(A, "east"))
        self.assertEqual(source.get_tanks(), 3)
        self.assertEqual(source.get_tank_capacity(2), 100)
        self.assertTrue(source.is_fluid_valid(0, FluidStack(WATER, 1)))
        self.assertFalse(inlet.is_fluid_valid(0, FluidStack(LAVA, 1)))
        self.assertTrue(inlet.is_fluid_valid(1, FluidStack(LAVA, 1)))
        components = {"test:mixture": ["dye", 2, {"flags": [True]}]}
        stack = self.system.create_fluid_stack(WATER, 160, components)
        components["test:mixture"][0] = "changed"
        preview = deepcopy(cell["data"])
        self.assertEqual(inlet.fill(stack, True), 160)
        self.assertEqual(cell["data"], preview)
        self.assertEqual(inlet.fill(stack), 160)
        self.assertEqual(source.fill(stack), 0)
        self.assertEqual(inlet.drain(100).amount, 0)
        self.assertEqual(source.get_fluid_in_tank(1).amount, 100)
        held = source.get_fluid_in_tank(1).components
        held.clear()
        self.assertEqual(source.drain(50, True).amount, 10)
        self.assertEqual(source.drain(FluidStack(WATER, 100)).amount, 10)
        self.assertEqual(source.drain(FluidStack(WATER, 100)).amount, 0)
        old = self.system.get_block_capability(0, A, "down", "fluid")
        self.assertIsNone(old.get_fluid())
        self.assertEqual(old.drain(WATER, 500), 0)
        drained = source.drain(145)
        self.assertEqual((drained.amount, drained.components), (145, stack.components))
        self.assertEqual(source.get_fluid_in_tank(2).amount, 15)
        self.assertEqual(inlet.fill(stack.copy_with_amount(30)), 30)
        self.assertEqual(source.get_fluid_in_tank(1).amount, 0)
        self.assertEqual(source.get_fluid_in_tank(2).amount, 45)
        self.assertEqual(self.port(A, "down").drain(stack).amount, 45)
        with self.assertRaises(IndexError):
            inlet.get_fluid_in_tank(3)
        with self.assertRaises(ValueError):
            self.system.create_block_fluid_handler(0, A, [dict(key="dup", capacity=10)] * 2)

    def test_rejected_native_tank_assignment_reports_no_transfer(self):
        class RejectingData(dict):
            def __setitem__(self, key, value):
                pass

        cell = self.world.place(A, block=MACHINE)
        cell["data"] = RejectingData(tank={"fluid_id": WATER, "amount": 15})
        handler = self.system.create_block_fluid_handler(0, A, [dict(key="tank", capacity=100)])
        self.assertEqual(handler.fill(FluidStack(WATER, 20), True), 20)
        self.assertEqual(handler.fill(FluidStack(WATER, 20)), 0)
        self.assertEqual(handler.drain(12).amount, 0)
        self.assertEqual(handler.get_fluid_in_tank(0).amount, 15)

    def test_legacy_cauldron_provider_wins_on_its_face_and_other_faces_use_vanilla(self):
        self.world.place(A, level=3)
        class Port:
            def get_fluid(self):
                return "example:oil", 60
            def get_capacity(self):
                return 80
            def fill(self, fluid, amount, simulate=False):
                return 0
            def drain(self, fluid, amount, simulate=False):
                return min(60, amount) if fluid == "example:oil" else 0
        custom = Port()
        self.system.register_block_capability(CAULDRON, "fluid",
                                              lambda dim, pos, face: custom if face == "east" else None)
        self.assertIs(self.system.get_block_capability(0, A, "east", "fluid"), custom)
        east = self.port(A, "east")
        self.assertEqual(east.get_tank_capacity(0), 80)
        self.assertEqual((east.drain(70, True).fluid_id, east.drain(70, True).amount), ("example:oil", 60))
        self.assertEqual(east.drain(FluidStack("example:oil", 20, {"grade": 1}), True).amount, 0)
        self.assertEqual(self.port(A, "west").get_fluid_in_tank(0).amount, 500)
        with self.assertRaises(ValueError):
            self.system.register_block_fluid_handler(CAULDRON, lambda *args: None)

    def test_component_validator_and_typed_identity(self):
        self.world.place(A, block=MACHINE)
        tank = self.system.create_block_fluid_handler(0, A, [
            dict(key="solution", capacity=100, validator=lambda s: "grade" in s.components)])
        self.assertFalse(tank.is_fluid_valid(0, FluidStack(WATER, 20)))
        self.assertEqual(tank.fill(FluidStack(WATER, 20)), 0)
        self.assertEqual(tank.fill(FluidStack(WATER, 20, {"grade": True})), 20)
        self.assertEqual(tank.fill(FluidStack(WATER, 30, {"grade": 1})), 0)
        self.assertEqual(tank.drain(FluidStack(WATER, 20, {"grade": 1})).amount, 0)
        self.assertEqual(try_fluid_transfer(tank, tank, 20).moved.amount, 0)
        self.assertEqual(tank.drain(20).components, {"grade": True})
