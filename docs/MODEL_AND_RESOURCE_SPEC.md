# 模型与资源规范

## 模组门设施

游戏坐标使用 Minecraft 方块坐标，模型坐标按 Blockbench 以 16 像素对应 1 格。绳索门的集中尺寸参数在 `DoorDimensions.java`，不要在多个类重复写死。绳索作为一个动态模型组沿 Y 轴升降，固定立柱和墙使用静态方块模型。跨度定义为两根立柱中心距离，当前连接上限为 20 格。

绳索门默认五根绳索。开门进度复用 MTR 的车门进度，开度 1 时下方通道解除辅助碰撞。固定挡板和固定墙保留碰撞。Blockbench 样例为 `models/rope_platform_door.bbmodel`，鹤桥模型为 `models/tsuruhashi_gate.bbmodel`、`models/tsuruhashi_door.bbmodel`、`models/tsuruhashi_wall.bbmodel`。

## 车辆

车辆模型和贴图位于 `train-pack/assets/<namespace>/models` 与 `textures`。车辆通常每节 20 米，模型沿 MTR 车辆坐标放置。1024×1024 图集用于多数近铁内外模型，具体 UV 由 `.bbmodel` 的 `resolution` 和 faces UV 决定。不要凭经验修改 UV，先读取对应模型的 resolution 和引用贴图。

车外 LCD、LED、卷帘方向幕和车内显示器由资源包纹理及 MTR 显示组件提供。动态 VC60 显示代码在 `Vc60Board.java`、`Vc60Texture.java`，最新用户显示要求见 `memory/CORRECTIONS.md`；README的Build000034记录是早期版本。

车辆常用模型局部Y向上、Z纵向，16模型单位=1m，车长目录值与几何长度须同时核对。生成器可能对Z做镜像，先检查sign及前后方向，再改灯、端面UV、门动画origin。仅沿长度伸缩不得改变轮距、绳径或门宽。

模型名参与properties的动态部件匹配。保留outliner/组名、元素UUID引用和开门方向的一致性，复制几何时重新分配UUID；移动门必须连同门洞和开门包围盒一起验证。窗的透明渲染阶段和玻璃材质优先复用已有效的供体配置。

## 资源包规范

资源包必须只包含 `pack.mcmeta` 和 `assets/**`，排除 `._*` 与 `.DS_Store`。运行 `./gradlew trainPack` 生成 `build/resourcepacks/Kintetsu_Trains_MTR4.zip`。不要把该 ZIP 合并进模组 JAR。
