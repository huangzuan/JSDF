# JSDF — 日式车站装饰设施

**Japanese Station Decoration Facilities**

![Minecraft](https://img.shields.io/badge/Minecraft-1.20.1-398552) ![Fabric](https://img.shields.io/badge/Fabric-0.20.1-b49a6d) ![MTR](https://img.shields.io/badge/MTR-4.0.5-1464a0) [![MIT](https://img.shields.io/badge/License-MIT-blue)](LICENSE)

[源码](https://github.com/huangzuan/JSDF) · [Bug 反馈](https://github.com/huangzuan/JSDF/issues) · [MIT 许可证](LICENSE)

原项目名称：MTR Rope Platform Doors

Minecraft 1.20.1 · Fabric Loader 0.20.1 · MTR 4.0.5 · Fabric API 0.92.6+1.20.1 · Java 17 运行环境

JSDF 是 Minecraft Transit Railway（MTR）的独立附属模组，主要提供日式车站装饰设施、站台安全门、车辆选择界面及列车显示系统扩展，并配套提供独立的近铁列车资源包。

## 下载与安装

当前分支适用于 Minecraft 1.20.1。其他版本见 [Minecraft 1.20.4 Fabric](https://github.com/huangzuan/JSDF/tree/1.20.4fabric)。

1. 从 [`build/libs/`](build/libs/) 复制构建编号最大的 `JSDF_…_Build编号.jar` 到游戏实例的 `mods/`，移出旧版 JSDF。
2. 近铁列车资源包在 [`train-pack/`](train-pack/)。将整个文件夹复制到游戏实例的 `resourcepacks/`，然后在游戏中启用。也可以直接使用 [打包好的 ZIP](build/resourcepacks/Kintetsu_Trains_MTR4.zip)。使用 Global Packs 时，将其中一种放入 `global_packs/required_resources/`。

## 主要功能

- 五道垂直升降绳索式站台门
- 普通立柱、端柱及连墙型立柱
- 16 色站台设施及固定挡板
- 近铁鹤桥站风格大开口站台门
- 独立车辆选择界面及三维模型预览
- 列车整组编成预设
- LCD、LED 方向显示及动态轮播
- 近铁列车独立资源包

本项目最初以 Rope Platform Doors 为名开发。随着功能扩展，项目正式更名为 Japanese Station Decoration Facilities（JSDF）。为保持已有存档兼容性，原 Mod ID `mtr_rope_platform_doors` 及内部资源命名空间继续保留。

升降绳索式站台门为直线站台提供五道垂直升降绳索。中间立柱可服务左右两个跨度，端柱最多接一段。每段跨度按两根立柱中心测量。