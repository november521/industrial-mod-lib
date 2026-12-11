import mod.server.extraServerApi as serverApi

from IndustrialModLibScripts.capabilities.registry import CapabilityRegistry
from IndustrialModLibScripts.energy import EnergyStorage
from IndustrialModLibScripts.fluids import FluidStack, try_fluid_transfer
from IndustrialModLibScripts.fluids.cauldron_content import register_capabilities as register_cauldrons
from IndustrialModLibScripts.fluids.capability.templates.tank import FluidTank, MultiTankHandler
from IndustrialModLibScripts.fluids.capability.wrappers.legacy import LegacyPort, as_handler
from IndustrialModLibScripts.items import ItemPort
from IndustrialModLibScripts.vanilla.chest import CHEST_IDS, open_chest
from IndustrialModLibScripts.vanilla.container import (
    SINGLE_CONTAINERS, item_stack_limit, open_single_container)


ServerSystem = serverApi.GetServerSystemCls()
FACES = ("down", "up", "north", "south", "west", "east")


class EnergySystem(ServerSystem):
    api_version = 1

    def __init__(self, namespace, system_name):
        ServerSystem.__init__(self, namespace, system_name)
        self._registry = CapabilityRegistry()
        factory = serverApi.GetEngineCompFactory()
        level_id = serverApi.GetLevelId()
        self._block_info = factory.CreateBlockInfo(level_id)
        self._block_entities = factory.CreateBlockEntityData(level_id)
        self._items = factory.CreateItem(level_id)
        for identifier in CHEST_IDS:
            self.register_block_capability(identifier, "item", self._chest_port)
        for identifier in SINGLE_CONTAINERS:
            self.register_block_capability(identifier, "item", self._single_container_port)
        register_cauldrons(self._registry, self._block_info, factory.CreateBlockState(level_id))

    def _chest_port(self, dimension, position, face):
        return open_chest(self._block_info, self._items, dimension, position)

    def _single_container_port(self, dimension, position, face):
        return open_single_container(self._block_info, self._items, dimension, position)

    def register_block(self, identifier, provider):
        """Register a callable taking (dimension, position, face)."""
        self.register_block_capability(identifier, "energy", provider)

    def register_block_capability(self, identifier, capability, provider):
        self._registry.register(identifier, capability, provider)

    create_fluid_stack = staticmethod(FluidStack)
    try_fluid_transfer = staticmethod(try_fluid_transfer)

    def register_block_fluid_handler(self, identifier, provider):
        self.register_block_capability(identifier, "fluid", provider)

    def get_block_fluid_handler(self, dimension, position, face):
        return as_handler(self._resolve_block_capability(dimension, position, face, "fluid"))

    def get_block_energy(self, dimension, position, face):
        """Resolve the current port at a block face, or return None."""
        return self.get_block_capability(dimension, position, face, "energy")

    def get_block_capability(self, dimension, position, face, capability):
        port = self._resolve_block_capability(dimension, position, face, capability)
        if capability == "fluid" and hasattr(port, "get_tanks"):
            return LegacyPort(port)
        return port

    def _resolve_block_capability(self, dimension, position, face, capability):
        if face not in FACES:
            raise ValueError("Unknown block face: " + str(face))
        block = self._block_info.GetBlockNew(position, dimension)
        if not block:
            return None
        return self._registry.resolve(block["name"], capability, dimension, position, face)

    def create_storage(self, capacity, max_receive, max_extract, data=None,
                       key="fe:energy"):
        return EnergyStorage(capacity, max_receive, max_extract, data, key)

    def create_block_storage(self, dimension, position, capacity,
                             max_receive, max_extract, key="fe:energy"):
        """Resolve persistent storage for a loaded custom block entity."""
        data = self._block_entities.GetBlockEntityData(dimension, position)
        if data is None:
            return None
        return EnergyStorage(capacity, max_receive, max_extract, data, key)

    def create_block_item_port(self, dimension, position, key, slot_limits,
                               item_limit, insert_slots, extract_slots):
        """Build a face view. A None item_limit uses the SDK's item stack limits."""
        position = tuple(position)
        state = self._block_info.GetBlockNew(position, dimension)
        if not state:
            return None
        state = dict(state)

        def resolve_data():
            if self._block_info.GetBlockNew(position, dimension) != state:
                return None
            return self._block_entities.GetBlockEntityData(dimension, position)

        if resolve_data() is None:
            return None
        if item_limit is None:
            item_limit = lambda stack: item_stack_limit(self._items, stack)
        return ItemPort(resolve_data, (dimension, position, key), slot_limits,
                        item_limit, insert_slots, extract_slots, key + ":")

    def create_block_fluid_port(self, dimension, position, key, capacity,
                                allowed_fluids=None, can_fill=True, can_drain=True):
        tank = dict(key=key, capacity=capacity, allowed_fluids=allowed_fluids,
                    can_fill=can_fill, can_drain=can_drain)
        handler = self.create_block_fluid_handler(dimension, position, [tank])
        return LegacyPort(handler) if handler is not None else None

    def create_block_fluid_handler(self, dimension, position, tanks):
        """Build a sided handler over named, persistent tanks on one block entity."""
        position = tuple(position)
        state = self._block_info.GetBlockNew(position, dimension)
        if not state:
            return None
        state = dict(state)

        def resolve_data():
            if not state:
                return None
            if self._block_info.GetBlockNew(position, dimension) != state:
                state.clear()
                return None
            data = self._block_entities.GetBlockEntityData(dimension, position)
            if data is None:
                state.clear()
            return data

        if resolve_data() is None:
            return None
        tanks = [FluidTank(resolve_data, **spec) for spec in tanks]
        if len(set(tank.key for tank in tanks)) != len(tanks):
            raise ValueError("A face cannot expose the same tank twice")
        return tanks[0] if len(tanks) == 1 else MultiTankHandler(tanks)
