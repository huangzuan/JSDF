# 用 PNG 定义车辆方向幕

将 JSON 放在 `assets/<命名空间>/direction_signs/` 下。一个文件可以是一条记录，也可以是记录数组。PNG 路径写完整资源 ID。

```json
[
  {"id":"mytrain_exp_front","name":"exp","image":"mytrain:textures/signs/exp.png"},
  {"id":"mytrain_not_front","name":"not","image":"mytrain:textures/signs/kaiso.png"}
]
```

在车辆模型属性中，给 `front_dest` 或 `side_dest` 的 `DISPLAY`（`ROUTE_COLOR`）条目设置 `displayDefaultText`：

```text
rope_sign:roll_front/mytrain_exp_front,mytrain_not_front
```

可选 `roll_front`、`roll_side`、`led_front`、`led_side`。翻卷幕在 PNG 之间上下翻卷，LED 幕直接换图。同一块幕的图片应使用相同宽高比。ID 应全包唯一，建议加车型前缀。后面的逗号列表只填这块幕实际要用的图。

线路名称可写成 `大阪上本町急行||{"exp"}`。引号里的 `exp` 与 JSON 的 `name` 匹配。不同列车可以用不同的 `id` 匹配同一个 `exp`。回送使用 `not`，也识别线路明确指定的 `{"not"}`。未标种别或图片缺失时使用原来的动态文字；预先画好的 PNG 默认显示图里的固定文字。若图只画了种别，可填可选的 destinationStart（0 到 1，表示左侧种别栏所占的宽度比例），由模组在其右侧叠加实际终点。近铁包的常规默认图已启用，回送等完整幕图保持固定。

近铁包的默认图位于 `train-pack/assets/kintetsu_signs/`。`trainPack` 会为仍使用旧默认配置的前幕、侧幕生成兼容的属性文件。已经填写自定义 ID 的条目会直接打包。需要搭配支持 PNG 方向幕的绳门模组使用。

默认图可以重新生成：用 `javac` 将 `Vc60Board.java` 和 `tools/GenerateDirectionSigns.java` 编译到临时目录，再运行 `dev.ropeplatform.GenerateDirectionSigns train-pack/assets/kintetsu_signs`。手工绘制的图请另存文件及 ID。
