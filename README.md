# JSDF — 日式车站装饰设施

**Japanese Station Decoration Facilities**

![Minecraft](https://img.shields.io/badge/Minecraft-1.20.4-398552) ![Fabric](https://img.shields.io/badge/Fabric-0.20.1-b49a6d) ![MTR](https://img.shields.io/badge/MTR-4.0.5-1464a0) [![MIT](https://img.shields.io/badge/License-MIT-blue)](LICENSE)

[源码](https://github.com/huangzuan/JSDF) · [Bug 反馈](https://github.com/huangzuan/JSDF/issues) · [MIT 许可证](LICENSE)

原项目名称：MTR Rope Platform Doors

Minecraft 1.20.4 · Fabric Loader 0.20.1 · MTR 4.0.5 · Fabric API 0.97.3+1.20.4 · Java 17 运行环境

JSDF 是 Minecraft Transit Railway（MTR）的独立附属模组，主要提供日式车站装饰设施、站台安全门、车辆选择界面及列车显示系统扩展，并配套提供独立的近铁列车资源包。

## 下载与安装

当前分支适用于 Minecraft 1.20.4。另一个版本见 [Minecraft 1.20.1 Fabric](https://github.com/huangzuan/JSDF/tree/1.20.1fabric)。

1. 将 [JSDF Build 162（1.20.4）](https://github.com/huangzuan/JSDF/raw/1.20.4fabric/build/libs/JSDF_0.0.0alpha_Build000162.jar) 放入游戏实例的 `mods` 目录，移出旧版 JSDF。
2. 将 [近铁列车资源包](https://github.com/huangzuan/JSDF/raw/1.20.4fabric/build/resourcepacks/Kintetsu_Trains_MTR4.zip) 放入 `resourcepacks` 并在游戏中启用。使用 Global Packs 时可放入 `global_packs/required_resources`。

## 本次更新

- 5200 系改用横排座椅，封闭厕所侧窗和贯通门旁的端窗，调整侧窗宽度以避开全开门扇。
- 新增 1220 系和 6620 系编组，更新 VW45 驾驶室隔墙窗。
- 更新发车屏的停车站及预约提示，增加普通车及 7000 系的开关门音效。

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