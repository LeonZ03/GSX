# GSX250R 六处实拍复核

[工作模型](../reconstruction_v2/model_history/GSX250R.blend) · [三组外观对照](../reconstruction_v2/renders/r70_compare.jpg) · [尾口和边撑对照](../reconstruction_v2/renders/r70_hardware.jpg) · [整车](../reconstruction_v2/renders/r70_final/hero.png)

## 查看原文件

如果旧窗口仍在显示上一版，先把需要保留的未保存修改另存为其他文件。确认不需要保留旧窗口里的修改后，用 Blender 的“文件 → 恢复（Revert）”读取当前磁盘源。直接在旧窗口里保存会覆盖新版。

## 对照结果

| 部位 | 实拍依据与改动 | 可编辑对象 |
| --- | --- | --- |
| 车头 | IMG 62、63、70 里的前灯向下前方倾斜。收回原本过于竖直的灯组上缘，重新安排侧罩高折线、黑色内板的两片斜面与转向灯。风挡、镜座、上沿和灯具开口随之调整。保留 IMG 61、69 可见的小黄标并缩短其向侧面的延伸。 | `Tool_R53NoseCage` 驱动 `Body_NoseAssembly`，另见 `Windscreen`、`Headlight_*`、`Indicator_*` |
| 车牌 | 以车主指定的 IMG 57、59 号牌为准。本地模型的两排凸字可独立编辑，公开版省略文字。圆角牌面、黑边、上部两颗银色固定帽、中央矩形反光片与变截面支架均可单独编辑。 | `LicensePlate*`、`R70_Print_*`、`R70_Plate*`、`Reflector_Rear*` |
| 钛尺 | 按 IMG 65 调整横向位置和露出的金色杆长，增加黑色织纹筒、红圈、小副筒、鞍形夹、两端支座与棋格标。 | `SteeringDamper*`、`R70_Reservoir`、`R70_DialBand` |
| 手机支架 | 依 IMG 65 调整俯仰和向左的倾角。分开刻画上下各两只弯爪、左右各两根包胶限位柱、充电面、侧键、球座与引线。 | `PhoneMount*`、`R70_EndClaw_*`、`R70_PowerLead` |
| 排气尾口 | 对照 IMG 57、59 将尾段过渡为圆角倒三角形，金属翻边向内收，中央留出暗色凹口，下方补一颗螺钉。保留消声器前段与隔热罩安装区。 | `Exhaust_Muffler`、`Exhaust_EndCap`、`Exhaust_Outlet*`、`R70_RecessScrew` |
| 左侧边撑 | IMG 69 里上段只有一小截密绕钢丝，下段是较长的直线段和弯钩。重新制作固定铰座、边撑杆上的销轴和连接两者的回位弹簧。后减震白色弹簧保持原样。 | `R70_StandReturnSpring`、`R70_StandAnchor`、`R70_StandPin_*`、`SideStand_SpringHook_*` |

## 版本与检查

- 2026-12-15，Blender 5.3.1。独立模型库中的 r70 提交为 `a284d03e5d154cf57f43136f0c79b20f735bf6cb`。磁盘文件与归档回读 SHA-256 都是 `5fb906c3687fe5b00b637633e2775a3e0ab48afee864eb5f039bc0a666af43f5`。原 r69 提交为 `0f0d0b786ffa86e5536f375c73efa22813b090b5`。
- 调整原有 156 个对象，新增 81 个，未删除对象。另有 1,148 个对象的源几何签名和材质槽归属保持不变。供体与油箱仍共享网格。
- 保存前选查 270 个零件，其中 238 个有独立网格缺陷统计。1,370 组指定避让关系无交叉，145 组指定安装面均检测到接触。另列的 7 组灯具界面无交叉。未对整车所有对象做全组合检验。
- 保存后从正式文件重读，1,385 个对象签名、1,373 个对象的材质槽归属、29 张打包图片清单一致。重新计算的全部上述零件和接口记录与保存前一致。控制网与隐藏标记共 237 份，存于现行索引。见本机 `reconstruction_v2/qa/r70_readback.json` 和 `r70_readback_audit.json`。

- 仅从已归档的 r69 原文件在独立后台进程中执行 [建模入口](../reconstruction_v2/scripts/integrate_details_r70.py)。`build(tag)` 默认仅检查。保存后在另一个进程中执行 `verify()`。当前 r70 文件不能重跑单次迁移。
- 车头与灯具沿用现有动态依赖。[车头控制](../reconstruction_v2/scripts/front_r70.py)、[驾驶位附件](../reconstruction_v2/scripts/cockpit_accessories_r70.py)、[车尾与边撑](../reconstruction_v2/scripts/tail_and_hardware_r70.py)、[分件与安装检查](../reconstruction_v2/scripts/audit_details_r70.py)和[控制索引](../reconstruction_v2/data/current_controls/manifest.json)可供后续编辑。旧牌照材质保留为未绑定资源，旧长弹簧在渲染与视口中均已隐藏。
- 所有对照图仅在本机。渲染使用临时摄影棚和观察相机，不能把渲染缓存保存回工作源。拍摄角度、实车拍摄时期和打光有差别，不能按图中像素换算实车尺寸。隐藏的支架深度、号牌倾角、线圈节距及看不清的商标细节按照片估计。仅检查静态装配，未验证悬挂或转向全行程，未通过全车 1:1 标定。
