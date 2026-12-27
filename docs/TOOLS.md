# Python 工具索引

所有脚本从项目根目录运行。车辆生成脚本通常需要 Pillow 和 macOS 日文字体，生成后必须运行 `./gradlew trainPack`。

## 生成器

`generate_1020.py`、`generate_1026.py`、`generate_1026_variants.py`、`generate_1031.py`、`generate_1230.py`、`generate_1233.py`、`generate_1249.py`、`generate_1253.py`、`generate_1254.py`、`generate_1259.py`、`generate_1422.py`、`generate_1430.py`、`generate_1435.py`、`generate_1436.py`、`generate_1437.py`、`generate_1620.py`、`generate_5800_sets.py`、`generate_6400.py`、`generate_hakarukun.py`、`generate_historical_liveries.py`、`generate_moto90.py` 负责对应系列的模型、贴图、车辆条目和编组。

`generate_assets.py` 重建门设施的静态资源。`generate_platform_markings.py`、`add_door_buttons.py`、`add_fall_guards.py`、`train_floors.py`、`lcd_cards.py`、`lcd_service_headers.py`、`vc43.py`、`variants_1233.py`、`wrap_1259.py` 是针对贴图、地板、LCD/LED 或车型变体的辅助生成器。

## 分组、检查和预览

`group_train_presets.py` 从车辆条目重建编组别名。`check_pack.py` 检查车辆、编组和独立资源包。`check_5800_sets.py`、`check_1031.py`、`check_1249.py`、`check_1252.py`、`check_1253.py`、`check_floors.py`、`check_lcd.py` 检查对应内容。`preview_*.py` 生成车型预览图。

推荐命令：

```sh
python3 tools/generate_<series>.py
./gradlew trainPack
python3 tools/check_pack.py build/resourcepacks/Kintetsu_Trains_MTR4.zip build/libs/MTR_Rope_Platform_Doors_0.0.0alpha_Build000134.jar
```

`run_ui_probe.py <HMCL导出的launch.sh>` 启动隔离车辆库客户端，检查无 FangSu 的选车界面、模型预览、旋转和缩放。它不是正式存档测试。
