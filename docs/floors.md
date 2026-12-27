# 近铁列车客室地板

模型使用 1024 × 1024 图集，地板每米 16 像素。根据照片估算颜色，花纹按游戏像素重绘。门口区域按现有 3 × 24 像素门槛绘制，未改动车门和可行走区域。未核实每辆实车的个别更换情况。

| 类型 | 模型 | 参考 |
|---|---|---|
| A | VE52、VG23 | [同类更新车 VE37 的过道与门区](https://ameblo.jp/masa-8008/entry-12854614214.html)，深灰褐、同心圆、黄色防滑区 |
| B | VE63、VE77、VG22、VG25 含无屏变体 | [地材更新记录](https://siropiro-ver3.com/2021/04/28/m-1620-decoration-sheet-pattern/)、[车内照片](https://style.design-the-sight.com/?p=5175)，浅棕方格、深棕点阵渐变与黄色防滑区 |
| V | VE58 | 按上述换地板记录中的旧式素红地板推定，本车近照待核实 |
| S | 5800 系长座、横座、厕所车、重联端 | [大阪线车内照片](https://style.design-the-sight.com/?p=6457)，暖灰砂纹，门槛保留金属边 |

执行 `python3 tools/train_floors.py` 重绘三系地板，运行 `./gradlew trainPack` 后执行 `python3 tools/check_floors.py build/resourcepacks/Kintetsu_Trains_MTR4.zip` 复查并生成对照图。检查使用资源包内的图集与模型 UV。对照图为过道与门口的平面示意，未模拟车内照明。
