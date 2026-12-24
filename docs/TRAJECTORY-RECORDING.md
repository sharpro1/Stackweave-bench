# 分阶段智能体轨迹录制

适用于 Harbor 多步（`[[steps]]`）CUA 题。每个 stage 单独录一段，录制方在 agent 之外，不依赖 agent 用了哪种工具。

## 录什么

每个 stage 一个目录 `steps/<stage>/agent/cua/trajectory/<stage>/`（位于 Harbor trial 目录内）：

| 文件 | 内容 |
|---|---|
| `video.mp4` | 容器 X11 桌面录像（ffmpeg x11grab，H.264，默认 8 fps、CRF 28，1280×800）。录制时写分片 MP4，容器被强杀也能播放（最多丢最后约 2 秒）；正常结束后转成标准 MP4。 |
| `input-events.jsonl` | X server 处理的每个键盘、鼠标按键和指针移动事件，来源不限（xdotool、agent HTTP API、`/opt/cua/gui.py`、noVNC），用 RECORD 扩展采集。指针移动最多每秒 5 条。 |
| `windows.jsonl` | 焦点切换、窗口标题变化、窗口打开和关闭。 |
| `segment.json` | 录制参数、各进程状态、视频信息（时长、sha256）和汇总：点击、按键（文字键、快捷键）、滚动、应用切换次数、各应用的焦点时长和点击数、焦点时间线。 |

Harbor 本身还会保存 agent 的日志：Codex、Claude Code 等写 `steps/<stage>/agent/trajectory.json`（ATIF 格式，含每次工具调用和 token 用量）；用到 `gui.py` 时有 `cua/gui-actions.jsonl` 和截图。`scripts/trajectory_report.py` 把这三类记录按 stage 合并。

## 如何接入

`runtime/trajectory/install-into-task.py <task-dir>` 对任务做三处修改，可重复执行：

1. 把 `runtime/trajectory/cua_trajectory.py` 复制到 `environment/`，Dockerfile 里加一行 `COPY` 到 `/opt/cua/`。
2. 每个 `[[steps]]` 加 `[steps.healthcheck]`，执行 `cua_trajectory.py start --step <名字>`。Harbor 在该 step 的 setup 之后、agent 开始之前运行它；命令始终返回 0，录制失败不会让 step 失败。
3. 每个 `[[steps]]` 加 `[[steps.verifier.collect]]`，执行 `cua_trajectory.py stop`。Harbor 在 agent 结束后、收集 artifact 和归档日志之前运行它。

已接入：`cua-evo-taskboard-priority-001`、`cua-evo-inventory-001`。新任务构建完后执行同一命令即可。改了 `runtime/trajectory/cua_trajectory.py` 后，再执行一次以更新任务里的副本，并重建任务镜像。

## 运行和查看

正常运行 Harbor 即会录制，无需额外参数。跑完后：

```sh
python3 scripts/trajectory_report.py jobs/<-o 指定的目录>
```

每个 trial 生成 `<trial>/trajectory/index.html`（按 stage 的视频、输入和焦点时间线、工具调用列表，点击时间可跳转视频）和 `trajectory.json`（合并后的机器可读记录）。只需 Python 标准库；视频以相对路径链接，不复制。

开关和参数用环境变量设置，需要传进任务容器（例如在 `task.toml` 的 `[environment] env` 中加 `CUA_TRAJECTORY = "0"`；只在宿主机 shell 里设置不会生效）：

| 变量 | 默认 | 作用 |
|---|---|---|
| `CUA_TRAJECTORY` | `1` | `0` 关闭录制 |
| `CUA_TRAJECTORY_FPS` | `8` | 帧率 1–30 |
| `CUA_TRAJECTORY_CRF` | `28` | H.264 质量 15–40，越小越清晰、文件越大 |
| `CUA_TRAJECTORY_MAX_SECONDS` | `10800` | 单个 stage 的录像上限 |

体积参考：桌面基本静止时约 10 KB/秒，频繁切换窗口时更大；40 分钟的 stage 约几十 MB。

自检（在任意含 Xvfb 的任务镜像中，使用私有显示，不影响运行中的桌面）：

```sh
docker run --rm -v "$PWD/runtime/trajectory:/opt/t:ro" --entrypoint python3 cua-evolution:agent /opt/t/cua_trajectory.py selftest
```

## 已验证（2026-11-16，Harbor 0.24.0，linux/arm64）

- 自检：脚本化的 3 次点击、11 个字符输入、1 个快捷键、1 次滚动、2 次应用切换全部记录，视频为标准 MP4。
- 强杀容器：录了 6 秒的分片 MP4 可完整解码；输入事件保留。step 中途中止、目录被 Harbor 提前归档时，下一个 stage 会结束旧进程并重新开始。
- 两道四阶段题的 Harbor oracle 和 nop 完整 episode 各跑一次：结果与接入前相同（oracle 4/4 通过，nop 4/4 拒绝，无异常），每次 4/4 个 stage 都生成了已结束的录制。
- 在临时副本里让 oracle 先通过 `gui.py` 操作桌面：录到 2 次点击、19 个文字键、1 个快捷键、3 格滚动，与 7 次 helper 调用对应。

## 限制

- 录制只覆盖 agent 容器的 X11 桌面。终端命令和文件编辑如果不经过桌面，就不出现在视频和输入事件里；这部分看 agent 自己的日志（ATIF）。
- 录制文件在 agent 可写的目录里，agent 有能力改动或停掉录制进程。记录可用于过程分析，不能作为防篡改证据；提案也只把点击和应用切换作为过程指标，不计入能力分。
- oracle/nop 运行时 agent 阶段只有零点几秒，视频只有约 2 秒，这是正常的。
- 用 `--resume-trajectory` 时，Harbor 把 `/logs/agent` 复制而不是移动到上一 stage 的目录；`start --prune-finalized` 会删除容器里已归档的旧段，避免重复保存。
- 旧的整段录像 `runtime/recorder.py`（`/logs/agent/cua/recording`）在演化镜像里默认关闭（`CUA_RECORD=0`）；单步题仍使用它，见 [DESKTOP-RECORDING.md](DESKTOP-RECORDING.md)。
