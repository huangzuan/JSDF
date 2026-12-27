# Build000115 独立车辆库测试

独立三栏界面通过 MTR SidingScreen 的选车处理方法打开，读入 MTR 已注册车辆和本包的 79 个编组配置。生产模组移除了 FangSu 类引用和 TrainCatalog 注入。

在 Minecraft 1.20.4、Fabric Loader 0.20.1、Java 17、MTR 4.0.5 的两个隔离图形客户端完成测试。一组只安装 MTR、Fabric API、本模组与测试夹具，另一组增加 FangSu 1.6.0-fix1 及其依赖。两组都通过原选车处理方法打开新界面，确认本包恰有 79 个分组，DH05 搜索只有纵排和横排两项，选中项为六节、120 米。预览几何与贴图加载成功，旋转和缩放处理方法正常，截取实际帧并检查自定义界面背景没有被原版背景覆盖。

日志分别为 `.deps/ui-probe-no-fangsu.log` 和 `.deps/ui-probe-with-fangsu.log`，均含 `UI_PROBE_PASS`。最终无 FangSu 客户端截图保存为 `docs/train-library-preview.png`。发行 JAR 与经过两组测试的 staging JAR 字节一致，安装前旧版模组已备份。

编组应用沿用 MTR 的 Siding.setVehicleCars、PacketUpdateData 和 UpdateDataRequest.addSiding 调用。界面在应用前校验存车线长度，取消操作不会更改编组。未在正式存档修改列车，也尚未进行多人服务器保存与回读测试。

预览目前是单节静态 Blockbench 模型，可切换编组内车厢，不模拟运行中的车门、动态 LCD 或方向幕。其他包的 OBJ 和旧版模型仍可选用，但不提供此预览。
