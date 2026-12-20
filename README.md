# 麦风里 · 风起环城

**Windward Citadel**　｜　作者 **[aib-abc](https://github.com/aib-abc)**

[在线漫游](https://aib-abc.github.io/windward-citadel/web/) · [下载离线版 ZIP](https://github.com/aib-abc/windward-citadel/releases/download/v1.1.0/WindwardCitadel-v1.1.0.zip) · [下载三维模型 GLB](https://github.com/aib-abc/windward-citadel/releases/download/v1.1.0/WindwardCitadel-World.glb) · [获取完整工程](https://github.com/aib-abc/windward-citadel/archive/refs/heads/main.zip) · [UE 5.6 建图指南](Unreal/README.md)

![红瓦长街，旗帜后方是城门与金轮观星台](docs/gallery/avenue.jpg)

从挂满彩旗的市场街出发，路过面包坊和星顶礼堂，沿运河走到船坞，再飞上北墙看风车与麦田。这是一个以红瓦城镇、高墙和巨型地标为主题的原创三维环境项目。网页漫游和 Unreal Engine 源工程共用两份 GLB 模型。

## 先去哪里

| 地点 | 可以看到的细节 |
| --- | --- |
| 红瓦长街与屋脊 | 石板铺装、木构街屋、摊位、路灯、城门与钟楼 |
| 麦香工坊与星顶礼堂 | 砖炉、烤面包架、彩绘花窗、长椅和烛台 |
| 水磨石桥与两岸码头 | 转动的水轮、沿河货船、修船架和候船厅 |
| 风车麦田与三处郊村视角 | 风帆、农舍、驿道、12 个村落和 51 片新农田 |
| 四面城墙 | 北侧金轮观星台、东侧云顶石城、南侧辰星大殿、西侧双层拱渠 |
| 云间全景 | 环形高墙、8 座山城、跨谷石桥、林带与雪峰 |

## 网页和离线版

打开在线漫游后，等待模型载入。按 **T** 或从「地点」选择「环城巡游」，即可从北郊上空出发，经过市场、河港与四座巨构，最后在夜色中回到长街。离线使用时请下载 [v1.1.0](https://github.com/aib-abc/windward-citadel/releases/tag/v1.1.0)，解压后双击 `WindwardCitadel.html`。离线文件包含脚本、模型与合成环境声，无须安装 UE 或运行服务器。建议用开启硬件加速的新版 Chrome 或 Edge。需支持 WebGL 2 和 DecompressionStream，移动端推荐横屏并选择「流畅」。

| 操作 | 键鼠 | 触屏 |
| --- | --- | --- |
| 移动与环视 | WASD 或方向键移动，Shift 加速，拖动或 IJKL 环视 | 左摇杆移动，右摇杆环视 |
| 飞行与升降 | F 切换，E 或空格上升，Q 下降 | 飞行按钮和升降键 |
| 快速到达 | G 打开 18 个地点，R 回到长街 | 地点菜单与小屋图标 |
| 48 秒巡游 | T 启动 12 段自动运镜，Esc 随时接管 | 地点 → 环城巡游，轻点画面结束 |
| 时间和声音 | 1 晴昼、2 落日、3 星夜，M 开关环境声 | 点按时段和扬声器 |
| 取景 | 滚轮变焦，H 隐藏界面，点击相机保存 PNG | 双指捏合，点按相机与眼睛图标 |

步行时有简化地面和部分街屋、河岸阻挡。远方山城主要用于构图，尚未逐栋制作内景和完整碰撞。遇到障碍可切换飞行或按 R 复位。默认静音。

## 实机画面

以下为网页端 Three.js 实时渲染截图。场景使用程序化天空、日照阴影、雾和水面着色器。UE 的 Lumen 硬件光追需要单独在编辑器中运行。

| 漫游界面 | 暮色屋顶 |
| --- | --- |
| ![漫游控制](docs/gallery/roam.jpg) | ![红瓦屋顶与晚霞](docs/gallery/sunset.jpg) |
| ![麦田与风车](docs/gallery/wheat.jpg) | ![运河与水轮](docs/gallery/mill.jpg) |
| ![星顶礼堂](docs/gallery/chapel.jpg) | ![入夜的长街](docs/gallery/night.jpg) |
| ![金轮观星台](docs/gallery/tower.jpg) | ![落日中的辰星大殿](docs/gallery/temple.jpg) |

## 在三维编辑器中继续建模

下载 [WindwardCitadel-World.glb](https://github.com/aib-abc/windward-citadel/releases/download/v1.1.0/WindwardCitadel-World.glb)，在 Blender 等编辑器中导入 glTF 2.0。城区、城郊、群山、巨构和相机已经拼合为同一坐标系。该文件使用顶点色，若只看见灰色模型，请切换至材质预览并确认材质使用 COLOR_0 属性。

原来的 36 台相机与场景动画均保留。选择第 37 台相机 **00 · 环城巡游** 作为活动相机，按 24 fps 播放 48 秒。为便于常规 glTF 软件读取，镜头使用固定 54° 垂直视场角，镜头切换为硬切。网页的变焦和昼夜提示保留在相机节点的 extras.webShots 中。各编辑器需独立设置灯光和天空。

## 运行源码

获取完整仓库并在仓库根目录运行命令。网页源码读取外部模型，直接双击源码中的 index.html 会受浏览器本地文件访问限制。

```powershell
git clone https://github.com/aib-abc/windward-citadel.git
cd windward-citadel
python -m http.server 8317 --bind 127.0.0.1 --directory web
```

打开 [本地漫游](http://127.0.0.1:8317/)。网页使用仓库中的 three.js r160，无须安装 npm 包。下列工具使用 Python 3.9 及以上版本的标准库。

```powershell
# 检查两份 GLB、变换、UE 脚本及机位
python -B Unreal/Tests/check_assets.py
# 在 release 目录生成包含新增巡游相机和全部地标的 GLB
python tools/combine.py
# 生成压缩部署目录和单文件离线版
python tools/bundle.py --site dist --release release
```

- `web/assets/city.glb` 保存城内主体、风车、麦田、码头、相机与原场景动画。可直接导入支持 glTF 2.0 的三维编辑器继续建模。
- `tools/monuments.py` 调用 `geom.py`、`suburbs.py` 构建巨构、山体与郊村。运行 `python tools/monuments.py` 会重新写入 `web/assets/monuments.glb`。自行编辑过该文件时，请先另存。
- `web/world.js` 负责三维渲染、动画、地点、移动与取景。`web/ui.js` 处理键鼠、触屏和界面。
- `Unreal/` 包含 UE 5.6 项目、建图脚本、渲染配置及 14 个取景机位。两份 GLB 合计 2,372 个网格节点，按场景实例展开共 8,628,950 个三角形。

## Unreal Engine 5

建议使用 Windows 64 位、UE 5.6、支持 DirectX 12、Shader Model 6 和 DXR 的显卡。工程已配置 Lumen 全局光照与反射、硬件光线追踪和光追阴影。请先安装引擎及内置编辑器插件，按 [详细步骤](Unreal/README.md) 在独立目录建图。

```powershell
.\Unreal\Run.ps1 -Action Build
.\Unreal\Run.ps1 -Action Open
# 在保存并退出编辑器后导出相机画面
.\Unreal\Run.ps1 -Action Render
```

本版提供可运行的网页与 UE 源工程。两份模型已通过离线数据检查。UE 内建图、着色器编译、DXR 实机出图和 Windows 打包尚待编辑器验证，仓库未预置生成的关卡或 UE 可执行文件。UE 目前按静态场景导入，网页中的交互、昼夜切换和动画由网页端实现。

## 许可与反馈

作者 **aib-abc**。项目以非营利展示与学习交流为目的。有权授权的原创代码采用 [MIT 许可](LICENSE)。模型、音频、截图和第三方素材不随代码授权。第三方权利归各自权利人，完整授权范围、第三方许可与免责声明见 [NOTICE.md](NOTICE.md)。

如有侵权疑虑，请通过 [Issues](https://github.com/aib-abc/windward-citadel/issues/new) 提供涉及文件、原始出处、权利依据及诉求。作者会核查并按需替换、更正或移除。请勿公开敏感个人资料。
