# MTR 4.0.5 源码分析

源代码核对使用 4.0.5 发布前的主线提交 `739dba4488fd17aaee9a601276387e315876f39e`，该提交的 Gradle 版本参数为 4.0.5。接口和关键调用与 Modrinth 的 1.20.4 Fabric 发布包交叉验证，包括通过 `javap` 检查打包进来的 Transport Simulation Core 类。发布包的 SHA-512 固定在 `tools/fetch_mtr.sh`。

- [上游主线提交](https://github.com/Minecraft-Transit-Railway/Minecraft-Transit-Railway/tree/739dba4488fd17aaee9a601276387e315876f39e)
- [MTR 4.0.5 Fabric 1.20.4 发布包](https://modrinth.com/mod/minecraft-transit-railway/version/Xurz5xWy)

| 范围 | 核对结果 |
| --- | --- |
| 半高与全高方块 | `BlockAPGDoor` 和 `BlockPSDDoor` 均继承 `BlockPSDAPGDoorBase`，两类方块实体继承其 `BlockEntityBase`。 |
| 邻块与拆除 | 门扇通过 `HALF` 和 `SIDE` 标识上下块及左右扇。邻块状态校验配对方块。毛刷通过 `UNLOCKED` 控制联动。 |
| 垂直配对与横向同步 | `BlockEntityBase.setDoorValue` 写入底部实体，`getDoorValue` 取本扇和相邻门扇进度的最大值。 |
| 渲染与动画 | `RenderPSDAPGDoor.render` 在渲染中调用 `tick`，再按 `SIDE` 用 `getDoorValue()` 水平移动门扇。底部实体还负责红石处理和车辆反馈结束后的回落。 |
| 车门检测和站台关联 | `RenderVehicles` 选择相应车辆的车门包围盒，并在列车停稳时调用 `RenderVehicleHelper.canOpenDoors`。后者检查包围盒周边的 `PlatformHelper` 及解锁的 PSD/APG，逐块发送动画值。原版屏蔽门没有独立的站台 ID 绑定。 |
| 原版碰撞及同步 | `BlockPSDAPGDoorBase.getCollisionShape2` 在服务端返回空，客户端在开度为零时取原门形状。列车与门控制数据经过模拟器和 `PacketUpdateVehiclesLifts` 到客户端。门扇开度由本地实体根据车辆更新自行计算。 |
| 服务端列车进度输入 | 内嵌 `Vehicle.simulate` 更新列车停车和停站状态，`VehicleExtraData.getDoorMultiplier` 暴露车门方向。`PersistentVehicleData.tick` 沿用 MTR `Vehicle.DOOR_MOVE_TIME`，同一个实例支持途中反转。 |

附属模组通过 `VehicleMixin` 在服务器列车模拟步结束后，把 MTR 的 `PersistentVehicleData` 用于同一辆列车。使用 `RenderVehicles` 传给原版屏蔽门的两倍进度及 0～1 截断。每辆列车复用一个 MTR 动画实例。受监控跨度按维度和车体覆盖范围关联，所需朝向为柱面指向轨道。跨度进度从覆盖它的车辆信号选取最大值。整个过程与车门模型的水平间距无关。

`DoorNetwork` 用按区块索引的持久数据记录立柱、跨度及待清理坐标。轻量辅助方块提供本地服务端碰撞，完全打开后统一解除整段阻挡。客户端通过普通方块状态接收碰撞更新，并通过方块实体更新包接收各区块片段的瞬时开度。固定组件用静态模型，片段在自身区块内批量渲染五道等粗绳索。移除或重新加载时根据已登记的结构清理辅助方块。第二处 Mixin 监听已清除的阻挡，在附近重新检查连接。
