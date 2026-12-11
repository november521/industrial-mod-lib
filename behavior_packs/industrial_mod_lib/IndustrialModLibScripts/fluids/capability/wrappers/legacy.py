from IndustrialModLibScripts.fluids.capability.handler import SingleTankHandler, drain_offer
from IndustrialModLibScripts.fluids.capability.templates.tank import FluidTank
from IndustrialModLibScripts.fluids.stack import FluidStack, check_id


class LegacyPort(object):
    """Expose plain fluids through the original v1 (ID, amount) interface."""

    def __init__(self, handler):
        self.handler = handler

    def get_capacity(self):
        return sum(self.handler.get_tank_capacity(i) for i in range(self.handler.get_tanks()))

    def get_fluid(self):
        for i in range(self.handler.get_tanks()):
            stack = self.handler.get_fluid_in_tank(i)
            if stack.amount and not stack.components:
                return stack.fluid_id, stack.amount
        return None

    def fill(self, fluid_id, amount, simulate=False):
        return self.handler.fill(FluidStack(check_id(fluid_id), amount), simulate)

    def drain(self, fluid_id, amount, simulate=False):
        return self.handler.drain(FluidStack(check_id(fluid_id), amount), simulate).amount


class FluidPort(LegacyPort):
    def __init__(self, resolve_data, key, capacity, allowed_fluids=None, can_fill=True, can_drain=True):
        LegacyPort.__init__(self, FluidTank(resolve_data, key, capacity, allowed_fluids, can_fill, can_drain))


class LegacyHandler(SingleTankHandler):
    def __init__(self, port):
        self.port = port

    def get_fluid_in_tank(self, tank):
        self.check_tank(tank)
        value = self.port.get_fluid()
        return FluidStack(*value) if value else FluidStack()

    def get_tank_capacity(self, tank):
        self.check_tank(tank)
        return self.port.get_capacity()

    def is_fluid_valid(self, tank, stack):
        self.check_tank(tank)
        return bool(stack.amount and not stack.components)

    def fill(self, stack, simulate=False):
        if not self.is_fluid_valid(0, stack):
            return 0
        return self.port.fill(stack.fluid_id, stack.amount, simulate)

    def drain(self, request, simulate=False):
        stack = drain_offer(self.get_fluid_in_tank(0), request)
        if stack.amount:
            amount = self.port.drain(stack.fluid_id, stack.amount, simulate)
            return stack.copy_with_amount(amount)
        return stack


def as_handler(port):
    if port is None or hasattr(port, "get_tanks"):
        return port
    if isinstance(port, LegacyPort):
        return port.handler
    return LegacyHandler(port)
