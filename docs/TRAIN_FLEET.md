# 车辆清单

车辆的最终 ID、名称、模型引用和编组定义以 `train-pack/assets/mtr/mtr_custom_resources.json` 为准。这里不复制逐车JSON；细节和纠正见 `memory/VEHICLE_DIFFERENCES.md`。

## 已收录系列

近铁5200、5800、1020、1021、1026、1031、1230、1233、1249、1252、1253、1254、1259、1422、1430、1435、1436、1437、1440、1620、6400、6407、6413、6419、6422、6432，以及24系はかるくん、モト97／98回送。

近铁特殊涂装和变体包括 5800 系 DH03/DH04/DH05/DF11/DG12、1252 系 VE52/VE58/VE63/VE77、1253 系 VC55/VC56/VC57/VC60/VC61、1259 系 VC66/VC67/VC68、1026 系 VL35/VH26/VH27/VH29/VH28，以及 1233 系 VE33/VE34/VE35/VE37/VE38/VE41/VC43。

5200 系 VX 为近似四节编组，车号为 5201、5251、5252、5101。每节 20 米，单侧三扇门，门位为两端和中央。当前只调整车长、门位和基本车体，内饰与大部分设备复用供体模型。

## 6400 与检测车

`tools/generate_6400.py` 负责 Mi01、Mi02、Mi03、Mi07、Mi13、Mi19、Mi30、Mi32。Mi01/Mi02/Mi07/Mi19保留 LCD 变体，Mi13/Mi30/Mi32为未更新外观。`tools/generate_moto90.py` 负责モト97、モト98与高安回送预设。`tools/generate_hakarukun.py` 负责 MF24 的モワ24、クワ25及狭轨 TF25。

## 编组规则

生成器为可重联驾驶车提供 A/B 端和 link 版本。`tools/group_train_presets.py` 根据车辆标签重建预设分组。重联长度和车辆顺序不能靠名称猜测，必须检查生成后的 `train_formations`。

## 维护方法

新增车型前先搜索：

```sh
rg '车型或编组关键词' train-pack/assets/mtr/mtr_custom_resources.json tools docs
```

确认没有重复 ID 后，复用既有模型只改贴图时仍要记录实车差异和未还原部分。
