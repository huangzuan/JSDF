# 模组架构与构建

## Java 架构

注册入口是 `RopeDoors.java`，客户端入口是 `RopeClient.java`。门方块与实体主要在 `DoorBlock.java`、`GlassGate.java`、`GlassLeaf.java`、`FixedPanelBlock.java`、`TsuruhashiDoorItem.java` 和 `TsuruhashiWallBlock.java`。连接和持久化由 `DoorNetwork.java`、`SpanEntity.java` 负责，动画与列车门联动在 `TrainDoors.java`。尺寸集中在 `DoorDimensions.java`。

MTR 兼容层和必要 Mixin 集中在 `src/main/java/dev/ropeplatform/mixin`。车辆库界面位于 `client/TrainLibrary*.java`，预览在 `TrainModelPreview.java` 与 `MtrModelPreview.java`。LCD/线路显示相关代码为 `Vc60Board.java`、`Vc60Texture.java`、`LcdStations.java`。

## 构建环境

Gradle 使用 Loom 1.15.5，Minecraft 1.20.4、Yarn build 3、Fabric Loader 0.20.1、Fabric API 0.97.3，MTR 依赖为 `.deps/mtr.jar`。Java 编译目标为 17。Gradle 可用 JDK 21 启动，但 Java 字节码目标保持 17。

常用命令：

```sh
tools/fetch_mtr.sh
./gradlew compileJava
./gradlew trainPack
./gradlew build
./gradlew runGameTest -PruntimeJava=/absolute/path/to/java17/bin/java
```

`build-number.txt` 是六位下一构建号。`build` 通过锁文件递增并输出 `build/libs/MTR_Rope_Platform_Doors_0.0.0alpha_BuildNNNNNN.jar`。`clean` 不重置编号。正式安装前备份目标 JAR/ZIP，复制到 `.installing`，校验后再替换。
