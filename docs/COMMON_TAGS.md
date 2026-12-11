# IML 公共标签

IML 0.2.0 提供 NeoForge 1.21.1 的公共物品和方块标签，使用网易行为包的 `netease_tags` 注册。包依赖版本为 `[0, 2, 0]`，已有能力接口使用 `api_version = 1`。工作台按物品标签选材，查询世界中的方块时使用方块标签。

## 为第三方材料接入配方

第三方行为包可以在 `netease_tags/iron_ingots.json` 中给自己的物品追加分类。

```json
{
  "type": "item",
  "identifier": "c:ingots/iron",
  "items": ["example:steelworks_iron_ingot"]
}
```

在工作台有序配方的 `key` 中使用 `"I": {"tag": "c:ingots/iron"}`。IML 的 `c:ingots` 包含 `#c:ingots/iron`，接受任意锭的配方使用 `"I": {"tag": "c:ingots"}`。如果玩法新增整个材料类别，例如 `c:dusts/grains_of_infinity`，由提供该材料的模组登记成员，并向 `c:dusts` 追加子标签引用。

项目提供独立的[跨包验收示例](../examples/tag_extension/README.md)。工作台和 ModSDK 都通过引擎读取合并后的标签。[网易标签格式与多模组合并规则](https://mc.163.com/dev/mcmanual/mc-dev/mcguide/20-玩法开发/15-自定义游戏内容/18-自定义标签.html)

## 数据来源与版本更新

本次输入对照得到 115 个方块标签、245 个物品标签，另有 75 个 Java 原版依赖标签参与展开。NeoForge 21.1.248 发行包中 358 份公共标签 JSON 与固定提交逐字节相同，另有两个仅在 Java 声明的物品扩展点。基岩版 ID 清单来自 Mojang `v1.21.130.3`。目标为支持 `netease_tags` 的网易客户端，本轮实机验收已通过，具体耗时未记录。[Mojang 固定版本注册表](https://github.com/Mojang/bedrock-samples/tree/v1.21.130.3/metadata/vanilladata_modules)

- `tools/common_tags/upstream.json` 保存 NeoForge 提交 `2ffbdab6d4ef41bce895fbeb14cca0795af239f0` 的公共标签及生成所需的 Java 原版标签依赖。物品和方块各有独立的命名空间索引，同名标签按注册表类型查找。
- `tools/common_tags/import_upstream.py` 对照 Java 声明和发行数据，并从固定版本资源中解析依赖。更新上游时需同时审阅新增、移除和仅声明的条目。[NeoForge 固定提交](https://github.com/neoforged/NeoForge/tree/2ffbdab6d4ef41bce895fbeb14cca0795af239f0)
- `tools/common_tags/mapping.py` 将每一项 Java 成员映射到目标版可表达的 ID。网易标签按物品或方块 ID 匹配，特定状态无法独立表示时，覆盖报告记录对应成员。整个变体组都在上游标签中时，可以使用共同的基岩版 ID。
- 本包保留公共父子标签关系。对依赖的 Java 原版标签按固定版本展开，记录缺失的可选兼容引用。其他模组可以直接向对应的公共标签贡献成员。
- [标签索引](common-tags-index.md) 按物品、方块及标签路径浏览，可直接打开行为包 JSON。索引随标签和报告一起生成，`--check` 会核对三者。
- [逐项覆盖报告](common-tags-coverage.json) 按类型列出标签、展开后的默认成员数与状态。`mapped` 表示成员完成映射，`empty` 表示默认空扩展点，`partial` 和 `unmapped` 分别表示部分或全部成员受到映射限制。`mapping_notes` 和 `affected_children` 用于定位原因，`covered_as_group` 记录整体映射。`source.audit` 在上游快照中单列仅声明的条目。

从上游归档重建输入时，分别运行 `python tools/common_tags/import_upstream.py <NeoForge提交归档.zip> <Java版1.21.1客户端.jar>` 和 `python tools/common_tags/import_bedrock.py <mojang-items.json> <mojang-blocks.json>`。两个导入器都会核对输入版本。源数据归属与固定来源见[来源说明](../tools/common_tags/SOURCES.md)。

在仓库根目录使用 Python 3.9 或更高版本运行以下命令。生成器和打包工具使用固定的离线输入。游戏进程直接加载生成的 JSON。

```sh
python -B -m tools.common_tags.generate
python -B -m tools.common_tags.generate --check
python -B -m unittest discover -s tests
python -B tools/package_iml.py
```

## MC Studio 验收

配套 ZIP 见[验收版本组合](TESTING.md#验收版本组合)。

1. 在测试世界启用 IML 0.2.0，检查 Pack Stack 版本和内容日志中的标签解析结果。分别查询物品与方块的 `c:stones`，应各有六种天然石材。检查默认空扩展点的注册情况。
2. 加入末影接口 0.4.45。用六种不同石材合成方块探测器，再换入一块圆石确认产物消失。虚空框架、基础电容、无限双金属齿轮和耶塔扳手各合成一次。
3. 加入跨包验收示例，检查测试铁锭能进入铁锭子标签和锭类父标签的配方。停用示例并重开世界后，再查询每个标签的成员。
4. 使用同一个测试世界副本、客户端版本和设备，分别记录加载 0.1.5 与 0.2.0 时从打开世界到脚本就绪的耗时，并记录标签查询耗时。首次启动与后续启动分开记录。
