# GSX250R r71 实拍复核

[当前模型](../reconstruction_v2/model_history/GSX250R.blend) · [整车预览](../reconstruction_v2/renders/r71_final/hero.png) · [上版记录](owner_r70.md)

## 对照图

| 位置 | r70 和 r71 同机位对照 | r71 原图 |
| --- | --- | --- |
| 主灯及前罩 | [斜前与正面](../reconstruction_v2/renders/r71_front.jpg) | [车主圈选角度](../reconstruction_v2/renders/r71_final/63.png) · [近景](../reconstruction_v2/renders/r71_final/nose.png) |
| 仪表和点火锁 | [骑手视角和钥匙孔](../reconstruction_v2/renders/r71_cockpit.jpg) | [仪表](../reconstruction_v2/renders/r71_final/instruments.png) · [锁座](../reconstruction_v2/renders/r71_final/key.png) |
| 尾灯和轮拱 | [右后方仰视和低侧视](../reconstruction_v2/renders/r71_undertail.jpg) | [右后](../reconstruction_v2/renders/r71_final/ground.png) · [左后](../reconstruction_v2/renders/r71_final/low.png) · [正后](../reconstruction_v2/renders/r71_final/tail.png) |

原图及模型保存在本机。对照左列的 63 沿用 r70 整车图，其他旧图按部件载入，可能少了远端零件。右列使用保存后重开的完整模型。棚灯和相机仅用于检查，亮暗随角度变化。照片与相机姿态仍有误差。

## 造型依据

**车头**　根据 IMG 63、66、72 重建中央灯罩、反射碗、光源遮帽、竖向折光条和左右眉灯。把大灯下沿收成黑色 V 形窄边，在两侧留出进深和内壁。重排 `Tool_R53NoseCage` 前端的控制点和 `R68_NoseShoulder` 内缘。前罩保持实时求值，风道底板前端与进气内壁随本轮轮廓联动调整。主灯、遮边及眉灯分别由 `forms_r71.lamp` 中成组截面生成。旧灯框的独立切孔工具留在模型中，新插入件通过同源截面控制相对位置。

**驾驶位**　IMG 65 的仪表有内凹的上边、两侧提示区、下方双键与独立罩沿。按照片保留熄屏，补出灰蓝 LCD、透明盖片、SUZUKI、SEL 和 ADJ。点火锁重做外座、套环、锁芯、斜槽、位置提示、上联板和前叉顶盖。字样为网格，不依赖外部字体。部分细小图标、提示文字和塑料纹理按照片近似。手机支架和转向阻尼器沿用 r70。

**尾底**　[铃木 GSX250RA 零件图 Fig. 474A](https://www1.suzuki.co.jp/motor/support/parts_catalog_manage/files/GSX250RAM1_GSX250RAZM1.pdf#page=74)列出后挡泥板前段、盖板、后段、支架和侧盖。[同款车原装尾架拆卸记录](https://mihiro.sakura.ne.jp/shimoken/gsx250r-019-2.htm)记载轮胎上方四颗六角螺栓固定内盖与挡泥板，翻面有四颗十字螺钉。模型保留原长牌架和本地号牌，增加轮拱内衬、翻边、筋线、压盖、安装座和线束盖。尾灯按照 IMG 57 的熄灯外观和 IMG 59 可见的 U 形轮廓处理。没有拿到车主实车的仰拍照片，内衬截面、压筋和紧固件位置均为推定。分解图仅能支持零件关系，不能给出完整仰视曲面。

## 编辑与验证

只对原始 r70 父源运行 `integrate_assemblies_r71.build`。查看或继续编辑现有模型时直接打开唯一工作文件。控制索引见 [manifest.json](../reconstruction_v2/data/current_controls/manifest.json) 的 r71 段。灯组、仪表和尾底的构造入口分别为 [forms_r71.py](../reconstruction_v2/scripts/forms_r71.py)、[driver_r71.py](../reconstruction_v2/scripts/driver_r71.py) 与 [undertail_r71.py](../reconstruction_v2/scripts/undertail_r71.py)。场景材质和内嵌图片以 blend 为准。

从 r70 本机提交 `a284d03e5d154cf57f43136f0c79b20f735bf6cb` 迁移。改动 45 个既有对象，新增 127 个，未删除对象。风道底板第一次整车检查与前罩和蓝色侧翼交叉，未保存。最终版本联动 `R68_DuctFloor` 前端与进气内壁，保留靠主侧板的两列控制点。

已核对保存源与独立本机模型提交 `e80899dfb5c618e6dd3ec5dc7cf85c585e806993`，SHA256 为 `d74366f822e00a4f2e02a5e61ae9451c6139a7bdd437c61d0f9c190c0bc08161`。重新载入后，1512 个对象源签名、1500 份材质槽归属和 29 张打包图片清单一致。静态检查覆盖 431 项零件记录、3400 组指定避让、159 组安装接触与 7 组灯具接口。

本地证据保存在 `reconstruction_v2/qa/r71_saved.json`、`r71_readback.json`、`r71_readback_audit.json` 及 `r71_model_history.json`。本轮只核对所列静态连接、避让和保存一致性，未作悬挂行程、全车运动、实物测量或全角度像素级验收。
