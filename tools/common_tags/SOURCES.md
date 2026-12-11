# 公共标签来源

IML 0.3.0 的方块流体 Python 接口也参照下述固定提交的 `FluidStack`、`IFluidHandler`、`FluidTank`、`FluidUtil`、`CauldronFluidContent` 和 `CauldronWrapper`。基岩版炼药锅的六格水位和 mB 余量由 IML 的 ModSDK 适配器处理。[NeoForge 流体源码](https://github.com/neoforged/NeoForge/tree/2ffbdab6d4ef41bce895fbeb14cca0795af239f0/src/main/java/net/neoforged/neoforge/fluids)

- NeoForge 1.21.1 固定提交 `2ffbdab6d4ef41bce895fbeb14cca0795af239f0`。输入来自该提交的声明及生成数据，转换工具保留成员及嵌套引用。有对应 JSON 的 358 个公共标签与 Maven 的 `net.neoforged:neoforge:21.1.248:universal` 对照。NeoForge 使用 LGPL-2.1-only，许可证随本目录和 IML 发行包附带。[源码](https://github.com/neoforged/NeoForge/tree/2ffbdab6d4ef41bce895fbeb14cca0795af239f0) · [许可证](NeoForge-LGPL-2.1.txt)
- Minecraft Java Edition 1.21.1 客户端提供被公共标签引用的原版成员数据。快照记录归档 SHA-1 和依赖列表。
- 基岩版注册名来自 Mojang `bedrock-samples` 的稳定标签 `v1.21.130.3`，以 `metadata/vanilladata_modules/mojang-items.json` 与 `mojang-blocks.json` 为准。离线目录保存去重 ID。基岩版 ID 的存在性与网易引擎实际加载和别名表现分别验收。[固定版本的样本](https://github.com/Mojang/bedrock-samples/tree/v1.21.130.3)
