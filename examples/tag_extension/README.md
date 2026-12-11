# 公共标签跨组件验收

在 MC Studio 世界副本中启用 IML 0.2.0 和本示例。测末影接口配方时再启用末影接口 0.4.45。独立示例只向物品标签 `c:ingots/iron` 追加 `iml_tag_example:sample_iron_ingot`，由 IML 提供父标签与子标签间的引用。

组件加载完成后，本示例自动向服务端日志写入五条以 `[IML tags]` 开头的查询结果。只启用上述组件时，预期物品和方块两类 `c:stones` 均为六个成员，`c:ingots/iron` 和 `c:ingots` 都包含原版铁锭与测试铁锭，`c:ropes` 的成员列表为空。空列表只能确认当前可见成员数为零，标签定义是否装入包体由离线检查核实。每条结果包含首次查询耗时和随后十次查询的平均耗时（毫秒）。实际数值以同一设备和世界的日志为准。额外添加石材或绳索的组件会改变这两个精确成员检查的结果。

1. 在工作台的同一行从左到右放一张纸和一个原版铁锭，应得到名称为“测试铁锭”的物品。也可以运行 `/give @s iml_tag_example:sample_iron_ingot 8`。
2. 用测试铁锭替换上一步的原版铁锭，输出仍应出现。这张配方只读取父标签 `c:ingots`。测试铁锭作为原料可被消耗。
3. 合成末影接口的无限双金属齿轮。中央放无限粉、四角放铁粒，四边混放原版铁锭和测试铁锭。四边都改用测试铁锭也应能合成。
4. 在服务端脚本调试环境运行下列查询，两次结果都应为 `True`。

```python
import mod.server.extraServerApi as serverApi
items = serverApi.GetEngineCompFactory().CreateItem(serverApi.GetLevelId())
for tag in ("c:ingots/iron", "c:ingots"):
    print(tag, any(entry["itemName"] == "iml_tag_example:sample_iron_ingot"
                   for entry in items.LookupItemsByItemTag(tag)))
```

5. 停用测试附加包并重新进入世界。再次查询，两个结果都应为 `False`。原版铁锭仍可合成末影接口的齿轮。
