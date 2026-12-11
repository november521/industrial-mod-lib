from mod.common.mod import Mod
import mod.server.extraServerApi as serverApi


@Mod.Binding(name="IMLTagExample", version="0.1.0")
class TagExample(object):
    @Mod.InitServer()
    def init_server(self):
        serverApi.RegisterSystem("iml_tag_example", "server", "IMLTagExample.probe.TagProbe")
