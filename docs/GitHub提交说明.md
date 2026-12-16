# GitHub 提交说明

原始开源项目地址：<https://github.com/ultralytics/yolov5>。

个人扩展项目（公开）：<https://github.com/vvvvvv-dd/yolov5-vehicle-counter>。

下载和运行：

```powershell
git clone https://github.com/vvvvvv-dd/yolov5-vehicle-counter.git
cd yolov5-vehicle-counter
powershell -ExecutionPolicy Bypass -File setup.ps1
.\.venv\Scripts\python.exe app.py
```

环境安装和实验结果说明见根目录 README。无需上传 `.venv`、上游源码、原始视频、下载权重和临时缓存，安装脚本会按固定版本获取运行资源。

课堂提交建议包括：

1. 上述原始 YOLOv5 和个人扩展项目地址。
2. 本项目源码和 `requirements-lock.txt`。
3. `demo/` 中的演示视频、截图、计数 CSV 和实测 JSON。
4. `docs/实验报告.pdf` 及可编辑的 `docs/实验报告.md`。

提交前在报告中填写本人姓名、学号等课程要求的信息。视频和截图来源保留在 `assets_manifest.json`；公开视频素材不代表代码许可证授予其所有版权。
