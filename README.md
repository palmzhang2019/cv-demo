# Visual macOS Switcher

使用 macOS 摄像头和 MediaPipe 手部追踪，实现手势控制应用切换（Python MVP）。

当前进度：**Step 1** — 摄像头 + 手部 21 关键点调试预览。

## 环境要求

- macOS
- **Python 3.11**（推荐；也可使用 3.10 / 3.12）
- 避免在未验证 wheel 前使用 Python 3.13

## 安装

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

### 手部模型（Python MVP）

Step 1 使用 [`models/hand_landmarker.task`](models/hand_landmarker.task)（约 **7.5MB**），与 `mediapipe==0.10.35` 配套。详见 [`models/README.md`](models/README.md)。

- **当前个人 MVP 阶段**：该文件**允许提交到 git**，克隆后可直接 `python app.py`。
- **后续若项目变正式**：可改为不提交二进制，由 `scripts/download_models.py` 下载（尚未实现）。

若本地缺少该文件，可执行：

```bash
mkdir -p models
curl -fsSL -o models/hand_landmarker.task \
  "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
```

## 运行

```bash
python app.py
```

### 退出

- **`q`**：先点击 OpenCV 预览窗口（`visual-macos-switcher`）使其获得焦点，再按 `q`。
- **Ctrl+C**：在运行 `python app.py` 的 Terminal 中按 `Ctrl+C`，会干净退出（无 traceback）。

无论 `q`、连续读帧失败、还是 Ctrl+C，都会释放摄像头并关闭预览窗口。

## 本机验收清单（Step 1）

以下项**必须在 Mac 上实机确认**（CI / 无相机权限环境无法代替）：

- [ ] **摄像头**：`python app.py` 后预览窗口有画面；系统设置已允许 Terminal / PyCharm 使用相机
- [ ] **镜像预览**：手向右移动时，画面中手部也向右（`mirror_preview: true` 时）
- [ ] **21 点骨架**：手入镜后，关键点与连线随手动
- [ ] **坐标输出**：有手时终端周期性打印 `index_tip`（id=8）与 `wrist`（id=0）；移动手时数值变化
- [ ] **无手**：手离开画面后不崩溃、不打印坐标，画面仍刷新
- [ ] **退出**：按 `q` 后窗口关闭，摄像头释放，进程正常结束

## 权限

- **相机**：系统设置 → 隐私与安全性 → 相机 → 允许 Terminal / PyCharm
- **辅助功能**：Step 1 不需要；Step 5（Command+Tab 模拟）才需要

## 配置

编辑 [`config.yaml`](config.yaml)：

- `camera.device_index` — 摄像头索引（默认 0）
- `camera.mirror_preview` — 是否水平镜像预览（默认 true）
- `debug.print_coords_every_n_frames` — 有手时每 N 帧打印指尖/手腕坐标

## Troubleshooting

### 黑屏 / 无画面

- 检查 Terminal / PyCharm 的**相机权限**
- 关闭占用摄像头的应用：FaceTime、Zoom、Google Meet、OBS
- 在 `config.yaml` 中尝试 `camera.device_index: 1`

### MediaPipe 安装失败

- 使用 **Python 3.11** 新建 venv
- 运行 `pip install --upgrade pip` 后重试
- MVP 阶段避免 Python 3.13，除非已确认 wheel 可用

### 摄像头打开失败

- 确认没有其他应用占用摄像头
- 尝试更换 `camera.device_index`
- 查看终端中的明确错误信息

## 项目结构

```
app.py              # 入口
config.yaml         # 配置
camera/             # 摄像头采集
vision/             # 手部追踪与手势（Step 2+）
overlay/            # 选择界面（Step 4+）
macos/              # macOS 集成（Step 5+）
core/               # 状态机（Step 3+）
```

## 后续步骤

| Step | 内容 |
|------|------|
| 2 | 挥手 / 手掌打开 / 握拳识别 |
| 3 | 状态机 |
| 4 | PyQt 假应用卡片 Overlay |
| 5 | Command+Tab |
| 6 | 真实运行应用列表与激活 |
