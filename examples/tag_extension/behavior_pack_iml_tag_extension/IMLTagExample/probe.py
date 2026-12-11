import time
import mod.server.extraServerApi as serverApi


STONES = set("minecraft:" + name for name in
             ("andesite", "diorite", "granite", "deepslate", "stone", "tuff"))
IRON = {"minecraft:iron_ingot", "iml_tag_example:sample_iron_ingot"}
REPEATS = 10
CLOCK = getattr(time, "perf_counter", getattr(time, "clock", time.time))
ServerSystem = serverApi.GetServerSystemCls()


def check_membership(kind, tag, lookup, key, required, exact=False):
    try:
        start = CLOCK()
        rows = lookup(tag)
        first_ms = (CLOCK() - start) * 1000
        members = {row[key] for row in rows}
        start = CLOCK()
        for index in range(REPEATS):
            lookup(tag)
        mean_ms = (CLOCK() - start) * 1000 / REPEATS
        passed = required == members if exact else required.issubset(members)
        unexpected = sorted(members - required) if exact else []
        print("[IML tags] %s %s %s members=%d missing=%r unexpected=%r first_ms=%.3f repeat_mean_ms=%.3f"
              % ("PASS" if passed else "FAIL", kind, tag, len(members),
                 sorted(required - members), unexpected, first_ms, mean_ms))
    except Exception as error:
        print("[IML tags] ERROR %s %s %r" % (kind, tag, error))


class TagProbe(ServerSystem):
    def __init__(self, namespace, system_name):
        ServerSystem.__init__(self, namespace, system_name)
        self.engine = (serverApi.GetEngineNamespace(), serverApi.GetEngineSystemName())
        self.ran = False
        self.ListenForEvent(self.engine[0], self.engine[1], "LoadServerAddonScriptsAfter",
                            self, self.on_loaded)

    def on_loaded(self, args):
        if self.ran:
            return
        self.ran = True
        factory = serverApi.GetEngineCompFactory()
        level = serverApi.GetLevelId()
        item = factory.CreateItem(level)
        block = factory.CreateBlock(level)
        for kind, component, method, key, checks in (
                ("item", item, "LookupItemsByItemTag", "itemName", (
                    ("c:stones", STONES, True),
                    ("c:ingots/iron", IRON, False),
                    ("c:ingots", IRON, False),
                    ("c:ropes", set(), True))),
                ("block", block, "LookupBlocksByBlockTag", "blockName", (
                    ("c:stones", STONES, True),))):
            lookup = getattr(component, method, None)
            if lookup is None:
                print("[IML tags] ERROR missing SDK method %s" % method)
                continue
            for tag, required, exact in checks:
                check_membership(kind, tag, lookup, key, required, exact)

    def Destroy(self):
        self.UnListenForEvent(self.engine[0], self.engine[1], "LoadServerAddonScriptsAfter",
                              self, self.on_loaded)
