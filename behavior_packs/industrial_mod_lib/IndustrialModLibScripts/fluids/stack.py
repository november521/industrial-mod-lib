import json
import re

from IndustrialModLibScripts.energy import INTEGER_TYPES

try:
    STRING_TYPES = (basestring,)
except NameError:
    STRING_TYPES = (str,)

FLUID_ID = re.compile(r"[a-z0-9_.-]+:[a-z0-9_./-]+\Z")


def check_id(fluid_id):
    if not isinstance(fluid_id, STRING_TYPES):
        raise TypeError("Fluid IDs must be strings")
    if not FLUID_ID.match(fluid_id):
        raise ValueError("Fluid IDs must have a namespace and path")
    return fluid_id


def check_amount(amount):
    if isinstance(amount, bool) or not isinstance(amount, INTEGER_TYPES):
        raise TypeError("Fluid amounts and capacities must be integers")
    if amount < 0:
        raise ValueError("Fluid amounts and capacities must be nonnegative")
    return amount


class FluidStack(object):
    """A detached fluid ID, amount in mB, and optional persistent components."""

    def __init__(self, fluid_id=None, amount=0, components=None):
        check_amount(amount)
        if fluid_id is not None or amount:
            check_id(fluid_id)
        if components is not None and not isinstance(components, dict):
            raise TypeError("Fluid components must be a dictionary")
        self._fluid_id = fluid_id if amount else None
        self._amount = amount
        # JSON also preserves mixed lists when a stack is stored in Bedrock NBT.
        self._components = (json.dumps(components, allow_nan=False, sort_keys=True, separators=(",", ":"))
                            if amount and components else None)

    @property
    def fluid_id(self):
        return self._fluid_id

    @property
    def amount(self):
        return self._amount

    @property
    def components(self):
        return json.loads(self._components) if self._components else {}

    def copy_with_amount(self, amount):
        stack = FluidStack(self.fluid_id, amount)
        if amount:
            stack._components = self._components
        return stack

    def same_fluid_and_components(self, other):
        return self.fluid_id == other.fluid_id and self._components == other._components

    def to_record(self):
        if not self.amount:
            return {}
        record = {"fluid_id": self.fluid_id, "amount": self.amount}
        if self._components:
            record["components_json"] = self._components
        return record

    @classmethod
    def from_record(cls, record):
        if not record:
            return cls()
        components = json.loads(record["components_json"]) if "components_json" in record else record.get("components")
        return cls(record["fluid_id"], record["amount"], components)
