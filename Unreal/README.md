# 麦风里 · UE 5.6 编辑器工程

作者 **aib-abc**

已经在 UE 5.6.1 中建图并完成 14 机位的硬件光追出图。浏览器和编辑器是两套渲染流程，使用相同的城区、郊村和远景模型。

## 直接打开成品关卡

下载 [UE 5.6 工程包](https://github.com/aib-abc/windward-citadel/releases/download/v1.2.0/WindwardCitadel-UE5.6-Editor.zip)，完整解压到短路径。双击 `Unreal/WindwardCitadel.uproject`。默认启动地图为 `/Game/Windward/City`。也可以在内容浏览器中双击 Windward 下的 City。该版本已经含有 697 个静态网格、9 个材质和 14 个机位，**不需要执行 Build**。第一次加载仍然需要编译着色器。在大纲中查找 WC_ 开头的相机，右击并选择驾驶相机，即可检查各处构图。

[下载 14 张实机 PNG 和拍摄清单](https://github.com/aib-abc/windward-citadel/releases/download/v1.2.0/WindwardCitadel-UE5-Shots.zip)。实测显卡为 NVIDIA GeForce RTX 4060 Laptop GPU，D3D12 运行日志确认 DXR 1.1 可用且已启用光线追踪。光照与反射均使用 Lumen，另启用了光追阴影。机位使用各自的曝光补偿，减轻室内灯具和室外受光墙面的过曝。渲染脚本在拍摄时应用这些参数。

以下建图步骤用于 **GitHub 源码副本**。源代码和成品工程分开存放，避免二进制生成物混入版本控制。源工程首次打开显示引擎空白地图，执行 Build 后可通过 Open 载入关卡。

## 准备工作

- 在 Windows 64 位系统上安装 Epic Games Launcher 的 **UE 5.6**，保留 Windows 目标平台和引擎自带的 Python Editor Script、Editor Scripting Utilities、Geometry Scripting 插件。工程已声明这些插件，无须给引擎另装 Python 包。
- 使用支持 DX12、SM6 和 DXR 的显卡及相应驱动。建议留出充足的系统内存、显存和磁盘空间。首次处理会编译着色器和构建距离场，操作时请保持桌面会话活跃。
- 取得完整仓库，保留 `Unreal` 与 `web` 的并列结构。建图读取 `../web/assets/city.glb` 和 `../web/assets/monuments.glb` 两份原始 GLB 文件。网页专用的压缩分片无法替代它们。
- 建议解压到可写的短路径。以下命令均在 **仓库根目录** 的 PowerShell 中执行。脚本先查找环境变量 `UE_ROOT`，再尝试注册表与默认安装位置。自定义安装可在每条命令末尾追加 `-EngineRoot "D:\Epic Games\UE_5.6"`，路径指向包含 `Engine` 子目录的版本目录，示例中的盘符按实际情况替换。

## 建图和进入城镇

```powershell
.\Unreal\Run.ps1 -Action Build
.\Unreal\Run.ps1 -Action Open
```

1. `Build` 使用完整的 [UE 编辑器 Python 模式](https://dev.epicgames.com/documentation/en-us/unreal-engine/scripting-the-unreal-editor-using-python) 读入两份 GLB，创建材质、网格、关卡、光源和机位。脚本在任务完成后关闭该次编辑器进程。成功标志为 `Unreal/Content/Windward/City.umap` 和 `Unreal/Saved/WindwardBuild.json` 同时存在。
2. `Open` 启动带界面的编辑器，直接加载 `/Game/Windward/City`。双击 `WindwardCitadel.uproject` 时默认打开引擎的空白入口图，可在内容浏览器的 `Windward` 文件夹中双击 `City`。首次建图前打开工程也只会看到入口图。
3. 视口按住鼠标右键，用 WASD 漫游，Q / E 升降。大纲视图的 `Windward/Cameras` 下有十四台相机，可右击并选择 **Pilot** 查看构图。Play 使用引擎默认的自由飞行角色，从市场附近的 PlayerStart 出发。
4. 保存编辑后关闭编辑器，再执行截图或打包命令。生成程序检测到对应目录已有输出时会停止。若需要完整重建，请保留现有文件并在一份全新的工程副本中操作。

## 场景与材质

建图程序按 glTF 场景树递归合成节点矩阵，把米换成厘米，并将坐标 `(x,y,z)` 转为 UE 的 `(-z,x,y)`。每个网格按图元拆分，用 [Geometry Script 网格编辑接口](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/GeometryScript_MeshEdits?application_version=5.6) 写入独立三角形、硬边法线、顶点色和用于切线计算的局部 UV，再通过 [静态网格资产接口](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/GeometryScript_NewAssetUtils?application_version=5.6) 保存。重复节点共用网格资源，仍可单独选中和变换。

两份文件分别包含城镇、城墙、街道及周边，以及雪峰、拱渠、观星台、云顶石城、山城与长桥。网格资产、场景节点和三角形数量随底模变化，可运行下方的离线检查获取最新统计。城镇主体使用三角网格碰撞，取消部分植被及点缀物的碰撞。远景巨构仅作布景。材质读取顶点色、金属度、粗糙度，并近似处理自发光，玻璃与水面采用不透明着色。保留静态初始姿态，未转换 GLB 动画轨、网页声音或交互逻辑。

## 光追与机位输出

`Config/DefaultEngine.ini` 选择 DX12 和 SM6，启用 Lumen 全局光照、Lumen 反射、硬件光追、光追阴影及计算蒙皮缓存。在支持硬件光追的设备上通过 [Lumen 距离场配置](https://dev.epicgames.com/documentation/en-us/unreal-engine/lumen-technical-details-in-unreal-engine) 减少额外的软件距离场开销。关卡配置可移动日光和天光、天空大气、高度雾及七盏局部补光灯。远处地标距墙顶超过 420 米，因此使用 [光追剔除模式 1](https://dev.epicgames.com/documentation/en-us/unreal-engine/ray-tracing-performance-guide-in-unreal-engine)，只对镜头背后的物件应用距离和立体角剔除。可在编辑器的 Project Settings → Rendering 中核对设置，结合输出日志中 DX12、RayTracing 与 GPU 支持情况验证实际运行模式。仅凭项目设置或控制台变量无法确认 GPU 已执行光追。硬件与渲染选项见 [Epic 硬件光追文档](https://dev.epicgames.com/documentation/en-us/unreal-engine/hardware-ray-tracing-in-unreal-engine)。

```powershell
.\Unreal\Run.ps1 -Action Render
```

第 6 号面包坊机位的柜台局部高光仍较亮，拍摄时可以在 capture_city.py 的 bias 列表中降低第六个值。

按大街、屋脊、农庄、北门、港口、面包坊、教堂中殿、城镇全景、东码头、城墙远眺，以及北方金轮观星台、东方云顶石城、南方辰星大殿、西方双层拱渠的顺序，用 [UE AutomationLibrary](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/AutomationLibrary?application_version=5.6) 在编辑器视口逐台输出 **1920 × 1080 PNG 静帧**。脚本在每次切换镜头后等待画面稳定，校验图片尺寸和结束标记后再继续。请保持 UE 窗口正常显示。成功后检查 `Unreal/Saved/WindwardShots/Shot_01.png` 至 `Shot_14.png` 和 `capture.json` 中的引擎版本、机位名、控制台设置。拍摄范围和视角可在建图前编辑 `Content/Python/build_city.py` 的 `cameras()`，或建图后在编辑器中移动相机并保存。请保留十四个 `WC_` 开头的机位名。四个远景机位使用 86° 水平视场角。

## Windows 打包与排错

发布内容包括离线浏览器程序、可编辑 UE 关卡、源代码、通用 GLB 与 PNG。此次构建主机的 Turnkey Win64 检查未找到有效的 Windows SDK，未发布 Windows 独立游戏 EXE。下面是已安装完整打包工具链时的构建方式。

```powershell
.\Unreal\Run.ps1 -Action Package
```

脚本调用随引擎安装的 RunUAT，以 Shipping 配置烘焙 `/Game/Windward/City` 并将 Win64 归档写入 `Unreal/Saved/Distribution`。运行时需要保留输出内的所有目录和数据文件。如 UAT 报告缺少 Windows SDK 或编译工具链，请按日志安装对应的 Windows SDK 和 Visual Studio 2022 C++ 游戏开发组件。对外分发前还需核对引擎和各项素材的授权范围，项目的 MIT 许可仅覆盖有权授权的原创代码。

如任务失败，先检查 `Unreal/Saved/Logs` 中的首条 Python、着色器或显卡报错。无需引擎也可以使用 Python 3.9 及以上运行以下只读检查。

```powershell
python -B .\Unreal\Tests\check_assets.py
```

检查项包含工程可解析性、Python 脚本语法、十四个机位定义、GLB 数据及索引、颜色数量、三角形分块和每个节点的坐标变换还原。此检查不会启动 UE，也无法验证材质编译、引擎插件运行或最终画面。
