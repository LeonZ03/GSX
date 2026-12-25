# GSX250R r73 版花、开关与链罩复核

[打开模型](../reconstruction_v2/model_history/GSX250R.blend)　·　[车身](../reconstruction_v2/renders/r73_body.jpg)　·　[驾驶位与后座](../reconstruction_v2/renders/r73_rider.jpg)　·　[轮组和护杠](../reconstruction_v2/renders/r73_running.jpg)　·　[牌架和侧视图](../reconstruction_v2/renders/r73_rear.jpg)

r72 与 r73 是同一轮实拍重建。车头、油箱、护杠、后视镜、坐垫拉带、仪表、手把、长牌架、制动与传动的设计依据见 [r72 记录](owner_r72.md)。查看仪表时，切到材质预览或渲染模式。选中 `Dashboard`，在对象属性的自定义属性中把 `Backlight` 调至 0 可熄屏，默认值为 2.7。时钟、转速、里程与油量是示意读数。

## 本版修正

- 右侧旧图案取样区域裁掉了 MOTUL 末尾字母，还带入一小块白色残影。改为单独读取内嵌图标的透明度，并调整左侧 250R 的倾角，让小字留在板边以内。
- 调整左右开关标记相对外壳的角度，使转向和灯光符号贴在按键座上。保留原先的仪表背光、镜座和手机支架。
- 参考 IMG 69 左侧轮组，链罩增加带长孔的支撑板、前后两处固定座、胶圈和螺栓。支撑形状与隐藏深度由照片推定。检查了侧板和两处座体与链片、销轴、滚子、轮胎和链轮的静态关系。

## 复查与追溯

相对 r71 合计变更 761 个对象，其中新增 155 个，未删除对象。回读核对 1,667 个对象签名、1,655 份材质槽归属及 39 张内嵌图清单。1,127 份零件记录、5,678 组指定避让、229 组安装接触与 7 组光学接口的检查结果一致。 静态检查覆盖列出的部件及邻接关系，未验证转向和悬挂行程、链传动运动或整车实测尺寸。全角度相机标定和 B/C 仍未通过。

- 本地模型提交 `6495363c352205f9d57a7d072b90fc139c8a9eaf`。提交与工作源的 SHA256 均为 `4d2b0e7b29ad6ad4bdc3aea86100ff08b0c96cfa1a9c85ce7de88c7378fe5153`。
- r73 以 `f30d47ea2bb300b43728fff30f98da82ec9970d1` 为父版本。`reconstruction_v2/scripts/integrate_assemblies_r73.py` 只用于原始 r72 的一次迁移。r73 的 19 项变化中包含 9 个新增件。几何控制以 `reconstruction_v2/data/current_controls/manifest.json` 的最新索引为准，材质与背光驱动以模型为准。
- 重新打开后，背光驱动依次检查了 2.7、0 和恢复为 2.7 三种状态。记录位于本地 `reconstruction_v2/qa/r73_power.json`，其余检查见同目录的 `r73_readback.json`、`r73_consistency.json` 和 `r73_model_history.json`。
- 正式图使用 `reconstruction_v2/renders/r73_final/`。对照图中左列来自首次改动前的 r71，源目录为 `renders/r72_origin/`。临时检查场景不写入工作源。
