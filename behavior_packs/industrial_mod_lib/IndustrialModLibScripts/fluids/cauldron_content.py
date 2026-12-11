"""Native Bedrock cauldron contents and registration, corresponding to CauldronFluidContent."""

CAULDRON_BLOCKS = ("minecraft:cauldron", "minecraft:lava_cauldron")
WATER = "minecraft:water"
LAVA = "minecraft:lava"
WATER_LEVELS = (0, 167, 333, 500, 667, 833, 1000)


def register_capabilities(registry, info, states):
    from IndustrialModLibScripts.fluids.capability.wrappers.cauldron import CauldronWrapper

    def provider(dimension, position, face):
        wrapper = CauldronWrapper(info, states, dimension, position)
        return wrapper if wrapper.is_available() else None

    for block in CAULDRON_BLOCKS:
        registry.register(block, "fluid", provider, fallback=True)
