# Hand Landmarker Model

## 用途

`hand_landmarker.task` 供 **Python MVP（Step 1+）** 的 `HandLandmarker` 使用，与 `mediapipe==0.10.35` 配套。

## 文件信息

| 项 | 说明 |
|----|------|
| 路径 | `models/hand_landmarker.task` |
| 大小 | 约 **7.5MB** |
| 来源 | [Google MediaPipe Models](https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task) |

## 版本控制

当前为**个人 MVP 阶段**：该文件**允许提交到 git**，便于克隆后直接运行。

若项目进入更正式的分发阶段，可改为不提交二进制，改用 `scripts/download_models.py`（或等价脚本）在本地/CI 下载。

## 手动下载

若仓库中未包含该文件，可执行：

```bash
curl -fsSL -o hand_landmarker.task \
  "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
```
