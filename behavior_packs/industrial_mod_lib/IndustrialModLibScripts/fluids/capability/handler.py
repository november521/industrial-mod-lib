from IndustrialModLibScripts.fluids.stack import FluidStack, check_amount


class IFluidHandler(object):
    """A face exposes zero or more tanks. Drain accepts a FluidStack or a maximum mB."""

    def get_tanks(self):
        raise NotImplementedError

    def get_fluid_in_tank(self, tank):
        raise NotImplementedError

    def get_tank_capacity(self, tank):
        raise NotImplementedError

    def is_fluid_valid(self, tank, stack):
        raise NotImplementedError

    def fill(self, stack, simulate=False):
        raise NotImplementedError

    def drain(self, request, simulate=False):
        raise NotImplementedError


class SingleTankHandler(IFluidHandler):
    def get_tanks(self):
        return 1

    def check_tank(self, tank):
        if check_amount(tank) != 0:
            raise IndexError("Unknown tank index")


def drain_offer(current, request):
    if isinstance(request, FluidStack):
        if not current.same_fluid_and_components(request):
            return FluidStack()
        limit = request.amount
    else:
        limit = check_amount(request)
    return current.copy_with_amount(min(limit, current.amount))
