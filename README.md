# RoadFlow：基于 YOLOv5 的道路车辆双向计数系统

项目仓库：[vvvvvv-dd/yolov5-vehicle-counter](https://github.com/vvvvvv-dd/yolov5-vehicle-counter)。

基于经典开源项目 [Ultralytics YOLOv5](https://github.com/ultralytics/yolov5)，实现车辆检测、轨迹跟踪、有限线段双向计数、桌面界面及视频/CSV 导出。使用 COCO 预训练 YOLOv5s，未训练自定义模型。

固定上游版本：`v7.0`，提交 `915bbf294bb74c859f0b41f1c23bc395014ea679`。这里使用原始 anchor-based YOLOv5s，不是 YOLOv5u 或新版本 YOLO。

## 快速运行（当前电脑已安装）

双击 `start_app.cmd`，或在项目目录运行：

```powershell
.\.venv\Scripts\python.exe app.py
```

1. 选择视频，默认使用已下载的 `data/vehicles.mp4`。
2. 调节计数线高度，预览黄线位置；默认 60%。
3. 点击“开始分析”。`auto` 自动选择可用的 CUDA 或 CPU。
4. 分析完成后点击“打开输出文件夹”，查看标注视频、逐车事件和分类汇总。
5. 可以停止处理并保存已有结果，`summary.json` 会标记 `partial`。

本次已安装并验证的是 CPU 版 PyTorch，使用 `auto` 时也运行在 CPU。电脑虽有 RTX 5060 Laptop GPU，但本次未完成 CUDA 版安装，不能选择 `0` 进行 GPU 推理。

## 从干净环境安装

需要 Windows、Python 3.12、Git。所有依赖装入项目自己的 `.venv`。

```powershell
powershell -ExecutionPolicy Bypass -File setup.ps1
```

可选 CUDA 12.8 构建安装命令为 `setup.ps1 -TorchBuild cu128`；GPU 构建较大，本次未验证。PyTorch 与 torchvision 对应版本为 2.7.1 / 0.22.1，参考 [官方安装表](https://pytorch.org/get-started/previous-versions/)。切换已有 CPU 环境时请用 `pip install --force-reinstall torch==2.7.1 torchvision==0.22.1 --index-url https://download.pytorch.org/whl/cu128`，再安装本项目 requirements。

安装脚本克隆固定上游、安装依赖、应用一个兼容补丁、下载素材并校验 SHA256、运行测试。`requirements-lock.txt` 记录本次全部实际依赖；重建 CPU 环境时先按上文安装 PyTorch，再执行 `pip install -r requirements-lock.txt --extra-index-url https://download.pytorch.org/whl/cpu`。

## 命令行与官方复现

```powershell
# 官方原始 detect.py：bus.jpg，结果写入 runs/baseline，重跑自动编号
.\.venv\Scripts\python.exe scripts/run_baseline.py

# 完整应用：新输出目录不能已存在，防止覆盖实验
.\.venv\Scripts\python.exe run.py --source data/vehicles.mp4 --output runs/my_demo --device cpu --size 640

# 控制计数线横向范围、处理区间或阈值
.\.venv\Scripts\python.exe run.py --source data/vehicles.mp4 --line-y 0.6 --line-x1 0.05 --line-x2 0.95 --confidence 0.3 --max-frames 250

# 运行逻辑测试
.\.venv\Scripts\python.exe -m unittest discover -s tests -v

# 对完整运行的统计结果进行参考计数核对
.\.venv\Scripts\python.exe scripts/evaluate.py runs/traffic_640
```

`--start-frame` 从指定原视频帧开始；时间戳始终是原视频时间。`--width` 默认 1280，为保持纵横比而缩小过大的画面。视频不带声音。参数范围错误、解码失败、输出目录已存在会明确报错。

## 相比原项目新增了什么

| 模块 | 内容 | 文件 |
|---|---|---|
| 上游模型适配 | 复用 DetectMultiBackend、letterbox、NMS、坐标还原；筛选车类 | `traffic/detector.py` |
| 车辆跟踪 | 运动预测 + IoU/中心距离门控 + 匈牙利全局匹配；类别投票；短时轨迹保留 | `traffic/tracking.py` |
| 双向计数 | 底边中心跨越有限水平线段；防抖带；每 ID 每方向只计一次 | `traffic/counting.py` |
| 处理与导出 | 逐帧检测记录、轨迹绘制、事件截图、视频、CSV、JSON、性能计时 | `traffic/pipeline.py` |
| 桌面应用 | 视频选择、计数线预览、后台处理、实时进度、停止保存 | `app.py` |
| 验证与报告 | 逻辑测试、原始参考帧、参数对比、实验记录 | `tests/`、`scripts/`、`docs/` |

跟踪器是本项目编写的轻量实现，不冒称 DeepSORT/ByteTrack。模型检测代码来自上游，跟踪/计数/界面是新增功能。

## 输出文件

每次运行写入独立目录：

- `annotated.mp4`：H.264 标注视频；若转码不可用，保留 `annotated_raw.mp4` 并在汇总中说明。
- `events.csv`：每次跨线的原视频帧号、秒数、轨迹 ID、类别、方向、交点横坐标。
- `counts.csv`：car/motorcycle/bus/truck 各类别的上行、下行和总计。
- `summary.json`：处理帧数、状态、计数、设备、耗时和 FPS。
- `settings.json`：本次参数；`detections.jsonl`：原始模型输出，方便复查。
- `first_frame.jpg`、`last_frame.jpg`、`event_*.jpg`：过程证据。

`up/down` 指画面中的向上/向下，不代表地理方位。分类以轨迹截至跨线时的置信度加权投票为准。每辆车若掉头往返，可以在两个方向各计一次；同方向再次经过不会重计。ID 丢失后重新分配可能导致误计。

## 实验与材料

- [实施计划](PLAN.md)
- [正式实验报告 PDF](docs/实验报告.pdf) 与 [可编辑 Markdown 源稿](docs/实验报告.md)
- [演示说明](docs/演示说明.md)
- [实际环境](docs/environment.json)
- [素材哈希及来源](assets_manifest.json)
- [视觉参考计数](docs/visual_reference.json)
- [发布说明](docs/GitHub提交说明.md)

原始素材来自 [Roboflow Supervision 官方素材页](https://supervision.roboflow.com/assets/)，分辨率 3840×2160、25 FPS、538 帧。仅将其作为课程实验输入；素材版权独立于本项目代码。原视频与模型权重不进入 Git 仓库，由下载脚本获取。

视觉参考由助手先查看未叠加检测结果的抽样原始帧建立，**不是独立人工标注，也不是标准数据集真值**。报告只对已检查片段给出参考计数误差，不声称检测 mAP 或泛化准确率。

## 已知限制

固定机位、白天、车辆无遮挡的场景较适合此实现。严重遮挡、夜间、小目标、镜头运动、急变速、密集交汇可能导致漏检或 ID 切换。视频开头就在计数线上的目标可能没有足够的前侧轨迹，无法可靠判定跨线。本次样本不能代表复杂道路场景。

## 上游兼容与许可证

YOLOv5 v7.0 原源码使用 GPL-3.0，仓库保留同版 `LICENSE`。上游文件不会被伪装为原创；安装后可用 `git -C vendor/yolov5 diff` 查看唯一补丁：在官方完整模型 checkpoint 的 `torch.load` 中明确传入 `weights_only=False`，适配 PyTorch 2.6+ 的默认值变化。加载前校验固定官方权重的 SHA256，不接受未知来源模型。

发布包保留上游版本、来源、许可证和补丁脚本。上游完整源码通过安装脚本重建；自己的扩展源码均在本仓库内。
