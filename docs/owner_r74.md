# GSX250R r74 灯下两侧与后牌照架

本轮更新原路径的 [GSX250R.blend](../reconstruction_v2/model_history/GSX250R.blend)。先看[两处圈选部位的修改前后](../reconstruction_v2/renders/r74_focus.jpg)。两列使用相同的相机位置和焦距。整车可看[右前方](../reconstruction_v2/renders/r74_final/whole.png)和[右后方](../reconstruction_v2/renders/r74_final/rear3q.png)。

## 从哪些角度检查

| 部位 | 车主实拍与 r74 | r73 与 r74 同机位 |
| --- | --- | --- |
| 主灯两边 | [IMG 72、66、61](../reconstruction_v2/renders/r74_front_photos.jpg) | [斜上、正面、右侧、左下](../reconstruction_v2/renders/r74_nose.jpg) |
| 尾灯下方至号牌 | [IMG 57、59、70](../reconstruction_v2/renders/r74_rear_photos.jpg) | [右侧、右后、正后](../reconstruction_v2/renders/r74_carrier.jpg) |
| 侧面折线、下托及背板 | [IMG 63、62、64](../reconstruction_v2/renders/r74_more_photos.jpg) | [左后、后轮方向仰视、俯视](../reconstruction_v2/renders/r74_lower.jpg) |

### 主灯两侧

旧版前缘沿横向绕成圆弧，斜上方看两边鼓出，前沿下方还露出一层蓝边。IMG 72 和 66 能看到更直的横向前沿，外端在接近侧板处转折。IMG 61、62、63 补充了侧面走向。

重新铺设左右浅凹面、前缘和外侧折回面，向内收拢前角。侧板上沿和下方黑色内衬随折边贴合，接缝后方补搭接片，保留侧面两条短筋。主灯、前转向灯、车头主控制和原版花保留。

### 牌照架

从 IMG 57 看，中央反光片两侧有外扩后向下收拢的挡泥板。结合 IMG 59、64、69、70，将原本细长的承托臂改成有中央脊线、左右翼板、下托和背筋的壳体。重新贴合底部线槽盖与四枚固定件，补牌照灯下照窗口、反光片罩、转向灯胶套及灯内反射结构。

后转向灯座沿车身向前移约 40 mm。本地号牌的牌面、凸字、边线和固定件共 20 个对象整体下移 17 mm，倾角不变。数值是依据照片比例做出的模型调整量。IMG 70 属于另一时期，仅用于核对侧面轮廓。IMG 59 的尾灯已亮，模型按日间熄灯状态展示。

## 对照范围及限制

所有新版图均由重新打开的正式源渲染。在 IMG 72、66、57、59 上，按灯组、转向灯、号牌等可见定位点估算视角。定位点投影的均方根偏差分别约为 19.9、23.8、12.0、14.9 像素，仅反映各自裁切画面中这些点的对齐情况。其余照片按近似观察方向对照。前沿外角的曲率、转向灯间距和牌照灯罩突出量仍受相机及拍摄角度影响。没有实车尺寸或悬架全行程验证，未通过 B/C 或全角度 1:1 验收。

## 本机复核和编辑

- 正式文件由 Blender 5.3.1 后台保存。相对 r73 共 125 个对象变更，其中新增 56 个，删除 0 个。保存时 Windows 拦截了最后的文件替换。核对父文件和已写出的新文件后完成替换，随后在独立进程重新打开原路径。
- 1,723 个对象签名、1,711 份材质槽归属、39 张打包图清单均一致。1,183 个零件的记录一致，6,192 组指定避让未检出交叉，304 组预期接触均存在，7 组光学接口检查一致。检查范围限以上静态关系。可查看 [一致性记录](../reconstruction_v2/qa/r74_consistency.json)与[本地模型归档](../reconstruction_v2/qa/r74_model_history.json)。
- 先查 [控制索引](../reconstruction_v2/data/current_controls/manifest.json) 的 r74 段。车头涉及 `R68_NoseShoulder`、`R68_DuctFloor`、`Body_SideFairing` 和 `R74_InnerLap_L/R`。后部需联动牌架、牌照灯、转向灯和号牌组。新件构造见 [前罩](../reconstruction_v2/scripts/fairing_r74.py)和[后牌架](../reconstruction_v2/scripts/carrier_r74.py)。只允许从原始 r73 执行 `integrate_assemblies_r74.build`。禁止在当前源重跑或把检查场景写回源文件。
- 模型本地提交为 `297244286d26fa0b45991b4b9925fa7ca9128dbe`。磁盘文件及提交回读 SHA256 均为 `a3893ce4f44d18248e672629671ba22d36bb562704643583d7b88ab615f199c8`。未推送，未操作交互窗口。
