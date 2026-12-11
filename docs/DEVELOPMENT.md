# Industrial Mod Lib 开发文档

IML 面向网易《我的世界》基岩版 ModSDK。公开接口、测试场景及详细状态见[接入指南](API.md)和[验收记录](TESTING.md)。

## 当前文件结构

```text
.
├── README.md
├── docs/
│   ├── API.md               # 第三方依赖、注册、查询和端口约定
│   ├── PROJECT_SPEC.md      # 首版交付边界
│   ├── TESTING.md           # 验收结果与待实测场景
│   ├── MCSTUDIO.md          # 导入、打包与日志排查
│   └── HANDOFF.md           # 阶段成果与维护交接
├── behavior_packs/industrial_mod_lib/
│   ├── netease_tags/        # 生成的原生物品与方块标签
│   ├── manifest.json
│   └── IndustrialModLibScripts/
│       ├── modMain.py       # 注册 fe / energy 服务
│       ├── server.py        # 公共入口和 ModSDK 组件接入
│       ├── capabilities/registry.py
│       ├── energy.py
│       ├── items.py
│       ├── fluids/
│       │   ├── stack.py             # FluidStack 的 ID、mB 和组件
│       │   ├── capability/handler.py # IFluidHandler 的按面多罐接口
│       │   ├── capability/templates/tank.py  # 单罐存储与多罐组合
│       │   ├── capability/wrappers/         # 炼药锅与旧版端口适配
│       │   ├── cauldron_content.py          # 原版锅的注册与原生水位
│       │   └── util.py                      # 双端模拟、交付与退还
│       └── vanilla/
│           ├── chest.py    # 箱子名单及单双箱配对
│           └── container.py # 通用原版槽位读写、物品数据与限制
├── resource_packs/industrial_mod_lib/ # MC Studio 配套资源包清单
├── tools/
│   ├── common_tags/        # 上游快照、注册名映射、导入与生成
│   └── package_iml.py      # 校验生成结果并打包
├── examples/
│   ├── tag_extension/      # 第三方材料跨包验收
│   ├── source/             # 发电机、面板、搬运和探针脚本
│   └── receiver/           # 电池、储罐和导管方块
├── tests/                  # 可脱离引擎运行的 Python 测试
└── mcstudio-test/          # current/ 与 acceptance/ 中的 MC Studio 包
```

源端和接收端各有独立行为包和资源包，通过公开 API 使用 IML。包结构和空 `entities/` 条目沿用 [MC Studio 开发笔记](MCSTUDIO.md)记录的规则。

## 模块间调用

1. `modMain.py` 注册服务端系统。第三方模组在服务端脚本加载后取到系统实例，检查 API 版本并注册自己的提供器。
2. `server.py` 根据维度、坐标、方块面和能力类型查找端口。原版容器适配由 IML 内置注册，提供器按方块状态与权限返回端口。
3. 物品、流体和能量端口处理各自的模拟与存取。调用方在每轮开始重新查询端口。物品路由使用 `get_slot_key` 识别同一物理格，实际搬运以端口返回量结算。
4. 示例源端脚本中的 `transport.py`、`item_batch.py` 和 `fluid_transport.py` 演示手动搬运和余量恢复。正式管网与调度由末影接口项目实现。

行为包脚本使用 Python 2.7 兼容语法，本地测试用 Python 3。包依赖使用清单版本，脚本兼容性使用 `api_version`。现有存档依赖前置包 UUID、`GetSystem("fe", "energy")` 和已使用的方块实体存储键，修改这些入口或键值前应考虑迁移。

## 方块流体与 NeoForge 1.21.1 的对应关系

IML 以提交 `2ffbdab6` 为参考。`FluidStack` 对应流体和组件的身份。`IFluidHandler` 定义端口，`FluidTank` 实现单罐，IML 的 `MultiTankHandler` 把有独立限制的多个单罐组合到同一面。`try_fluid_transfer` 对应双端模拟再提交，并向调用方返回无法原路退还的余量。[FluidStack](https://github.com/neoforged/NeoForge/blob/2ffbdab6d4ef41bce895fbeb14cca0795af239f0/src/main/java/net/neoforged/neoforge/fluids/FluidStack.java) · [IFluidHandler](https://github.com/neoforged/NeoForge/blob/2ffbdab6d4ef41bce895fbeb14cca0795af239f0/src/main/java/net/neoforged/neoforge/fluids/capability/IFluidHandler.java) · [FluidTank](https://github.com/neoforged/NeoForge/blob/2ffbdab6d4ef41bce895fbeb14cca0795af239f0/src/main/java/net/neoforged/neoforge/fluids/capability/templates/FluidTank.java) · [FluidUtil](https://github.com/neoforged/NeoForge/blob/2ffbdab6d4ef41bce895fbeb14cca0795af239f0/src/main/java/net/neoforged/neoforge/fluids/FluidUtil.java)

NeoForge 由 `CauldronFluidContent.registerCapabilities` 给锅注册方块能力，由 `CauldronWrapper` 读写原生状态。Java 通过最大公约数求能整除水位的传输步长。网易版采用基岩版的六格水位，并把水位之间的 mB 记在该锅的方块实体上，使 200 mB 普通导管也能在两个锅间守恒输水。岩浆沿用整桶限制。[注册入口](https://github.com/neoforged/NeoForge/blob/2ffbdab6d4ef41bce895fbeb14cca0795af239f0/src/main/java/net/neoforged/neoforge/fluids/CauldronFluidContent.java) · [CauldronWrapper](https://github.com/neoforged/NeoForge/blob/2ffbdab6d4ef41bce895fbeb14cca0795af239f0/src/main/java/net/neoforged/neoforge/fluids/capability/wrappers/CauldronWrapper.java) · [网易版方块实体数据接口](https://mcwiki.easecation.net/mcdocs/1-ModAPI/接口/方块/方块实体.html)
