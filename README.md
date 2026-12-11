# 工业模组通用前置库

Industrial Mod Lib（IML）是面向网易《我的世界》基岩版 ModSDK 的服务端前置库。不同玩法组件可以通过相同的接口注册和查询方块的 **FE、物品和流体**端口，并按方块面模拟或执行存取。

## 安装与接入

当前测试包为 **0.3.0**。新增多罐方块流体处理器、带组件的流体栈和原版炼药锅端口。前置行为包位于 `behavior_packs/industrial_mod_lib`，服务端入口为 `GetSystem("fe", "energy")`，接口版本为 `api_version = 1`。0.2.0 的公共标签已通过实机验收。[下载 IML 0.3.0](mcstudio-test/current/IML-library-0.3.0.zip)

- [第三方接入指南](docs/API.md)包含依赖清单、注册时机、版本检查以及三类端口的代码示例。
- [示例与游戏内操作](examples/README.md)包含独立的发电机示例及电池、储罐和导管示例。三个可导入的 ZIP 在[验收目录](mcstudio-test/acceptance)。
- [验收记录](docs/TESTING.md)列出已通过和待实测项目。[交接记录](docs/HANDOFF.md)说明本阶段成果及后续范围。

## 公共物品与方块标签

[标签索引](docs/common-tags-index.md) · [接入与生成说明](docs/COMMON_TAGS.md) · [逐项覆盖报告](docs/common-tags-coverage.json)

## 内置原版容器

普通箱、陷阱箱和 8 种铜箱共享同一个物品端口提供器。双箱在引擎确认配对后共享槽位标识。木桶和各色潜影盒也使用同一物品接口，潜影盒端口遵循原版的嵌套限制。末影箱保留原版玩家交互。

手动一对多和多对一用于验证端口互通。正式管网、多对多、过滤和调度归末影接口的管道组件。[首版规格](docs/PROJECT_SPEC.md) · [代码结构](docs/DEVELOPMENT.md)
