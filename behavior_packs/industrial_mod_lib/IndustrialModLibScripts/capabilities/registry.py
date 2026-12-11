class CapabilityRegistry(object):
    def __init__(self):
        self._providers = {}

    def register(self, identifier, capability, provider, fallback=False):
        if not callable(provider):
            raise TypeError("Capability provider must be callable")
        key = (identifier, capability, fallback)
        if key in self._providers:
            raise ValueError("Capability provider already registered: %r" % (key,))
        self._providers[key] = provider

    def get(self, identifier, capability, fallback=False):
        return self._providers.get((identifier, capability, fallback))

    def resolve(self, identifier, capability, dimension, position, face):
        for fallback in (False, True):
            provider = self.get(identifier, capability, fallback)
            if provider is not None:
                port = provider(dimension, position, face)
                if port is not None:
                    return port
        return None
