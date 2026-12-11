from IndustrialModLibScripts.fluids.capability.handler import IFluidHandler, SingleTankHandler, drain_offer
from IndustrialModLibScripts.fluids.stack import FluidStack, STRING_TYPES, check_amount, check_id


class FluidTank(SingleTankHandler):
    def __init__(self, resolve_data, key, capacity, allowed_fluids=None, can_fill=True, can_drain=True,
                 validator=None):
        self.resolve_data = resolve_data
        self.key = key
        self.capacity = check_amount(capacity)
        if isinstance(allowed_fluids, STRING_TYPES):
            raise TypeError("Allowed fluids must be an iterable of fluid IDs")
        self.allowed = None if allowed_fluids is None else frozenset(check_id(f) for f in allowed_fluids)
        self.can_fill = can_fill
        self.can_drain = can_drain
        if validator is not None and not callable(validator):
            raise TypeError("A tank validator must be callable")
        self.validator = validator

    def _read(self, data):
        if data is None:
            return FluidStack()
        try:
            record = data[self.key]
        except KeyError:
            return FluidStack()
        return FluidStack.from_record(record)

    def _write(self, data, stack):
        record = stack.to_record()
        data[self.key] = record
        return self._read(data).to_record() == record

    def get_fluid_in_tank(self, tank):
        self.check_tank(tank)
        return self._read(self.resolve_data())

    def get_tank_capacity(self, tank):
        self.check_tank(tank)
        return self.capacity

    def is_fluid_valid(self, tank, stack):
        self.check_tank(tank)
        return bool(stack.amount and (self.allowed is None or stack.fluid_id in self.allowed)
                    and (self.validator is None or self.validator(stack)))

    def fill(self, stack, simulate=False):
        if not self.can_fill or not self.is_fluid_valid(0, stack):
            return 0
        data = self.resolve_data()
        if data is None:
            return 0
        current = self._read(data)
        if current.amount and not current.same_fluid_and_components(stack):
            return 0
        filled = min(stack.amount, max(0, self.capacity - current.amount))
        if filled and not simulate and not self._write(data, stack.copy_with_amount(current.amount + filled)):
            return 0
        return filled

    def drain(self, request, simulate=False):
        data = self.resolve_data()
        current = self._read(data)
        drained = drain_offer(current, request)
        if not self.can_drain:
            return FluidStack()
        if drained.amount and not simulate:
            if not self._write(data, current.copy_with_amount(current.amount - drained.amount)):
                return FluidStack()
        return drained


class MultiTankHandler(IFluidHandler):
    """One face over ordered single tanks. A single drain returns one fluid variant."""

    def __init__(self, tanks):
        self.tanks = tuple(tanks)

    def get_tanks(self):
        return len(self.tanks)

    def get_fluid_in_tank(self, tank):
        return self.tanks[check_amount(tank)].get_fluid_in_tank(0)

    def get_tank_capacity(self, tank):
        return self.tanks[check_amount(tank)].get_tank_capacity(0)

    def is_fluid_valid(self, tank, stack):
        return self.tanks[check_amount(tank)].is_fluid_valid(0, stack)

    def fill(self, stack, simulate=False):
        remaining = stack.amount
        occupied, empty = [], []
        for tank in self.tanks:
            current = tank.get_fluid_in_tank(0)
            if not current.amount:
                empty.append(tank)
            elif current.same_fluid_and_components(stack):
                occupied.append(tank)
        for tank in occupied + empty:
            if not remaining:
                break
            remaining -= tank.fill(stack.copy_with_amount(remaining), simulate)
        return stack.amount - remaining

    def drain(self, request, simulate=False):
        variant = request if isinstance(request, FluidStack) else None
        limit = variant.amount if variant is not None else check_amount(request)
        total = 0
        for tank in self.tanks:
            remaining = limit - total
            if not remaining:
                break
            part = tank.drain(variant.copy_with_amount(remaining) if variant is not None else remaining, simulate)
            if part.amount:
                variant = part
                total += part.amount
        return variant.copy_with_amount(total) if total else FluidStack()
