from IndustrialModLibScripts.energy import INTEGER_TYPES
from IndustrialModLibScripts.fluids.cauldron_content import CAULDRON_BLOCKS, WATER_LEVELS, WATER, LAVA
from IndustrialModLibScripts.fluids.capability.handler import SingleTankHandler, drain_offer
from IndustrialModLibScripts.fluids.stack import FluidStack


WATER_DATA = "iml:cauldron_water_mb"


def nbt_value(tag):
    if isinstance(tag, dict):
        if "__value__" in tag:
            return tag["__value__"]
        if "type" in tag and "value" in tag:
            return tag["value"]
    return tag


class CauldronWrapper(SingleTankHandler):
    def __init__(self, info, states, dimension, position):
        self.info = info
        self.states = states
        self.dim = dimension
        self.pos = tuple(position)

    def get_tank_capacity(self, tank):
        self.check_tank(tank)
        return WATER_LEVELS[-1]

    def is_available(self):
        return self._contents() is not None

    def is_fluid_valid(self, tank, stack):
        self.check_tank(tank)
        return stack.fluid_id in (WATER, LAVA) and not stack.components

    def _contents(self):
        block = self.info.GetBlockNew(self.pos, self.dim)
        if not block or block["name"] not in CAULDRON_BLOCKS:
            return None
        states = self.states.GetBlockStates(self.pos, self.dim) or {}
        level = states.get("fill_level")
        liquid = states.get("cauldron_liquid")
        if level not in range(len(WATER_LEVELS)) or liquid not in ("water", "lava"):
            return None
        tags = nbt_value(self.info.GetBlockEntityData(self.dim, self.pos))
        if not isinstance(tags, dict) or not tags or "CustomColor" in tags:
            return None
        potion = nbt_value(tags.get("PotionId", -1))
        if potion != -1 or (liquid == "lava" and level not in (0, len(WATER_LEVELS) - 1)):
            return None
        amount = WATER_LEVELS[level]
        marker = self.info.GetBlockTileEntityCustomData(self.pos, WATER_DATA, self.dim)
        if (liquid == "water" and isinstance(marker, INTEGER_TYPES) and not isinstance(marker, bool)
                and level + 1 < len(WATER_LEVELS) and amount < marker < WATER_LEVELS[level + 1]):
            amount = marker
        return states, FluidStack("minecraft:" + liquid, amount), marker

    def get_fluid_in_tank(self, tank):
        self.check_tank(tank)
        contents = self._contents()
        return contents[1] if contents else FluidStack()

    def fill(self, stack, simulate=False):
        if not self.is_fluid_valid(0, stack):
            return 0
        contents = self._contents()
        if contents is None:
            return 0
        current = contents[1]
        if current.amount and not current.same_fluid_and_components(stack):
            return 0
        amount = min(stack.amount, WATER_LEVELS[-1] - current.amount)
        if not amount or (stack.fluid_id == LAVA and amount != WATER_LEVELS[-1]):
            return 0
        if simulate or self._write(contents, stack.fluid_id, current.amount + amount):
            return amount
        return 0

    def drain(self, request, simulate=False):
        contents = self._contents()
        current = contents[1] if contents else FluidStack()
        offer = drain_offer(current, request)
        if not offer.amount or (offer.fluid_id == LAVA and offer.amount != WATER_LEVELS[-1]):
            return FluidStack()
        if simulate or self._write(contents, offer.fluid_id, current.amount - offer.amount):
            return offer
        return FluidStack()

    def _write(self, contents, fluid_id, amount):
        states, _, previous = contents
        level = max(i for i, threshold in enumerate(WATER_LEVELS) if threshold <= amount)
        liquid = "lava" if fluid_id == LAVA and amount else "water"
        marker = amount if amount != WATER_LEVELS[level] else 0
        # Stage the fraction before changing the visible level. A rejected write
        # cannot consume fluid. Exact vanilla levels normally need no custom data.
        set_marker = self.info.SetBlockTileEntityCustomData
        if marker != (previous or 0) and not set_marker(self.pos, WATER_DATA, marker, self.dim):
            return False
        updated = dict(states, fill_level=level, cauldron_liquid=liquid)
        if updated == states:
            return True
        if self.states.SetBlockStates(self.pos, updated, self.dim):
            # A state change can recreate the block entity.
            if not marker or self.info.GetBlockTileEntityCustomData(self.pos, WATER_DATA, self.dim) == marker:
                return True
            if set_marker(self.pos, WATER_DATA, marker, self.dim):
                return True
            self.states.SetBlockStates(self.pos, states, self.dim)
        if previous or marker:
            set_marker(self.pos, WATER_DATA, previous or 0, self.dim)
        return False
