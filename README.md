# Suzuki GSX250R 实车重建

项目根据车主多角度实拍，在本机 Blender 中重建一辆蓝色 GSX250R。唯一工作源是 [GSX250R.blend](reconstruction_v2/model_history/GSX250R.blend)，保留可编辑网格、修改器、材质和打包图案。

## 公开仓库的范围

这里提供建模脚本、检查记录和派生几何控制。实车照片、工作模型、车牌文字、渲染与音频保留在本地。下文相关路径均指本机工作区。r67 版花的生成入口为 [create_livery_r67.py](reconstruction_v2/scripts/create_livery_r67.py)。公开版的牌面为空白，控制索引已排除两个版本中的号牌凸字。

## 当前模型 r74

按车主实拍重做主灯下方左右折边、进风口内衬和整套后牌照架。保留本地号牌及仪表背光。

- [重建和多角度检查记录](docs/owner_r74.md)
- 本机可看[圈选部位修改前后](reconstruction_v2/renders/r74_focus.jpg)、[车头实拍对照](reconstruction_v2/renders/r74_front_photos.jpg)、[牌架实拍对照](reconstruction_v2/renders/r74_rear_photos.jpg)及[后轮方向仰视](reconstruction_v2/renders/r74_lower.jpg)。

## r72 至 r73

调整车头下沿、侧壳翻边、油箱和版花，重做护杠、长牌架及制动传动细节。骑手视角更新了后视镜、油箱盖和两侧开关，后座补拉带。负显仪表默认点亮，可通过 `Dashboard` 的自定义属性 `Backlight` 调节，设为 0 熄屏。

- [r72 重建与仪表资料](docs/owner_r72.md)和[r73 检查记录](docs/owner_r73.md)
- 本机可看 [全车](reconstruction_v2/renders/r73_final/hero.png)、[车身](reconstruction_v2/renders/r73_body.jpg)、[驾驶位与座带](reconstruction_v2/renders/r73_rider.jpg)、[护杠和轮组](reconstruction_v2/renders/r73_running.jpg)及[牌架对照](reconstruction_v2/renders/r73_rear.jpg)。

## r71

重做前罩尖角、主灯、眉灯和开口，按骑手视角调整熄屏仪表和点火锁。尾底加入轮拱内衬、牌架背盖及紧固件，保留现有长牌架。尾底尺寸按公开资料推定，全车仍未通过多角度实测标定。

- [r71 参考、编辑入口和回读检查](docs/owner_r71.md)
- 本机可查看 [车头对照](reconstruction_v2/renders/r71_front.jpg)、[驾驶位对照](reconstruction_v2/renders/r71_cockpit.jpg)、[尾底对照](reconstruction_v2/renders/r71_undertail.jpg)和[整车预览](reconstruction_v2/renders/r71_final/hero.png)。

## r70 及以前

沿用原有车身配色，重排前罩、灯组与风挡轮廓，按实拍重做号牌和牌架、手机支架、转向阻尼器、排气尾口及左侧边撑回位弹簧。当前按车主照片近似拟合，尚未通过全角度 1:1 标定。

- [六处实拍复核与编辑入口](docs/owner_r70.md)说明各部位的依据、可编辑对象和检查范围。
- [车头、驾驶位与车牌对照](reconstruction_v2/renders/r70_compare.jpg)、[尾口和弹簧对照](reconstruction_v2/renders/r70_hardware.jpg)和[整车预览](reconstruction_v2/renders/r70_final/hero.png)仅在本机可用。
- [r68 至 r69 实拍复核与建模记录](docs/owner_r68.md)列出改动、轮廓偏差、保存检查与编辑入口。
- [r67 车主版花](reconstruction_v2/reviews/r67_owner_color.md)、[r65 整车几何](reconstruction_v2/reviews/r65_system_refinement.md)和[r51 车头复核](reconstruction_v2/reviews/r51_system_review.md)保留各阶段说明。

## 影像制作

[棚拍与分件](reconstruction_v2/scripts/film_r74/prepare.py)读取本机 r74 模型，创建临时展示车牌。随后用[导演版时间线](reconstruction_v2/scripts/film_director/director.py)安排 9 个机位、仪表自检与 34 组零件的展开和复装。[音轨工程](reconstruction_v2/scripts/film_sfx/studio.py)将音效按组打包，[片尾更新](reconstruction_v2/scripts/film_sfx/twin_studio.py)单独替换发动机声。

这些脚本记录本机工程的制作流程。运行需要对应版本的 Blender 工作模型、铃木展示牌、音频和中间渲染文件。

## 项目结构

| 目录 | 内容 |
| --- | --- |
| `IMG/` | 实车照片，保留在本地 |
| `reconstruction_v2/model_history/` | 唯一工作模型和独立的本地 Git 历史 |
| `reconstruction_v2/scripts/` | Blender MCP 后台作业、网格控制和复核 |
| `reconstruction_v2/data/current_controls/` | [现行控制索引](reconstruction_v2/data/current_controls/manifest.json)和分件控制文件 |
| `reconstruction_v2/assets/` | 版花等材质资源 |
| `reconstruction_v2/renders/`、`reconstruction_v2/qa/` | 本地检查图与数据 |

## 本地版本管理

在 Blender 保存当前工作文件后，可以用项目脚本记录或恢复版本。

```powershell
python reconstruction_v2/scripts/model_history.py checkpoint "说明本次模型修改"
# 恢复前先记录当前模型改动
python reconstruction_v2/scripts/model_history.py restore <本地模型提交号>
```

早期 112 个 blend 已归档，原文件名映射见 `reconstruction_v2/model_history/archive_manifest.json`。独立模型仓库没有远端，请另行备份。建模迁移只能从指定的父版本执行。协作约定与脚本限制见 [AGENTS.md](AGENTS.md)。

## 坐标与参考

场景使用米，控制数据使用毫米。+X 向右、+Y 向前、+Z 向上。轴距 1430 mm，前后轮胎 110/80-17、140/70-17，制动盘 290/240 mm。隐藏构造尺寸按照片推定。

- 以本地实车外观与附件为准。车型参数参考[豪爵](https://en.haojue.com/NEWGSX250R/canshu.html)，结构参考 [Suzuki 零件目录](https://www1.suzuki.co.jp/motor/support/parts_catalog_manage/files/GSX250RAM1_GSX250RAZM1.pdf)。爆炸图只用于辨认结构。
- 商品预览只作辅助参考，未取得付费源文件。详见[模型检索与许可记录](reconstruction_v2/reviews/model_asset_search_2026-09-20.md)。

实车照片、含照对照图、标注、相机、下载参考、模型、渲染和号牌相关成品均不推送公共仓库。
