# Visual macOS Switcher

使用 macOS 摄像头和 MediaPipe 手部追踪，实现手势控制应用切换（Python MVP）。

当前进度：**Step 2** — 摄像头 + 手部 21 关键点 + 基础手势识别（仅打印，不执行系统动作）。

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

Step 1+ 使用 [`models/hand_landmarker.task`](models/hand_landmarker.task)（约 **7.5MB**），与 `mediapipe==0.10.35` 配套。详见 [`models/README.md`](models/README.md)。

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

终端在**新手势被确认**时打印一行，例如：

```
gesture=palm_open
gesture=fist
gesture=wave_left
gesture=wave_right
```

有手时仍会每 30 帧（可配置）打印 `index_tip` / `wrist` 调试坐标。预览窗口左上角可显示当前姿态标签（`palm_open` / `fist` / `none`）。

### 退出

- **`q`**：先点击 OpenCV 预览窗口（`visual-macos-switcher`）使其获得焦点，再按 `q`。
- **Ctrl+C**：在运行 `python app.py` 的 Terminal 中按 `Ctrl+C`，会干净退出。

### 单元测试（无摄像头）

```bash
pip install pytest
python -m pytest tests/test_gesture_detector.py -v
```

## 本机验收清单（Step 2）

以下项**必须在 Mac 上实机确认**：

- [ ] **启动**：`python app.py` 正常，预览与 21 点骨架正常
- [ ] **palm_open**：张开手掌（大致朝上）稳定后，终端输出 `gesture=palm_open`（不每帧刷屏）
- [ ] **fist**：握拳稳定后，输出 `gesture=fist`
- [ ] **wave_right**：张掌向右挥，输出 `gesture=wave_right`
- [ ] **wave_left**：张掌向左挥，输出 `gesture=wave_left`
- [ ] **wave 去重**：一次挥手不应连续刷多个 wave；cooldown 内继续挥无新 wave
- [ ] **静止张掌**：不挥动时不应误触发 wave
- [ ] **序列**：可先 `palm_open` 再 `wave_right` / `wave_left`
- [ ] **无手**：手离开画面不崩溃；短暂离开后 latch 不立刻重复 palm_open；离开超过约 0.5s 后可再次触发
- [ ] **退出**：`q` 或 Ctrl+C 正常退出

## 权限

- **相机**：系统设置 → 隐私与安全性 → 相机 → 允许 Terminal / PyCharm
- **辅助功能**：Step 2 不需要；Step 5 才需要

## 配置

编辑 [`config.yaml`](config.yaml)：

**camera**

- `device_index` — 摄像头索引（默认 0）
- `mirror_preview` — 水平镜像预览（默认 true）

**gestures**

- `stable_frames` — palm_open / fist 连续满足帧数（默认 5）
- `wave_window_frames` — 挥手轨迹窗口长度（默认 12）
- `wave_min_dx` — 水平位移阈值，归一化坐标（默认 0.12）
- `wave_max_dy` — 窗口内垂直极差上限（默认 0.15）
- `wave_cooldown_seconds` — wave 事件共享冷却（默认 1.0）
- `palm_open_min_extended_fingers` — 至少几根手指伸直（默认 4）
- `fist_max_extended_fingers` — 握拳时最多几根伸直（默认 1）
- `no_hand_latch_reset_seconds` — 连续无手多久清除 palm/fist latch（默认 0.5）
- `debug_overlay` — 预览左上角显示当前姿态（默认 true）

**debug**

- `print_coords_every_n_frames` — 有手时每 N 帧打印坐标（默认 30）
- `show_landmarks` — 是否绘制 21 点

## Troubleshooting

### 黑屏 / 无画面

- 检查相机权限；关闭占用摄像头的应用
- 尝试 `camera.device_index: 1`

### 手势难触发

- 手掌大致朝上时 `palm_open` / `fist` 最稳
- 挥手需张掌且水平位移足够大；可调低 `wave_min_dx` 或缩短 `wave_window_frames`

## 项目结构

```
app.py              # 入口
config.yaml         # 配置
camera/             # 摄像头采集
vision/             # hand_tracker + gesture_detector
tests/              # 手势纯逻辑单测
overlay/            # Step 4+
macos/              # Step 5+
core/               # Step 3+
```

## 后续步骤

| Step | 内容 |
|------|------|
| 2 | 挥手 / 手掌打开 / 握拳识别（当前） |
| 3 | 状态机 |
| 4 | PyQt 假应用卡片 Overlay |
| 5 | Command+Tab |
| 6 | 真实运行应用列表与激活 |
