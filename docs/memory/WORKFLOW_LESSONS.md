# 已验证流程与失败经验

2026-12-26：MTR 4.0.5 的 BVE 音效资源名 kintetsu_audio:fleet 对应 sounds/fleet/sound.cfg、train.dat 和 sounds.json 的 fleet_ 事件。tools/generate_train_sounds.py 依赖 numpy、soundfile。打包时在目录覆盖层统一赋值，原始目录仍由车型生成器维护。

## 有效流程

- 项目Python生成器依赖Pillow和macOS日文字体。已成功使用 `/Users/yuer/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3`；先确认解释器再运行。
- Gradle当前可用本机缓存的JDK21启动，Java产物目标17。仅资源变化运行 `trainPack`，正式JAR发布才消耗Build编号。
- `check_pack.py ZIP JAR` 检查引用及打包，不能证明门位、动画、碰撞或车型外观正确。
- 通过已有HMCL导出launch.sh启动隔离UI测试，替换账号参数，独立run目录，不进入正式存档。保留UI_PROBE日志和截图；测试当前覆盖范围应直接看夹具。
- 模型可用Blender离线导入实际bbmodel和贴图，供体台车按目录的bogiePosition放置。截图应标注离线渲染，提供正面、正侧和斜前，避免仅侧面掩盖车头缺陷。
- 安装使用原目录备份、`.installing`、逐字节校验、原子改名，并校验最终文件。最近5200安装时项目ZIP与游戏ZIP SHA256一致。

## 已踩过的坑

- 记忆入口曾只放在外置卷项目，而会话cwd为 `/Users/yuer/Documents/ChatGPT/绳门`，新会话可能未发现。已在聊天工作区新增AGENTS，引导先读实际项目AGENTS和PROGRESS，再按主题读取记忆。跨工作区时仍需定位入口。

| 失败/误判 | 防止重现 |
| --- | --- |
| 系统python3运行生成器报 No module named PIL | 使用上面的已配置Python |
| 5200无family标签导致group_train_presets StopIteration | 车辆必须有 `family:` 标签；`doors:3`同时登记 |
| 全目录rg匹配数字打印数MB内嵌模型Base64 | 限定文件/脚本，JSON用Python提取字段，rg避免输出整条压缩JSON |
| 把供体四门删一组/移动一组直接称为三门完成 | 必须同时处理门洞墙体、窗、内饰阻挡、模型分组及动画属性，验证门中心、净开口和车门包围盒。旧5200生成器曾清空outliner并复制四门properties。VX01版保留有效分组并按新门位更新几何及属性 |
| 旧README显示79组，当前已增多 | 数量从当前目录抽取，进度快照带日期；不要复制旧README为现状 |
| 只写PNG色块使门窗平、车头方 | 门叶玻璃做真实凹入、框和胶条；圆角用几何，并渲染近景验收 |
| 原车型id猜错，查找StopIteration | 按车型模型引用/前缀提取实际ID再操作 |
| macOS卷出现._资源伪ZIP | 打包过滤AppleDouble；日志里的伪ZIP错误不能直接归因于实际ZIP损坏 |
| /tmp渲染脚本是唯一复现步骤 | 临时脚本不可靠，重要坐标/材质/相机规范留项目文档；必要时在模型开发任务中整理成项目工具 |

## 现有验证的限度

选车库渲染成功与列车在轨运行、开门通行、重联贯通和多人存档是不同验收。每次最终回复只声明实际完成的检查。用户接受图片代表外观通过，不能扩展为动画或设备精确性通过。

- VX01 串贴图根因：MTR 4.0.5 的 BlockbenchElement 用 uv_offset 和取整后的三边构造盒式 UV，忽略 faces 的逐面 UV。改变箱体尺寸或增加自定义几何后，应重新烘焙准确的盒式 UV，校验图集范围。离线逐面 UV 预览通过不足以验收。

- 2026-12-26：VX01 车头弧面需按 MTR 取整后的长度铺设，15段每段宽1单位，薄框不得取整为零。用隔离客户端的 MtrModelPreview 验证 MTR 实际读取的模型。全包照明通过 trainPack 的 tools/train_lighting.py 覆盖层生成，物理地板移到 inside，车门内侧沿原动画增加 INTERIOR 面，保留外侧外部照明。
