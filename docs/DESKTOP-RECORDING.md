# 容器内桌面录像

录像由 [runtime/recorder.py](../runtime/recorder.py) 在 Linux 容器内持续采集 X11 桌面（默认 `:104`），直接编码为 H.264 MP4。它覆盖容器中的 IDE、浏览器、终端和鼠标，不采集宿主机窗口，不需要 macOS 录屏权限，也不要求 noVNC 保持前台。录像无音频，默认 **1280 × 800、12 fps，保留原始执行时长**；不是截图幻灯片或加速回放。

[scripts/record_desktop.py](../scripts/record_desktop.py) 是宿主机控制和导出入口。宿主机只需要 Python 与 Docker；`ffmpeg`、`ffprobe` 在容器内运行。

## 构建环境

[runtime/Dockerfile.agent](../runtime/Dockerfile.agent) 已加入 `ffmpeg` 安装和 `/app/recorder.py`。已有旧镜像需要先重建 agent 基础镜像，再重建任务镜像；只更新宿主机文件不会改变运行中的容器。以下命令从项目根目录执行，假定本机已有 `cua-local:coding`：

```sh
docker build -f runtime/Dockerfile.agent \
  --build-arg BASE_IMAGE=cua-local:coding -t cua-local:agent runtime
docker build --network none \
  --build-arg BASE_IMAGE=cua-local:agent -t cua-fullstack-taskboard:test \
  examples/harbor/tasks/cua-fullstack-taskboard/environment
```

从头构建完整桌面可沿用 `IMAGE_PREFIX=cua-local sh runtime/build.sh`，其 VS Code 安装包要求见原有构建说明。agent 基础层安装 `ffmpeg` 时需要网络；上面的 Taskboard 任务层可以离线构建。下文的 2048 任务层需要下载 Playwright 及其 Chromium，构建时需要网络。

## 录制与导出一个例子

首次创建演示容器时，可以关闭自动录制，等桌面准备好再手动开始。下面的端口只绑定宿主机回环地址；已有同名演示容器时直接使用后面的控制命令。

```sh
docker run -d --name fullstack-taskboard-visual \
  -e CUA_RECORD=0 -e CUA_NOVNC_BIND=0.0.0.0 -e CUA_BIND=0.0.0.0 \
  -p 127.0.0.1:16210:6090 -p 127.0.0.1:18210:8010 \
  cua-fullstack-taskboard:test
```

通过 `http://127.0.0.1:16210/vnc.html` 查看桌面。手动录制、添加章节、检查状态和停止导出：

```sh
python3 scripts/record_desktop.py start fullstack-taskboard-visual \
  --fps 12 --max-duration 1800
python3 scripts/record_desktop.py mark fullstack-taskboard-visual \
  --label '初始项目看板'
python3 scripts/record_desktop.py status fullstack-taskboard-visual

# 执行代码修改、迁移、浏览器交互等操作；章节可在录制期间继续添加。
python3 scripts/record_desktop.py mark fullstack-taskboard-visual \
  --label '验证优先级筛选与任务完成'
python3 scripts/record_desktop.py stop fullstack-taskboard-visual \
  --export artifacts/visual/taskboard-priority-demo \
  --title 'Taskboard：优先级功能与回归检查' --kind reference-demo
```

默认容器目录是 `/logs/agent/cua/recording`。`start` 要求目录不存在，防止覆盖已有录像；再次录制时为各命令传入相同的新 `--output-dir`。本地 `--export` 也要求新目录。若已停止但尚未导出，可改用 `export` 子命令和相同参数；它会先执行幂等的 `stop`。

导出目录包含：

- `video.mp4`：连续桌面录像。
- `metadata.json`：录制状态、请求参数、实际时长、尺寸、帧数及 SHA-256；成功完成应为 `status: completed`。
- `chapters.jsonl`：手动章节时间与标题。时间以编码器启动后的单调时钟计算，包含启动延迟。
- `index.html`、`poster.png`：可离线打开的播放器、章节跳转与预览图。
- `presentation.json`：演示类型、说明及视频摘要。
- `ffmpeg.log`、`worker.log`：异常排查日志。

示例播放器入口为 `artifacts/visual/taskboard-priority-demo/index.html`，视频为同目录的 `video.mp4`。`--kind reference-demo` 会明确标注“参考解演示 · 非模型评测成绩”；真实模型 trial 才使用 `--kind trial`，其成功与否仍以评测结果为准。**目前尚未录制真实模型完成这一全栈题目的完整轨迹。**

## Harbor 自动录制与容器内 CLI

目前 **Todo、Taskboard 两个 full-stack Harbor 任务及 2048 重启一致性游戏任务**默认自动录制：入口在 X11 就绪后启动录像，`tests/test.sh` 在运行隐藏 verifier 前调用 `stop`，避免把隐藏检查画面混进 agent 视频。录像位于 `/logs/agent/cua/recording`。其他任务不会自动开启，但可在包含新版 recorder 与 `ffmpeg` 的桌面环境中手动录制。

容器环境变量 `CUA_RECORD=0` 关闭自动录制；`CUA_RECORD_FPS` 和 `CUA_RECORD_MAX_SECONDS` 默认分别为 `12` 与 `1800`。在 Harbor 下须把这些值传入任务容器环境，例如在对应 compose 服务的 `environment` 中设置；仅在宿主机 shell 中赋值并不保证传入容器。使用已经自动启动的录制时，直接 `status`、`mark`、`stop`，不要对同一目录再次 `start`。

绕过宿主机 wrapper 的容器内等价操作如下，宽高可在 `start` 时显式指定：

```sh
python3 /app/recorder.py start --output-dir /logs/agent/cua/manual-recording \
  --display :104 --width 1280 --height 800 --fps 12 --max-duration 1800
python3 /app/recorder.py mark --output-dir /logs/agent/cua/manual-recording \
  --label '浏览器验证'
python3 /app/recorder.py status --output-dir /logs/agent/cua/manual-recording
python3 /app/recorder.py stop --output-dir /logs/agent/cua/manual-recording
```

应在销毁容器前正常停止并导出，或者确认 Harbor 已收集录像目录；单独保留一个运行中的编码进程不等于获得可播放的视频。`stop` 等待 MP4 完成封装并用 `ffprobe` 检查视频；达到时限也会尝试正常结束。`SIGKILL`、容器强制销毁或宿主机崩溃仍可能留下不完整、不可播放的 MP4。`orphaned`、`failed` 或没有最终元数据时，应检查日志，不能将文件存在当成录制成功。

## 示例录像

Taskboard 与 2048 的参考演示录像及其录制脚本（`demo_taskboard.py`、`demo_2048.py`）随样例题目一起移出本仓库，之后与题目一同发布。录制接口和 Harbor 自动录制流程不受影响，按上文使用即可；多阶段题的逐阶段录制见 [逐阶段轨迹录制](TRAJECTORY-RECORDING.md)。
