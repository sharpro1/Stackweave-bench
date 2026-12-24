# CUA-SWE 的运行环境，与本项目的对比

本文依据 CUA-SWE 官方仓库 kingofspace0wzz/cua-swe 提交 `ace4d97`。表中数字是逐个读取 105 个任务定义后统计的，没有直接引用论文里的汇总数字。

## 结论：不是一个统一的环境

CUA-SWE 没有提供一个共享的桌面镜像或 Dockerfile，每个任务自带运行配置。仓库里唯一的 Dockerfile 和 compose 文件来自 MapLibre 上游项目的源码快照，评测本身不使用它们。各个领域共用的只有宿主机运行时和评测协议。

| 层次 | 内容 | 是否所有任务共享 |
| --- | --- | --- |
| 宿主机 | Linux、Python 3.11+、bubblewrap、strace、Playwright Chromium | 是，用户自己在一台 Linux 主机上安装 |
| 领域运行时 | Game：Node 18 + Java 17；Web/DevOps：Node 22.22.2+；Mobile：单独的原生运行时配置 | 同一领域内共享 |
| 评测程序 | Web、Game、Mobile 各有专用 runner；DevOps 使用共享的 TaskBundle evaluator | 同一领域内共享 |
| 任务 | 源码快照、安装命令、启动命令、端口、起始 URL、视口、时间预算、隐藏服务、评分器 | 每个任务各不相同 |
| 隔离 | 每次尝试使用全新的源码副本，agent 运行在 bubblewrap 沙箱里，strace 审计所有 exec，受保护文件不进入工作区 | 协议共享，按任务实例化 |

## 各领域的实际情况

| 领域 | 任务数 | 浏览器接入方式 | 视口 | 有安装命令的任务 | 有隐藏服务的任务 | 时间预算（秒） |
| --- | ---: | --- | --- | ---: | ---: | --- |
| Web | 36 | Playwright `playwright_web` | 6 种：1280×720（15 个）、1000×780（10 个）、1000×800（8 个），另有 1180×760、1280×800、1360×900 各 1 个 | 36（`npm ci`；MapLibre 还要 `npm run build-dev`） | 27 | 1800 / 2400 / 3000 |
| Game | 29 | Playwright `playwright_web` | 4 种：1280×720（23 个）、960×720（4 个）、1280×860、1100×900 | 22（`npm ci`、`npm run build`，Flappy Bird 用 `python3 build_check.py`） | 21 | 600 / 900 / 1200 / 1800 |
| DevOps | 20 | Playwright `playwright_web` | 1280×720 | 11（`npm run build`） | 20（每个任务都带运维服务） | 1800 |
| Mobile | 20 | 专用原生运行时，运行在 Chromium 里的移动网页应用；任务说明写明不是原生 Android 或 iOS 应用 | 由任务的 fixture 决定 | 0（使用 `task.json` 格式，包含 public/protected/controls） | 不使用 runtime contract | 60 次模型响应，2700 秒 |

任务之间的差异很大：
- **体积**：最小的 Web 任务约 15 KB，MapLibre 任务约 53 MB。
- **构建工具链**：有 Closure Compiler（需要 Java），也有 `npm run dev`、`node build.mjs` 和纯静态服务。
- **端口**：每个任务各不相同。
- **启动 URL**：有些带参数，例如 `?benchmark=1&level=3`。

## 本项目已经补上和仍然缺少的部分

在两个 CUA-SWE Game 任务上验证过以下各项。

| 要求 | 2048（静态 JS） | Captain Callisto（WebGL，需要构建） | 本项目现状 |
| --- | --- | --- | --- |
| 截图、点击、输入、按键 | 需要 | 需要 | 已有 |
| `key_hold`（按住若干键一段时间） | 需要 | 需要 | 已补：`/v1/keyboard/hold` |
| 按住一个键时点按另一个键 | 不需要 | 需要（按住 D 的同时点按 Shift） | 已补：`/v1/keyboard/down`、`/v1/keyboard/up`。官方的 `key_hold` 做不到，这是本项目额外加的 |
| Playwright 评分器 | 需要 | 需要 | 已补，装在任务镜像里 |
| Node 18 + Java 17 | 不需要 | 需要（Closure Compiler 是 Java 程序） | 已补，装在任务镜像里 |
| 安装依赖并构建 | 不需要 | `npm ci`、`npm run build` | 镜像构建时执行一次，评分前再构建一次 |
| 隐藏服务 | 需要（parity lamp） | 不需要 | 已补，以 `nobody` 用户运行 |
| WebGL | 不需要 | 需要 | 部分满足：没有 GPU，用 SwiftShader 或 llvmpipe 做 CPU 软件渲染，帧率很低（见下文） |
| 补丁评分（S = P×U） | 需要 | 需要 | 已补 |
| bubblewrap 和 strace 隔离 | 需要 | 需要 | **缺**：禁止项只写在提示词里，靠事后扫描命令日志检查 |
| 每个任务的视口 | 1280×720 | 1280×720 | **不同**：本项目固定为 1280×800 桌面，Chromium 以 kiosk 全屏显示 |
| 步数和 GUI 动作次数预算 | 有 | 有 | **未强制** |
| code-only 对照组 | 有 | 有 | **未实现** |
| Mobile 运行时 | — | — | **未实现** |
| DevOps 运维服务 | — | — | **未实现** |

## 没有 GPU 时 WebGL 的帧率

以下数据在 Apple Silicon Mac 上测得：Docker Desktop，linux/arm64，10 个 CPU 核。

| 渲染路径 | 简单的清屏循环 | Captain Callisto（1920×1080 画布） | 每真实秒推进的游戏时间 |
| --- | ---: | ---: | ---: |
| 桌面 Chromium + SwiftShader | 47 FPS | 4–5 FPS | 0.10–0.15 秒 |
| 桌面 Chromium + llvmpipe（`--ignore-gpu-blocklist`） | 58 FPS | 6–7 FPS | 0.20–0.22 秒 |
| 无头 Playwright Chromium（评分器使用） | — | 约 3 FPS | 约 0.11 秒 |

Captain Callisto 每帧大约有 14 次绘制和 8 次帧缓冲切换，画布固定为 1920×1080。用 CPU 渲染一帧大约要 170 ms，GPU 进程会吃满约 7 个核。游戏每帧的 `dt` 上限是 1/30 秒，所以帧率低于 30 FPS 时，游戏时钟就会比真实时间慢。

**对评分器的影响**：上游评分器按游戏时间而不是真实时间做判断，所以结论仍然正确。原代码和负面补丁失败、参考补丁通过，这已经验证过，只是一次评分要 1–2 分钟。

不过评分器给每个游戏时间检查点只留了 8 秒真实时间。按 0.11 倍的游戏时钟算，0.55 秒的检查点要等大约 5 秒，余量很小。和其他任务并发、共用 CPU 时就会超时：oracle 单独跑得 1，用 `-n 2` 和其他任务一起跑时得 0。所以这个任务只能单独跑。为了让哈希和上游清单一致，评分器保持原样，没有修改。

**对 agent 的影响**：agent 的按键时长是按真实时间计算的。按住 Shift 600 毫秒，在游戏里只相当于约 0.1 秒，键盘边沿也是按帧采样的。这和官方在有 GPU 的主机上的条件差别很大，所以本项目在这台 Mac 上跑出的 Callisto 结果不能和论文的数字直接比较。要比较，需要换到有 GPU 的 Linux 主机，或者使用虚拟时间。

## 处理 Debian 自带 Chromium 的 WebGL 黑名单

Debian 自带的 Chromium 在 Xvfb 下默认禁用 WebGL（报 `WebGL2 blocklisted`），而 GNOME 桌面里打开的正是这个 Chromium，所以需要加启动参数：`--use-angle=swiftshader --enable-unsafe-swiftshader`。Playwright 自带的无头 Chromium 有两种情况：
- 设置了 `DISPLAY` 时，可以直接得到 SwiftShader WebGL。
- 没设 `DISPLAY` 时，会尝试连接一个不存在的 X 服务器，因此在评分器里要取消 `DISPLAY` 这个环境变量。
