from collections import namedtuple

from IndustrialModLibScripts.fluids.stack import FluidStack


TransferResult = namedtuple("TransferResult", "moved remainder")


def try_fluid_transfer(source, target, request, simulate=False):
    """Negotiate in mB and compensate a short commit. The caller owns any remainder."""
    empty = FluidStack()
    if source is target:
        return TransferResult(empty, empty)
    offer = source.drain(request, simulate=True)
    while offer.amount:
        accepted = target.fill(offer, simulate=True)
        if accepted == offer.amount:
            break
        if accepted <= 0 or accepted > offer.amount:
            return TransferResult(empty, empty)
        smaller = source.drain(offer.copy_with_amount(accepted), simulate=True)
        if smaller.amount > accepted or (smaller.amount and not smaller.same_fluid_and_components(offer)):
            return TransferResult(empty, empty)
        offer = smaller
    if not offer.amount or simulate:
        return TransferResult(offer, empty)
    extracted = source.drain(offer)
    if not extracted.amount:
        return TransferResult(empty, empty)
    accepted = target.fill(extracted) if extracted.same_fluid_and_components(offer) else 0
    remainder = extracted.copy_with_amount(extracted.amount - accepted)
    if remainder.amount:
        returned = source.fill(remainder)
        remainder = remainder.copy_with_amount(remainder.amount - returned)
    return TransferResult(extracted.copy_with_amount(accepted), remainder)
